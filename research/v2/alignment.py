"""Frozen sentence matches before and after a rule change. Paired intervals by article."""
import argparse,sys,tempfile,json,gzip,subprocess
from collections import defaultdict
from authors import source,manual,key,sha
from measure import OUT,HERE,dump
from pathlib import Path
import numpy as np

def pairs(folder,split):
    for part,paper,r in source(folder,[split]):
        human={tuple(x) for x in manual(r)}
        exact={tuple(x) for x in r['auto_identical_alignment']}
        edges=defaultdict(list)
        for x,y in r['alignment']:
            a,b=key(x)[0],key(y)[0]
            assert b==a+1 and x in r[str(a)] and y in r[str(b)]
            kind=2 if (x,y) in human else 0 if (x,y) in exact else 1
            edges[a].append((x,y,kind))
        for v,links in sorted(edges.items()):
            def read(version):
                group=r[str(version)]
                ids=sorted(group,key=key)
                return {k:i for i,k in enumerate(ids)},[(key(k)[1],group[k]) for k in ids]
            sa,a=read(v)
            sb,b=read(v+1)
            yield dict(a=a,b=b,links=[(sa[x],sb[y],t) for x,y,t in links],
                part=part,paper=sha('arxivedits:'+paper)[:18],version=v)

def evaluate(d,split,variant,check=False):
    dest=OUT/('links-'+split+'-'+variant+'.json.gz')
    if d is None:return json.loads(gzip.decompress(dest.read_bytes()))
    with tempfile.TemporaryFile() as f:
        for p in pairs(d,split):f.write(json.dumps(p,ensure_ascii=True).encode()+b'\n')
        f.seek(0)
        cmd=['node',str(HERE/'alignment.cjs'),variant]
        rows=list(map(json.loads,subprocess.run(cmd,stdin=f,stdout=subprocess.PIPE,check=True).stdout.splitlines()))
        if check or dest.exists():assert rows==json.loads(gzip.decompress(dest.read_bytes()))
        else:dest.write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode(),mtime=0))
    return rows
def measure(rows):
    attrs=['n','tp','manual','reviewed','changed','revised','identical','exact','predicted','covered']
    by=defaultdict(lambda:np.zeros(len(attrs)))
    for r in rows:by[r['paper']]+=np.array([r[k] for k in attrs])
    table=np.array([by[k] for k in sorted(by)])
    rng=np.random.default_rng(20261223)
    sampled=table[rng.integers(len(table),size=(2000,len(table)))].sum(axis=1)
    total=table.sum(axis=0)
    n,tp,manual,match,ch,rev,unch,hit,pred,covered=np.vstack([total,sampled]).T
    metrics=dict(precision=tp/pred,recall=tp/n,f1=2*tp/(n+pred),restricted=tp/covered,
        coverage=covered/pred,manual=match/manual,otherChanged=rev/ch,identical=hit/unch)
    return dict(papers=len(by),versions=len(rows),counts=dict(zip(attrs,total.astype(int).tolist()))),metrics
def ci(arr):return [float(arr[0]),*np.quantile(arr[1:],[.025,.975]).tolist()]
def summary(before,after):
    out={}
    for view in ['given','parsed']:
        select=lambda rows:[r for r in rows if r['view']==view]
        a,m=measure(select(before))
        rec=out[view]=dict(old=a)
        rec['old']['metrics']={k:ci(v) for k,v in m.items()}
        if after:
            assert [(r['paper'],r['version'],r['n'],r['view']) for r in before]==[(r['paper'],r['version'],r['n'],r['view']) for r in after]
            b,n=measure(select(after))
            b['metrics']={k:ci(v) for k,v in n.items()}
            rec.update(current=b,delta={k:ci(n[k]-v) for k,v in m.items()})
            rec['passGate']=bool(rec['delta']['manual'][1]>0 and rec['delta']['precision'][0]>=-.005)
        print(view,'manually reviewed',a['counts']['manual'],*['%s P %.3f R %.3f manual %.3f'%(k,z['metrics']['precision'][0],z['metrics']['recall'][0],z['metrics']['manual'][0]) for k,z in rec.items() if k in ['old','current']],rec.get('passGate'))
    return out

if __name__=='__main__':
    opt=argparse.ArgumentParser()
    opt.add_argument('input',nargs='?',type=Path)
    opt.add_argument('--split',choices=['dev','train','test'],required=True)
    opt.add_argument('--old',action='store_true')
    opt.add_argument('--check',action='store_true')
    opt.add_argument('--cached',action='store_true')
    a=opt.parse_args()
    if a.cached:a.input=None
    else:assert a.input
    first=evaluate(a.input,a.split,'old',a.check)
    second=None if a.old else evaluate(a.input,a.split,'current',a.check)
    panel=summary(first,second)
    path=OUT/('links-'+a.split+'.json')
    if not a.old:
        if a.check or a.cached or path.exists():assert json.loads(path.read_bytes())==panel
        else:dump(path,panel)
