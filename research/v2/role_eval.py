"""Score fixed role comparisons. Resample papers, including duplicate rows as clusters."""
from collections import Counter
from role_trial import HIST, BASE, TAG, DEV, cached, save, read, score, matrix
import argparse
import numpy as np
OUT=BASE/'evaluation.json'
def scores(r,mode,key,cut):
    pred=r[mode]
    selector=range(len(r['given'])) if mode=='annotated' else r['mapping']
    return [5 if a is None or key=='selective' and pred['margin'][a]<cut
            else pred['winner' if key=='selective' else key][a] for a in selector]
def metric(c):
    v=np.asarray(c)
    true=v.sum(axis=1)
    selected=v[:,:5].sum(axis=0)
    hits=np.diagonal(v)
    p=hits/np.maximum(1,selected)
    r=hits/np.maximum(1,true)
    f=2*hits/np.maximum(1,selected+true)
    return dict(matrix=v.tolist(),n=int(v.sum()),diagonal=int(hits.sum()),
          coverage=selected.sum()/v.sum(),correctWhenOffered=hits.sum()/max(1,selected.sum()),
          macro=float(f.mean()),micro=float(score(v)[2]),precision=p.tolist(),recall=r.tolist(),f1=f.tolist())
def performance(part,items,plan):
    keys=sorted({x['id'] for x in items})
    n=len(keys)
    bucket={v:i for i,v in enumerate(keys)}
    rng=np.random.default_rng(20261223)
    bootstrap=rng.multinomial(n,[1/n]*n,size=5000).astype(float)
    given=sum(len(r['given']) for r in items)
    exact=sum(a==b for x in items for a,b in [(x['given'],x['ranges'])])
    trace=dict(sentences=given,groups=n,abstracts=len(items),automatic=sum(len(x['ranges']) for x in items),
           boundaries=exact,matched=sum(t in r['ranges'] for r in items for t in r['given']),
           missing=sum(t is None for r in items for t in r['mapping']))
    for mode in ('annotated','actual'):
        metrics={};values={}
        for name in [*HIST,*plan['runs'],'selective']:
            by=np.zeros((n,5,6),dtype=np.int64)
            for r in items:by[bucket[r['id']]]+=matrix(r['truth'],scores(r,mode,name,plan['margin']))
            v=metric(by.sum(0))
            resampled=score((bootstrap@by.reshape(n,30)).reshape(-1,5,6))
            values[name]=resampled
            v['interval']=np.quantile(resampled,[.025,.975],axis=0).T.tolist()
            metrics[name]=v
        delta={}
        for name in [plan['base'],'woContext','local','woPos','woWords','woTags']:
            changes=values['winner']-values[name]
            delta[name]=dict(macro=metrics['winner']['macro']-metrics[name]['macro'],
                 micro=metrics['winner']['micro']-metrics[name]['micro'],
                 interval=np.quantile(changes,[.025,.975],axis=0).T.tolist())
        examples=[]
        for j,x in enumerate(items):
            for i,(actual,y) in enumerate(zip(scores(x,mode,'winner',plan['margin']),x['truth'],strict=True)):
                if actual==y:continue
                examples.append([x['number'] or j+1,i+1,TAG[y],TAG[actual] if actual!=5 else 'skipped'])
        trace[mode]=dict(metrics=metrics,delta=delta,errors=examples)
    return trace
def results(check):
    plan,rows=cached()
    groups={part:performance(part,[r for r in rows if r['part']==part],plan) for part in ('dev','test','physics')}
    best=plan['winner'];initial=read(DEV)
    assert best==max(initial['runs'],key=lambda k:(*initial['performance'][k][:2],k))
    assert abs(initial['performance'][best][0]-groups['dev']['annotated']['metrics']['winner']['macro'])<1e-9
    diff=groups['test']['annotated']['delta'][plan['base']]
    allowed=diff['macro']>=.03 and diff['interval'][0][0]>0
    output=dict(groups=groups,internal=plan['base'],entry=allowed,tagOrder=TAG,
       intervals=['macroF1','accuracy','microF1'],threshold=plan['margin']/10000)
    save(OUT,output,check)
    for k,g in groups.items():
        m=g['actual']['metrics']
        print(k,'exact boundaries',g['boundaries'],g['matched'],'of',g['sentences'])
        print('mapped',*[round(m[field]['macro'],4) for field in [plan['base'],'winner','selective']],
             'CI',[round(x,4) for x in g['actual']['delta'][plan['base']]['interval'][0]],
             'eligible',round(m['selective']['coverage'],4),'accuracy',round(m['selective']['correctWhenOffered'],4))
    print('primary pass',allowed)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    results(p.parse_args().check)
