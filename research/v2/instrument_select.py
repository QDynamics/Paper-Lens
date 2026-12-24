"""Partition the independently selected instrument papers before writing any examples."""
import argparse
from collections import Counter,defaultdict
import json, re, subprocess, tempfile
from pathlib import Path
from measurement_sources import EXTRA,INDEX,validate
from strict_eval import table
from matched import sample,expose,earlier,fingerprint,save,HOST,read_file,digest,HERE
from measure import load

PANEL=EXTRA/'assignment.json'
PICTURES=EXTRA/'figures.json'
PRIOR=EXTRA/'claim-sample.json'
TOPICS=('optics','devices')
INTENT=('specialist journal','interdisciplinary physics','concise experimental report')
def data(d):
    return {r['paper']:sample(d,r,'measurement') for r in table(INDEX) if r['status']=='ok'}
def old_texts(d):
    yield from earlier(d)
    for sub in ('matched-study','matched-app','conpara-test','conpara-cal','snap-test','snap-validation'):
        with (d/sub/'windows.jsonl').open('rb') as f:
            for line in f:yield dict(reference='historical',text=json.loads(line)['text'])
    for r in json.loads((HERE/'matched-drafts.json').read_bytes()):
        for role in ('abstract','introduction','figure'):yield dict(reference='historical',text=r[role])

def select(d,check):
    validate()
    prior=json.loads(PRIOR.read_bytes())
    exclude={z['paper'] for z in prior['selected']}
    articles=data(d)
    groups={r['paper']:r['split'] for r in table(INDEX)}
    parts=defaultdict(list)
    for r in load(d/'measurement'/'windows.jsonl'):
        if r['origin']!='caption':parts[r['paper']].append(r['text'])
    with tempfile.TemporaryFile() as f:
        def send(x):f.write(json.dumps(x,separators=(',',':'),ensure_ascii=True).encode()+b'\n')
        for p,r in articles.items():
            send(dict(paper=p,abstract=r['abstract'],introduction=r['introduction'],controls=parts[p],
                      figures=[x['text'] for x in r['figures']]))
        total=0
        for r in old_texts(d):send(r);total+=1
        print(len(articles),'candidate papers,',total,'prior rows',flush=True)
        f.seek(0)
        rows=json.loads(subprocess.run(['node','--max-old-space-size=6200',str(HERE/'matched-select.cjs'),'--instrument'],
                   stdin=f,stdout=subprocess.PIPE,check=True).stdout)
    assert [r['paper'] for r in rows]==list(articles)
    picked=[]
    for topic in TOPICS:
        n=0
        for item in sorted(rows,key=lambda x:digest(('instrument-draft:'+x['paper']).encode())):
            p=item['paper']
            if groups[p]!=topic:continue
            item['part']=topic
            if item['status']!='ok':continue
            if p in exclude:item['status']='claim review';continue
            src=articles[p]
            show=expose(src,item['idx'])
            if not show['note']:item['status']='no notes';continue
            if n>=30:continue
            assert not item['reused']
            picked.append(p)
            item['intent']=INTENT[n%3]
            item['prompt']=fingerprint(show)
            item['target']=fingerprint([src['abstract'],src['introduction'],src['figures'][item['idx']]['text']])
            item['figure']=show['figure'];item['media']=show['media'];item['doi']=show['doi']
            n+=1
        print(topic,n,Counter(r['status'] for r in rows if r.get('part')==topic),flush=True)
    assert set(picked).isdisjoint(exclude)
    study=dict(references=total,claimSelection=fingerprint(prior['selected']),picked=picked,items=rows)
    save(PANEL,study,check)
    print('Draft set',len(picked),fingerprint(study))

def packages(d):
    study=json.loads(PANEL.read_bytes())
    byid={r['paper']:r for r in study['items']}
    meta={r['paper']:r for r in table(INDEX)}
    for p in study['picked']:
        t=byid[p]
        article=sample(d,meta[p],'measurement')
        card=expose(article,t['idx'])
        orig={k:article[k] for k in ('abstract','introduction')}
        orig['figure']=article['figures'][t['idx']]['text']
        assert fingerprint(card)==t['prompt'] and fingerprint(list(orig.values()))==t['target']
        yield {**card,'intent':t['intent'],'part':t['part']},orig

def media(d,check):
    folder=d/'measurement'/'cards'
    folder.mkdir(exist_ok=True)
    known=json.loads(PICTURES.read_bytes()) if PICTURES.is_file() else None
    cards=[]
    for idx,(card,_) in enumerate(packages(d)):
        key=card['paper'];file=card['media']
        if not re.fullmatch(re.escape(key)+r'\.1/[a-zA-Z0-9._-]+\.(?:jpe?g|png)',file,re.I):raise ValueError('Figure location')
        label=key+Path(file).suffix.lower()
        if known and known[idx]['status']!='ok':
            cards.append(known[idx]);continue
        data=read_file(HOST+file,folder/label)
        if not data.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')):raise ValueError('Figure file format')
        rec=dict(paper=key,name=label,url=HOST+file,status='ok',sha256=digest(data),size=len(data))
        save(folder/(key+'.json'),card,False)
        cards.append(rec)
        print(idx+1,rec['status'],flush=True)
    save(PICTURES,cards,check)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--select',action='store_true')
    p.add_argument('--media',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.select:select(a.path,a.check)
    if a.media:media(a.path,a.check)
    if not a.select and not a.media:p.error('Choose --select or --media')
