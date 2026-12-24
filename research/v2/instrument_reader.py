"""Keep the reader task disjoint from the new numeric and drafting tasks."""
import argparse,json
from collections import defaultdict
from pathlib import Path
from physics import extract
from measure import load
from instrument_select import EXTRA,INDEX,PANEL,PRIOR,TOPICS,table,digest,save

def prepare(d,check):
    exclude={r['paper'] for r in json.loads(PRIOR.read_bytes())['selected']}
    lock=json.loads(PANEL.read_bytes())
    exclude.update(lock['picked'])
    exclude.update(r['paper'] for r in lock['items'] if r['reused'])
    rows=load(d/'measurement'/'windows.jsonl')
    roles=defaultdict(set)
    for r in rows:
        if r['paper'] in exclude:continue
        if (r['origin']=='abstract' and 80<=r['n']<=360) or (r['origin'] in ('figure','introduction') and r['size']==120):
            roles[r['paper']].add(r['origin'])
    names={r['paper']:r['split'] for r in table(INDEX)}
    papers=[]
    for k in TOPICS:
        group=sorted((p for p in roles if len(roles[p])==3 and names[p]==k),key=lambda p:digest(('instrument-reading:'+p).encode()))
        print(k,len(group),'eligible')
        papers.extend(group[:10])
    assert len(set(papers))==20 and not set(papers)&exclude
    data=[]
    for p in papers:
        blocks,status=extract(d/'measurement'/'xml'/(p+'.xml'))
        assert status=='ok'
        for role in ('abstract','introduction','figure'):
            text=blocks[role]
            data.append(dict(paper=p,role=role,text=text,digest=digest(text.encode())))
    save(EXTRA/'reading-set.json',[{k:v for k,v in r.items() if k!='text'} for r in data],check)
    save(d/'reading-instrument.json',data,False)
    print(len(papers),'new papers,',len(data),'excerpts')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    prepare(a.path,a.check)
