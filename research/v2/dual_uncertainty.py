"""Secondary paper uncertainty, article exposure and repeated score checks."""
import argparse
import numpy as np
from paper_intervals import GroupIndex,interval
from figure_eval import ingest,sample as histories
from dual_eval import (cached,prepare,matched,sample,apply,readings,read,save,dh,
                       CONFIG,RESULT,BASE,SINGLE,PRIMARY,FORMS,values,BUDGETS)
from measure import rate
OUT=BASE/'uncertainty.json'
ORDER=[*SINGLE,PRIMARY]

def repeat(rows,scores,form,limits):
    older=histories(ingest(None)[0],'cal','all',True)
    prior=[older[x['paper']]['original'][120,form] for x in rows]
    latest=[scores[x[form]] for x in rows]
    assert len(rows)==1373 and all(a['hash']==b['hash'] for a,b in zip(prior,latest,strict=True))
    out={}
    for m in SINGLE:
        a=np.array([x[m] for x in prior]);b=np.array([x[m]['margin'] for x in latest])
        diff=np.abs(a-b)
        out[m]=dict(n=len(a),max=float(diff.max()),different=int(sum(diff>0)),large=int(sum(diff>1e-3)),
                    changed={k:int(sum((a>v)!=(b>v))) for k,v in limits[m]['guard'].items()})
    return out
def ratios(tp,fp,possible,total_h):
    def test(a,b):
        return np.divide(a,b,out=np.full(len(a),np.nan),where=b>0)
    return dict(precision=test(tp,tp+fp),recall=test(tp,possible),f1=test(2*tp,possible+tp+fp),
                spill=test(fp,total_h))

def location(g,limits,goal):
    idx=GroupIndex([x['paper'] for x in g])
    labs=np.array([x['mix'] for x in g])
    h,t=labs[:,0],labs[:,2]
    outputs={k:{} for k in ORDER}
    grid=values(g)
    totals=idx.w@np.stack([idx.totals(h),idx.totals(t)],axis=1)
    for b in BUDGETS:
        draws={}
        for m in ORDER:
            selected=(grid[m]>limits[m]['guard'][b])
            tp,fp=t*selected,h*selected
            sums=idx.w@np.stack([idx.totals(tp),idx.totals(fp)],axis=1)
            draws[m]=ratios(sums[:,0],sums[:,1],totals[:,1],totals[:,0])
            a=goal['methods'][m][b]
            assert a['rewrite']==tp.sum() and a['original']==fp.sum()
            outputs[m][b]={k:interval(x) for k,x in draws[m].items()}
        for m in SINGLE:
            outputs[m][b]['difference']={k:interval(v-draws[m][k]) for k,v in draws[PRIMARY].items()}
    return outputs
def exposure(g,limits):
    h=[r for r in g if r['origin']=='original']
    papers={r['paper'] for r in h}
    raw=values(h)
    a={}
    for m in ORDER:
        a[m]={}
        for b in BUDGETS:
            flag=raw[m]>limits[m]['guard'][b]
            any_hit={x['paper'] for x,k in zip(h,flag,strict=True) if k}
            a[m][b]=dict(windows=rate(int(flag.sum()),len(h)),papers=rate(len(any_hit),len(papers)))
    return a
def differences(g,goal):
    _,_,a,b=sample(g)
    labels=[x['paper'] for x in a]
    idx=GroupIndex(labels)
    h=values(a);t=values(b)
    v={};draws=[]
    for m in ORDER:
        v[m]=idx.compare(labels,h[m],t[m],draws)
        assert v[m]==goal['paired']['methods'][m]['auc']
    return {m:dict(point=v[PRIMARY]['value']-v[m]['value'],ci=interval(draws[-1]-draws[j])) for j,m in enumerate(SINGLE)}
def run(check):
    rows,scores=cached()
    grouped,_=prepare(rows,scores)
    test=matched(grouped['test'])
    originals=grouped['archive']
    config,result=read(CONFIG),read(RESULT)
    assert dh(CONFIG)==result['config']
    out=dict(result=dh(RESULT))
    for f in FORMS:
        choices=config[f];limits=choices['cuts']
        for r in test:r['value']=apply(readings(scores[r[f]]),choices['reference'])
        a=[x for x in test if not x['mix'][1] and not x['mix'][3]]
        z=[x for x in a if x['mix'][0] and x['mix'][2]]
        out[f]=dict(repeat=repeat(originals,scores,f,limits),papers=exposure(test,limits),
                    auc=differences(test,result[f]),
                    comparable=location(a,limits,result[f]['tokens']['comparable']),
                    boundary=location(z,limits,result[f]['tokens']['boundary']))
    save(OUT,out,check)
    print('Repeated reference',out['raw']['repeat'],dh(OUT),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    run(p.parse_args().check)
