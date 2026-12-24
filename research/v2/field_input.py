"""Article-level GPABench2 selection. Data only. No upstream programs or models."""
import argparse,gzip,json,re,hashlib,unicodedata,tempfile,subprocess
from collections import Counter,defaultdict
from pathlib import Path
from measure import HERE,OUT,load
from matched import fingerprint,save
from inspection_study import read,dh
from revision_select import history
from snap_sources import old_ids
from fetch_public import PUBLIC,check

BASE=HERE/'fields'
RECEIPT=BASE/'selection.json'
PIN=BASE/'pinned.json'
GROUPS=['quantum','physics','cs']
PARTS=['cal','test','later']
SETS=['PHX','CS']
TASKS=['write','complete','polish']
PROMPTS=(1,4)

def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def clean(s):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
def public_ids(d):
    ids=old_ids(d)
    with gzip.open(OUT/'snap-index.jsonl.gz') as f:
        for line in f:ids.add(json.loads(line)['paper'])
    return ids

def papers(d,group,filename='ground'):
    fname='gpa/'+group+'-'+filename+'.json'
    path=d/fname
    check(path,PUBLIC[fname][1])
    data=read(path)
    assert len(data)==50000 and len(set(v['id'] for v in data.values()))==len(data)
    return data

def month(code):
    v=re.fullmatch(r'(\d{4})\.\d{4,5}',code) or re.fullmatch(r'[a-z.-]+/(\d{4})\d{3}',code)
    if not v:return 0
    ym=int(v.group(1))
    if not 1<=ym%100<=12:return 0
    return (190000 if ym>=9000 else 200000)+ym

def split(d):
    refs=public_ids(d)
    counts=defaultdict(Counter)
    paper=[];work=defaultdict(list)
    for g in SETS:
        for k,v in papers(d,g).items():
            code=v['id'].casefold()
            tags=v.get('categories','').split()
            group='cs' if g=='CS' else ('quantum' if tags[0]=='quant-ph'
                                        else 'cross-listed' if 'quant-ph' in tags else 'physics')
            record=dict(dataset=g,group=group,key=k,identity=code,month=month(code),
                        title=sha(clean(v['title'])),abstract=sha(clean(v['abstract'])))
            for attr in ('identity','title','abstract'):counts[attr][record[attr]]+=1
            paper.append(record)
    stats=Counter()
    for r in paper:
        group=r['group']
        why=('cross-listed' if group=='cross-listed' else
             'no arXiv month' if not r['month'] else
             'format probe' if r['key']=='0' else
             'known ID' if r['identity'] in refs else
             next(('duplicate '+k for k in counts if counts[k][r[k]]>1),None))
        if why:stats[group+'/'+why]+=1
        else:work[group].append(r)
    selected=[]
    for group in GROUPS:
        ordered=sorted(work[group],key=lambda r:(-r['month'],sha('field-time:'+r['identity'])))
        past=sorted(ordered[700:],key=lambda r:sha('field-order:'+r['identity']))
        for name,rows in [('later',ordered[:700]),('cal',past[:1600]),('test',past[1600:3000])]:
            stats[group+'/'+name]=len(rows)
            for r in rows:
                r.update(part=name,owner=len(selected)+1,paper=sha('field-id:'+r['identity']))
                selected.append(r)
        stats[group+'/reserve']=max(0,len(past)-3000)
    assert sum(stats.values())==len(paper)
    assert len({r['paper'] for r in selected})==len(selected)
    return selected,dict(stats)

def content(d,panel):
    for g in SETS:
        chosen=[r for r in panel if r['dataset']==g]
        docs={r['owner']:dict() for r in chosen}
        def add(key,values):
            for r in chosen:
                v=values[r['key']]
                assert v['id'].casefold()==r['identity']
                text=v['abstract']
                assert isinstance(text,str)
                docs[r['owner']][key]=text
        add('original',papers(d,g))
        for k,name in enumerate(TASKS,1):
            for p in PROMPTS:add(name+str(p),papers(d,g,f'gpt_task{k}_prompt{p}'))
        for r in chosen:yield r,docs[r['owner']]

def previous(d):
    yield from history(d)
    for sub in ('local-edits','postedit'):
        for row in load(d/sub/'windows.jsonl'):yield dict(reference='historical',text=row['text'])

def select(d,verify):
    panel,summary=split(d)
    print('Selection',summary,flush=True)
    with tempfile.TemporaryFile() as f:
        def send(x):f.write(json.dumps(x,separators=(',',':')).encode()+b'\n')
        n=m=0
        for row,texts in content(d,panel):
            for text in texts.values():
                send(dict(owner=row['owner'],text=text));n+=1
        print('Checking',n,'selected records and preparing references',flush=True)
        for r in previous(d):
            send(r);m+=1
        print('Previous texts',m,flush=True)
        f.seek(0)
        p=subprocess.run(['node','--max-old-space-size=5500',str(HERE/'field-overlap.cjs')],
                         stdin=f,stdout=subprocess.PIPE,check=True)
        info=json.loads(p.stdout)
    assert info['candidates']==n==len(panel)*7 and info['previous']==m
    old=set(info['earlier']);new=set(info['other'])
    kept=Counter();dates=defaultdict(list)
    for r in panel:
        s=r['owner'];r['prior']=s in old;r['shared']=s in new
        if s in old|new:continue
        key=r['group']+'/'+r['part']
        kept[key]+=1;dates[key].append(r['month'])
    released=[{key:v for key,v in r.items() if key not in ('key','identity','title','abstract')} for r in panel]
    data=dict(manifest=dh(PIN),population=summary,candidates=n,history=m,prior=len(old),shared=len(new),
              dates={k:[min(v),max(v)] for k,v in dates.items()},retained=dict(kept),panel=released,
              input=fingerprint(panel))
    save(RECEIPT,data,verify)
    print('After overlap',len(old|new),len(old),len(new),kept,dh(RECEIPT))

def regenerate(d):
    audit=read(RECEIPT)
    panel,info=split(d)
    assert audit['manifest']==dh(PIN) and audit['population']==info
    for x,y in zip(audit['panel'],panel,strict=True):
        y.update(prior=x['prior'],shared=x['shared'])
        assert all(y[k]==v for k,v in x.items())
    assert audit['input']==fingerprint(panel)
    return [r for r in panel if not r['prior'] and not r['shared']]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    select(a.cache,a.check)
