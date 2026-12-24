"""§48. Re-batch frozen text and measure numerical repeatability. Never store the prose."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys
import time
from length_inputs import HERE,ROOT,ARMS,INPUT,WINDOWS,verify,sha,encode
from length_scores import CLASSIFIERS,OFFSETS,COMPONENT,read,RUNTIME
from measure import load

TEMPORAL=HERE/'results'/'temporal-scores.jsonl.gz'
WIDTH=32
SIZES={'early':3625,'later':2051,'revision':220}
CODES=('standard','single','remove','shuffle')
def ledger(engine):
    return HERE/('batch-'+engine+'.jsonl.gz')

def inputs():
    out={name:[] for name in SIZES}
    for r in map(json.loads,gzip.decompress(TEMPORAL.read_bytes()).splitlines()):
        if r['part'] not in ('early','later') or r['fitted'] or r['prior']:continue
        for x in r['views']:
            if not x['complete']:continue
            if x['origin']=='abstract':
                if x['size']!=0 or not 80<=x['n']<=360:continue
            else:
                assert x['origin'] in ('introduction','figure')
                assert x['size']==x['n'] and x['n'] in (60,120)
            out[r['part']].append(dict(paper=r['paper'],hash=x['hash'],n=x['n'],role=x['origin']+str(x['size'])))
    for x in verify():
        for arm in ARMS:
            v=x['fields'][arm]
            out['revision'].append(dict(paper=x['number'],hash=v.get('release',v)['hash'],n=v['n'],
                                        role='abstract0',arm=arm))
    for name,v in out.items():
        assert len(v)==SIZES[name] and len({x['hash'] for x in v})==len(v)
        assert len({x['paper'] for x in v})=={'early':909,'later':466,'revision':55}[name]
    return out

def material(cache,stage,rows):
    texts={}
    for source in (cache/'temporal'/WINDOWS,stage/WINDOWS):
        for v in load(source):
            texts[sha(v['text'].encode())]=v['text']
    return {name:[texts[x['hash']] for x in items] for name,items in rows.items()}

def methods():
    paths=[TEMPORAL,INPUT,RUNTIME,HERE/'batch_study.py',ROOT/'scripts'/'classify.py',
       ROOT/'scripts'/'classifiers.json',ROOT/'lib'/'signals.js',ROOT/'lib'/'physics-guard.json',ROOT/'lib'/'budgets.json']
    return {str(p.relative_to(ROOT).as_posix()):sha(p.read_bytes()) for p in paths}

def frames(order,width):
    for i in range(0,len(order),width):
        yield order[i:i+width]

def scenarios(src):
    ids=list(range(len(src)))
    perm=sorted(ids,key=lambda i:sha(('batch-order-pl/1/'+src[i]['hash']).encode()))
    yield 'standard',ids,WIDTH
    yield 'single',ids,1
    yield 'shuffle',perm,WIDTH

def plan(e,src):
    return dict(schema='paper-lens-batch/1',component=e,inputs=sha(encode(src)),width=WIDTH,files=methods())

def execute(e,src,texts):
    sys.path.insert(0,str(ROOT/'scripts'))
    from classify import Session,fingerprint
    runner=Session(e)
    det=runner.det
    cfg=dict(component=e,revision=det.revision,device=det.device,precision=det.precision,torch=det.torch.__version__)
    assert cfg=={k:read(RUNTIME)['records'][e][k] for k in COMPONENT}
    clocks={k:time.get_clock_info(k).resolution for k in ('perf_counter','monotonic')}
    details=dict(**plan(e,src),environment=cfg,setup=runner.setup,counts={},resolution=clocks)
    buffer=[]
    for cohort,meta in src.items():
        group=texts[cohort]
        trials=[{} for _ in meta]
        counts={k:dict(calls=0,items=0,evaluated=0,seconds=0,sessionSeconds=0) for k in (*CODES,'hotReverse','hotRemove')}
        def step(indices,mode,prior=None):
            if not indices:return
            if prior is None:runner.cache.clear()
            chosen=[group[i] for i in indices]
            before=time.perf_counter()
            result=runner.check(chosen)
            elapsed=time.perf_counter()-before
            assert result['fingerprint']==fingerprint(chosen)
            assert result['evaluated']==(len(indices) if prior is None else 0)
            for i,row in zip(indices,result['rows'],strict=True):
                if prior is None:
                    assert mode not in trials[i]
                    trials[i][mode]=row
                else:
                    assert trials[i][prior]==row
            t=counts[mode]
            t['items']+=len(indices)
            t['calls']+=1
            t['seconds']+=elapsed
            t['sessionSeconds']+=result['seconds']
            t['evaluated']+=result['evaluated']
        for mode,ids,width in scenarios(meta):
            for j,positions in enumerate(frames(ids,width)):
                step(positions,mode)
                if mode=='standard':
                    step(positions[::-1],'hotReverse','standard')
                    step(positions[1:],'hotRemove','standard')
                    step(positions[1:],'remove')
                if mode=='single' and j%500==499:print(e,cohort,mode,j+1,flush=True)
            print(e,cohort,mode,counts[mode]['items'],round(counts[mode]['seconds'],3),flush=True)
        details['counts'][cohort]=counts
        for i,(x,y) in enumerate(zip(meta,trials,strict=True)):
            assert sha(group[i].encode())==x['hash']
            buffer.append(encode(dict(cohort=cohort,i=i,**x,readings=y)))
    return encode(details)+b''.join(buffer)

def verified(e,data=None,src=None):
    if src is None:src=inputs()
    if data is None:data=gzip.decompress(ledger(e).read_bytes())
    info,*rows=map(json.loads,data.splitlines())
    assert {k:info[k] for k in plan(e,src)}==plan(e,src)
    assert info['environment']=={k:read(RUNTIME)['records'][e][k] for k in COMPONENT}
    assert info['setup']>0
    cursor=iter(rows)
    for name,meta in src.items():
        counts=info['counts'][name]
        n=len(meta)
        blocks=math.ceil(n/WIDTH)
        for mode,t in counts.items():
            kept=mode in ('remove','hotRemove')
            assert t['items']==(n-blocks if kept else n)
            calls=n if mode=='single' else blocks-(1 if kept and n%WIDTH==1 else 0)
            assert t['calls']==calls,(name,mode,t['calls'],calls)
            # Windows Python 3.12 monotonic() may read zero across a short cache hit.
            # Retain that clock separately. Require the high-resolution check to be positive.
            assert 0<t['seconds']<math.inf,(name,mode,t)
            assert 0<=t['sessionSeconds']<math.inf
            assert t['evaluated']==(0 if mode.startswith('hot') else t['items'])
        for i,v in enumerate(meta):
            row=next(cursor)
            assert {k:w for k,w in row.items() if k!='readings'}==dict(cohort=name,i=i,**v)
            required=set(CODES)-({'remove'} if i%WIDTH==0 else set())
            assert set(row['readings'])==required
            for obs in row['readings'].values():
                assert set(obs)=={'margin','raw','clipped'} and type(obs['clipped']) is bool
                assert all(math.isfinite(x) for x in obs['raw'])
                expected=max(q-p for p,q in zip(OFFSETS[e],obs['raw'],strict=True))
                assert abs(expected-obs['margin'])<1e-8
    assert next(cursor,None) is None
    return info,rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path)
    p.add_argument('--stage',type=Path)
    p.add_argument('--engine',choices=CLASSIFIERS)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__:p.error('Assertions required.')
    if bool(a.source)!=bool(a.stage) or a.record and not a.source:p.error('Specify both source directories.')
    meta=inputs()
    texts=material(a.source,a.stage,meta) if a.source else None
    for e in ([a.engine] if a.engine else CLASSIFIERS):
        dest=ledger(e)
        if a.record and dest.exists():raise FileExistsError(dest)
        if texts:
            data=execute(e,meta,texts)
            h,r=verified(e,data,meta)
            if a.record:
                with dest.open('xb') as f:f.write(gzip.compress(data,mtime=0))
            assert r==verified(e,src=meta)[1]
        h,r=verified(e,src=meta)
        print('Verified',e,len(r),h['inputs'],flush=True)

if __name__=='__main__':main()
