"""Verify each classifier request by digest, plus the three portable abstract scores."""
import argparse,hashlib,json,math,subprocess,tempfile
from pathlib import Path
from brief_input import HERE,BASE,PLAN,NAME,FUNCTION,records,install,sha,dh,save,read,cached as units,parse
from paragraph_score import CLASSIFIERS
from trace_scores import checkrow
SCORES=BASE/'values.jsonl.gz'
COST=BASE/'timing.json'
QUICK=('rank','shift','combined')
METHODS=QUICK+CLASSIFIERS
def score(d,check,timing):
    root=d/NAME
    _,used=units()
    meta=read(PLAN)
    if check:assert SCORES.exists()
    with tempfile.TemporaryFile() as out:
        path=root/'windows.jsonl'
        h=hashlib.sha256()
        timings={k:dict(setup=set(),ms=[],clipped=0) for k in CLASSIFIERS}
        for i,(w,v,*z) in enumerate(zip(records(path),parse(records(path),'stats'),
                           *[records(root/(k+'.jsonl')) for k in CLASSIFIERS],strict=True)):
            # The original unit length is from the parser. Recheck the request hash.
            x=dict(id=w['id'],hash=sha(w['text']),**v)
            assert x['hash']==used[i]
            for k,r in zip(CLASSIFIERS,z,strict=True):
                assert r['id']==w['id'] and r['hash']==used[i]
                x[k]={s:r[s] for s in ('raw','margin','clipped')}
                timings[k]['setup'].add(r['setup'])
                timings[k]['ms'].append(r['ms'])
                timings[k]['clipped']+=int(r['clipped'])
            out.write(json.dumps(x,allow_nan=False,separators=(',',':')).encode()+b'\n')
            h.update((x['id']+' '+x['hash']+'\n').encode())
        assert i+1==meta['inputs'] and h.hexdigest()==meta['ordered']
        install(out,SCORES,True)
    if timing:
        q={}
        for k,p in timings.items():
            q[k]=dict(**read(root/(k+'-component.json')),setup=sorted(p['setup']),
                    inputs=len(used),ms=math.fsum(p['ms'])/len(used),seconds=math.fsum(p['ms'])/1000,clipped=p['clipped'])
        save(COST,dict(source=dh(SCORES),plan=dh(PLAN),timing=q),False)
def cached():
    m=read(PLAN);t=read(COST)
    assert t['source']==dh(SCORES) and t['plan']==dh(PLAN)
    data,used=units();h=hashlib.sha256()
    lengths={}
    for r in data:
        for v in r['views'].values():
            if v['reason']=='ok':
                assert lengths.setdefault(v['slot'],v['n'])==v['n']
    values=[]
    for i,r in enumerate(records(SCORES)):
        checkrow(i,dict(**r,n=lengths[i]),h)
        assert r['hash']==used[i] and all(math.isfinite(r[k]) for k in QUICK)
        values.append(dict(clips=[k for k in CLASSIFIERS if r[k]['clipped']],
                           **{k:r[k] if k in QUICK else r[k]['margin'] for k in METHODS}))
    assert len(values)==m['inputs'] and h.hexdigest()==m['ordered']
    for k,s in t['timing'].items():
        assert s['component']==k and min(s['setup'])>0 and s['inputs']==len(values)
        assert abs(s['ms']*len(values)-s['seconds']*1000)<1e-6
        assert s['clipped']==sum(k in r['clips'] for r in values)
    for r in data:
        for v in r['views'].values():
            if v['reason']!='ok':continue
            val=values[v['slot']]
            if val['clips']:v['reason']='clipped'
            v['score']={k:val[k] for k in METHODS}
    return data,values
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('root',type=Path,nargs='?')
    g=a.add_mutually_exclusive_group();g.add_argument('--check',action='store_true');g.add_argument('--timing',action='store_true')
    x=a.parse_args()
    if x.root:score(x.root,x.check,x.timing)
    data,values=cached()
    print('Verified',len(data),'entries and',len(values),'inputs')
