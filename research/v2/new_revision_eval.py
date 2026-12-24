"""No tuning. Compare six frozen statistics on identical groups of papers."""
import argparse
from collections import Counter
import numpy as np
from new_revision_score import (APPLICATION,SUBMITTED,DEV,TIME,OUTPUT,DEST,read,dh,save,cached,BUDGETS,LOCK)
from paper_intervals import GroupIndex,interval
from measure import rate,auc
RESULT=DEST/'evaluation.json'
ARMS=['original','light','rewrite']
METHODS=['half','final','combined','desklib','luca','amount']
def reason(row,required):
    for k in ['initial',*required]:
        r=row['fields'][k]
        if 'skip' in r:return k+'/'+r['skip']
        if r['clipped']:return k+'/clipped'
    return 'ok'
def select(rows,required):
    counts=Counter()
    good=[]
    for r in rows:
        why=reason(r,required)
        if why=='ok':good.append(r)
        else:counts[why]+=1
    return good,dict(total=len(rows),available=len(good),omitted=dict(counts))
def column(rows,k,m):
    return np.asarray([v['fields'][k]['scores'][m] for v in rows],dtype=float)
def length(rows,k):return np.asarray([v['fields'][k]['n'] for v in rows])
def one(rows,k,m,b,cuts):
    threshold=cuts[m][b]
    values=column(rows,k,m)
    alarms=values>threshold
    words=length(rows,k)
    return dict(cut=threshold,rate=rate(int(alarms.sum()),len(rows)),words=int(words.sum()),
        perK=1000*int(alarms.sum())/int(words.sum()),flaggedWords=int(words[alarms].sum()))
def comparison(rows,k,cuts):
    ids=[r['code'] for r in rows]
    n=len(ids)
    assert n==len(set(ids)) and n>1
    index=GroupIndex(ids)
    z={}
    flags={}
    for m in METHODS:
        a=column(rows,'original',m);v=column(rows,k,m)
        sort=index.compare(ids,a,v,[])
        assert abs(sort['value']-auc(a,v))<1e-12
        within=(v>a).astype(float)+.5*(a==v)
        r=dict(auc=sort['value'],interval=sort['ci'],within=index.describe(within))
        for b in BUDGETS:
            ca=cuts[m][b]
            h=a>ca;y=v>ca
            flags[b,m]=h,y
            tp=int(y.sum());fp=int(h.sum())
            hit=one(rows,k,m,b,cuts);ctrl=one(rows,'original',m,b,cuts)
            p=hit['flaggedWords'];q=ctrl['flaggedWords']
            r[b]=dict(old=ctrl,detected=hit,missed=n-tp,selected=tp+fp,
                 precision=tp/(tp+fp) if tp+fp else None,recall=tp/n,
                 wordF1=2*p/(hit['words']+p+q))
        z[m]=r
    delta={b:{m:{k:index.change(flags[b,'half'][j],flags[b,m][j])
        for j,k in enumerate(['fp','tp'])} for m in METHODS if m!='half'} for b in BUDGETS}
    return dict(n=n,methods=z,difference=delta)
def changes(rows,cuts):
    out={}
    bands=[0,.05,.10,.20,.30,.40,.6,1.]
    for k in ARMS:
        r=column(rows,k,'amount')
        z=dict(quartiles=np.quantile(r,[.25,.5,.75]).tolist(),byMagnitude=[])
        labels=np.searchsorted(bands[1:-1],r,side='right')
        for j,(a,b) in enumerate(zip(bands,bands[1:])):
            w=labels==j
            z['byMagnitude'].append(dict(low=a,high=b,n=int(w.sum()),hits={
                m:int((column(rows,k,m)[w]>cuts[m]['p05']).sum()) for m in ['half','final']}))
        assert sum(a['n'] for a in z['byMagnitude'])==len(rows)
        z['revisions']=dict(withClues=sum(bool(v['fields'][k]['clues']) for v in rows),
            movedSentence=sum(v['fields'][k]['counts']['moved']>0 for v in rows),
            atLeastOneRevision=sum(v['fields'][k]['counts']['revised']>0 for v in rows),
            hints=dict(Counter(s for v in rows for s in v['fields'][k]['clues'])))
        out[k]=z
    return out
def cluster(labels,k):
    # Resample entire labels. Sessions and papers are not exchangeable.
    values=np.array([x[k] for x in labels])
    sizes=np.array([x['n'] for x in labels])
    n=len(values)
    rng=np.random.default_rng(20261223)
    w=rng.multinomial(n,np.ones(n)/n,10000)
    return dict(groups=n,above=int(values.sum()),total=int(sizes.sum()),equal=float(np.mean(values/sizes)),
                interval=interval((w@values)/(w@sizes)))
def participation():
    x=read(SUBMITTED)
    result={}
    for arm,v in x['stats'].items():
        z={k:a for k,a in v.items() if k!='clusters'}
        for b in BUDGETS:
            z[b]={k:{col:cluster(r,k+'_'+b) for col,r in v['clusters'].items()} for k in ['half','final']}
        result[arm]=z
    return result
def evaluate():
    allrows=cached()
    total=read(LOCK)['records'];focus=allrows[:total]
    test,sample=select(focus,ARMS)
    cuts=read(DEV)['cuts']
    prior=read(OUTPUT)['primary']['arms']['half']['p05']['polish'][2]
    out=dict(summary=sample,prior=prior,files={p.name:dh(p) for p in (TIME,APPLICATION,SUBMITTED,LOCK,DEV,OUTPUT)})
    out['changes']=changes(test,cuts)
    out['control']={}
    for key,pool in [('full',allrows),('additional',allrows[total:]),('selected',focus)]:
        good,info=select(pool,['original'])
        out['control'][key]=dict(sample=info,rates={b:{m:one(good,'original',m,b,cuts) for m in METHODS} for b in BUDGETS})
    result={}
    for k in ARMS[1:]:
        use,sz=select(focus,['original',k])
        main=comparison(test,k,cuts)
        side=comparison(use,k,cuts)
        result[k]=dict(main=main,individual=side,population=sz)
    out['edits']=result
    alerts={}
    for k in ARMS:
        alerts[k]=dict(above=[r['number'] for r in test if r['fields'][k]['scores']['half']>cuts['half']['p05']],
            belowOrAt=[r['number'] for r in test if r['fields'][k]['scores']['half']<=cuts['half']['p05']])
    out['alerts']=alerts
    out['excluded']=[dict(number=r['number'],reason=reason(r,ARMS)) for r in focus if reason(r,ARMS)!='ok']
    out['participation']=participation()
    out['indicators']={k:prior-result[k]['main']['methods']['half']['p05']['recall']>=.25 for k in ARMS[1:]}
    out['indicators']['false']=result['light']['main']['methods']['half']['p05']['old']['rate'][2]>.10
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    x=p.parse_args()
    res=evaluate()
    save(RESULT,res,x.check)
    print('Quantum stress',res['summary'],res['indicators'],dh(RESULT))
    for label in ['light','rewrite']:
        for m,v in res['edits'][label]['main']['methods'].items():
            print(label,m,round(v['auc'],3),[(v[b]['old']['rate'][0],v[b]['detected']['rate'][0]) for b in BUDGETS])
    for label,v in res['participation'].items():
        print(label,v['total'],v['evaluated'],[v[b]['half']['article']['above'] for b in BUDGETS])
