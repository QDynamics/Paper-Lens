"""§55. Score each selected prefix alone. The ordinary command checks score archives offline."""
import argparse
import gzip
import json
import math
from pathlib import Path
import sys
import time

from edge_inputs import HERE, ROOT, LOCAL, STORE, enc, reading, saved, sha, walk
from whole_scores import DEVICE, OFFSETS, environment

def file(name):
    return HERE/('edge-'+name+'.jsonl.gz')

def plans(name):
    assert name in LOCAL
    files=[STORE,DEVICE,HERE/'edge_scores.py',HERE/'whole_scores.py',ROOT/'scripts/classifiers.json',
           ROOT/'scripts/classify.py',ROOT/'scripts/fetch_classifiers.py',ROOT/'lib/adapters.js']
    return dict(schema='paper-lens-edge-scores/1',info=environment(name),
                files={f.relative_to(ROOT).as_posix():sha(f.read_bytes()) for f in files})

def inputs(records):
    for r in records:
        yield from walk(r)

def run(name,records,texts):
    sys.path.insert(0,str(ROOT/'scripts'))
    from classify import Session
    sess=Session(name)
    h=plans(name)
    d=sess.det
    assert h['info']==dict(component=name,precision=d.precision,device=d.device,
                            revision=d.revision,torch=d.torch.__version__)
    buf=[]
    start=time.perf_counter()
    seconds=0
    n=0
    for i,(v,t) in enumerate(zip(inputs(records),texts,strict=True)):
        sess.cache.clear()
        before=time.perf_counter()
        result=sess.check(t)
        seconds+=time.perf_counter()-before
        assert result['fingerprint']==v['key'] and result['evaluated']==len(set(t))
        assert len(result['rows'])==len(t)
        buf.append(enc([v['key'],result['rows']]))
        n+=len(t)
        if (i+1)%2500==0:
            print(name,i+1,'/',len(texts),'selections,',n,'windows, seconds',round(seconds,2),flush=True)
    h.update(setup=sess.setup,scoreSeconds=seconds,loopSeconds=time.perf_counter()-start)
    return enc(h)+b''.join(buf)

def checked(name,records,data=None):
    if data is None:data=gzip.decompress(file(name).read_bytes())
    cfg=plans(name)
    lines=map(json.loads,data.splitlines())
    h=next(lines)
    assert {k:h[k] for k in cfg}==cfg
    assert 0<h['setup']<math.inf and 0<h['scoreSeconds']<=h['loopSeconds']<math.inf
    sets=[]
    for v,(key,scores) in zip(inputs(records),lines,strict=True):
        assert key==v['key']
        seen={}
        for b,r in zip(v['spans'],scores,strict=True):
            assert set(r)=={'raw','margin','clipped'} and type(r['clipped']) is bool
            assert all(math.isfinite(f) for f in r['raw'])
            assert abs(r['margin']-max(x-y for x,y in zip(r['raw'],OFFSETS[name],strict=True)))<1e-8
            assert seen.setdefault(b['hash'],r)==r
        sets.append(scores)
    return h,sets

def archive(name,records,texts,create):
    buf=run(name,records,texts)
    h,rows=checked(name,records,buf)
    if create:
        with file(name).open('xb') as f:f.write(gzip.compress(buf,compresslevel=6,mtime=0))
    _,old=checked(name,records)
    diff=sum(r!=s for a,b in zip(rows,old,strict=True) for r,s in zip(a,b,strict=True))
    print(name,'different raw windows',diff,'of',sum(map(len,rows)),'setup',round(h['setup'],2),
          'scoreSeconds',round(h['scoreSeconds'],2),flush=True)
    return diff

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path,help='Rebuild and verify the transient prefix inputs.')
    p.add_argument('--engine',choices=(*LOCAL,'both'))
    p.add_argument('--run',action='store_true',help='Explicitly request the installed detector(s).')
    p.add_argument('--record',action='store_true',help='Create new score files. Refuse to overwrite.')
    a=p.parse_args()
    names=LOCAL if a.engine in (None,'both') else [a.engine]
    if (not __debug__ or a.run and (not a.cache or not a.engine)
        or a.record and (not a.run or any(file(k).exists() for k in names))):
        p.error('Use assertions. To score, specify an engine and the local public source cache. Record only to new files.')
    records,texts=reading(a.cache) if a.cache else (saved(),None)
    if a.run:
        print('Selections',len(texts),'windows',sum(map(len,texts)),flush=True)
        changes=[archive(k,records,texts,a.record) for k in names]
        if any(changes):raise SystemExit('New inference differs from previous results. Files were not changed.')
    for k in names:
        h,y=checked(k,records)
        print(k,len(y),'requests,',sum(map(len,y)),'windows,',
              sum(s['clipped'] for r in y for s in r),'clipped,',sha(file(k).read_bytes()))
