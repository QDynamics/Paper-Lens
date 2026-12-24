"""Freeze a source record and one controlled editing task in each role per paper."""
from collections import Counter
from pathlib import Path
import argparse,json,subprocess,tempfile
from conditions_sources import DIR,LIST,TOPICS,check as sources_check
from instrument_select import old_texts
from matched import HERE,sample,fingerprint,save,digest
from measure import ROOT,load
from strict_eval import table
from inspection_study import SAMPLE as EXCLUDE,dh,read

PANEL=DIR/'edits-sample.json'
MATERIAL=ROOT/'test-output'/'edit-material.json'
ROLES=('abstract','introduction','figure')
TASKS=('polish','reorder','hybrid')

def history(d):
    yield from old_texts(d)
    for sub in ('measurement','instrument-study'):
        for r in load(d/sub/'windows.jsonl'):yield dict(reference='historical',text=r['text'])
    for r in read(HERE/'measurement'/'drafts.json'):
        for k in ROLES:yield dict(reference='historical',text=r[k])

def record(d,item):
    article=sample(d,item,'conditions')
    return dict(paper=item['paper'],abstract=article['abstract'],introduction=article['introduction'],
                figures=[v['text'] for v in article['figures']])

def output(f,script,options=()):
    f.seek(0)
    result=subprocess.run(['node','--max-old-space-size=7200',str(HERE/script),*options],
       stdin=f,stdout=subprocess.PIPE,check=True)
    return result.stdout

def select(d,check):
    sources_check()
    history_set={r['paper'] for r in read(EXCLUDE)['selected']}
    info={r['paper']:r for r in table(LIST) if r['status']=='ok'}
    with tempfile.TemporaryFile() as essays,tempfile.TemporaryFile() as overlap:
        def send(file,r):
            file.write(json.dumps(r,separators=(',',':'),ensure_ascii=True).encode()+b'\n')
        for p,item in info.items():
            e=record(d,item)
            send(essays,e)
            # Include every potential target in the repeated n-gram check, even
            # if the role or length eventually disqualifies the article.
            send(overlap,dict(paper=p,abstract='',introduction='',figures=[],
                              controls=[e['abstract'],e['introduction'],*e['figures']]))
        options=list(map(json.loads,output(essays,'revision-targets.cjs').splitlines()))
        assert [x['paper'] for x in options]==list(info)
        n=0
        for row in history(d):
            send(overlap,row)
            n+=1
        print('Past texts',n,flush=True)
        indexed=json.loads(output(overlap,'matched-select.cjs',['--instrument']))
    assert [s['paper'] for s in indexed]==list(info)
    overlap={s['paper'] for s in indexed if s['reused']}
    cohort=[]
    reports={}
    for part in TOPICS:
        count=0
        drops=Counter()
        for item in sorted(options,key=lambda x:digest(('local-revision:'+x['paper']).encode())):
            k=item['paper']
            if info[k]['split']!=part:continue
            if k in history_set:drops['inspection']+=1;continue
            if k in overlap:drops['overlap']+=1;continue
            if count>=24:drops['reserve']+=1;continue
            x=item['order'][count%3]
            if x.get('skip'):drops['missing '+x['skip']]+=1;continue
            count+=1
            assert {x[key]['op'] for key in ROLES}==set(TASKS)
            cohort.append(dict(i=len(cohort)+1,paper=k,part=part,**x))
        reports[part]=dict(dropped=dict(drops),selected=count)
        print(part,reports[part])
    answer=dict(prior=n,exclusions=dh(EXCLUDE),sources=dh(LIST),papers=len(info),
                reused=sorted(overlap),options=fingerprint(options),groups=reports,items=cohort)
    assert {x['paper'] for x in cohort}.isdisjoint(history_set|overlap)
    save(PANEL,answer,check)
    print('Panel',len(cohort),fingerprint(answer))

def span(text,start,end=None):
    return text.encode('utf-16-le')[start*2:None if end is None else end*2].decode('utf-16-le')

def material(d):
    rows={r['paper']:r for r in table(LIST)}
    for item in read(PANEL)['items']:
        s=record(d,rows[item['paper']])
        s['figure']=s['figures'][item['f']]
        before={};whole={}
        for role in ROLES:
            r=item[role]
            t=s[role]
            part=span(t,r['start'],r['end'])
            assert digest(t.encode())==r['whole'] and digest(part.encode())==r['fragment']
            before[role]=dict(op=r['op'],text=part,n=r['endWord']-r['first'],first=r['first'])
            whole[role]=t
        yield item,before,whole

def preview(d):
    samples=[dict(i=x['i'],**v) for x,v,_ in material(d)]
    MATERIAL.parent.mkdir(exist_ok=True)
    save(MATERIAL,samples,False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--check',action='store_true')
    p.add_argument('--preview',action='store_true')
    a=p.parse_args()
    if a.preview:preview(a.directory)
    else:select(a.directory,a.check)
