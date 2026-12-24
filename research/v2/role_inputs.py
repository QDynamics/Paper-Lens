"""Build CSAbstruct and quantum-physics roles without exposing target labels to JS."""
from pathlib import Path
from collections import Counter
import json,hashlib,subprocess
import argument_sources as sources
from claim_run import SAMPLE,read,sha,encode,save
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=HERE/'roles'
PANEL=BASE/'physics.json'
LABELS=BASE/'tags.csv'
TAG=['background','objective','method','result','other']
CODES='BOMRX'
def physics(d):
    from new_revision_prepare import retained
    sample=set(read(SAMPLE))
    return [(r['number'],r['code'],a) for r,a,_,_ in retained(d) if r['number']>60 and r['code'] not in sample]
def node(code,buf):
    return json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,input=buf))
def normalized(d):
    papers=physics(d)
    assert len(papers)==52
    raw=node("""const {structure}=require('./lib/structure');
        const texts=JSON.parse(require('fs').readFileSync(0,'utf8'));
        console.log(JSON.stringify(texts.map(text=>
          structure(text,'plain','abstract').sentences.map(s=>[s.start,s.end,s.text]))));""",encode([s for _,_,s in papers]))
    return [dict(number=n,id=id,full=text,sentences=lines) for (n,id,text),lines in zip(papers,raw,strict=True)]
def screen(d,check):
    data,summary=sources.split(d,'cs')
    seen={k for group in data.values() for row in group for k in sources.keys(row)}
    out=[];excluded=[]
    for r in normalized(d):
        text=r.pop('full')
        key=set(sources.keys(dict(sentences=[x[-1] for x in r['sentences']])))
        if seen.intersection(key):
            excluded.append(r['number'])
            continue
        seen.update(key)
        z=r.pop('sentences')
        out.append(dict(**r,hash=sha(text),ranges=[[a,b] for a,b,t in z],sentences=[sha(t) for a,b,t in z]))
    panel=dict(segments=sum(len(z['ranges']) for z in out),removed=excluded,quantum=out,cs=summary)
    save(PANEL,panel,check)
    return panel
def groups(d,base):
    if base=='physics':
        known={x['number']:x for x in read(PANEL)['quantum']}
        for r in normalized(d):
            v=known.get(r['number'])
            if v is None:continue
            assert r['id']==v['id'] and v['hash']==sha(r['full']) and v['sentences']==[sha(t) for a,b,t in r['sentences']]
            yield r
        return
    panels,_=sources.split(d,'cs')
    for r in panels[base]:
        text=' '.join(r['sentences'])
        lines=[];a=0
        for s in r['sentences']:
            b=a+len(s.encode('utf-16-le'))//2
            lines.append([a,b,s]);a=b+1
        assert len(r['labels'])==len(lines)
        yield dict(id=sources.group(r),full=text,sentences=lines,labels=[TAG.index(k) for k in r['labels']])
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('directory',type=Path)
    p.add_argument('--check',action='store_true')
    p.add_argument('--show',nargs=2,type=int)
    a=p.parse_args()
    obj=screen(a.directory,a.check)
    print('Available manuscripts',len(obj['quantum']),'sentences',obj['segments'],'other exclusions',obj['removed'])
    if a.show:
        for r in groups(a.directory,'physics'):
            if a.show[0]<=r['number']<=a.show[-1]:
                print(r['number'],' | '.join(line[-1] for line in r['sentences']))
