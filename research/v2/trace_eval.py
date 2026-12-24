"""Evaluation of three within-abstract views. Select on validation data, compare once on test."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,math,statistics
import numpy as np
from trace_scores import read,save,dh,BASE,META,SCORES,TIMES,cached,CHANNELS
from trace_input import PANEL
from measure import rate,auc
from matched import fingerprint
PICK=BASE/'selection.json'
RESULT=BASE/'outcomes.json'
METHODS=['remove','single','near','average']
NAMES=[k+'-'+m for k in CHANNELS for m in ['whole']+METHODS]
OLD=[k+'-whole' for k in CHANNELS]
BUDGETS={'p05':20,'p01':100}
R=4000
SEED=20261224
def inputs():
    return {p.name:dh(p) for p in [PANEL,META,SCORES,TIMES,Path(__file__)]}
def readings(docs,scores,part):
    out=[]
    for r in docs:
        if r['part']!=part or r['reason']!='ok':continue
        x=dict(label=r['label'],condition=r['condition'],key=r['key'],owner=r['owner'],n=r['count'],
               total=r['total'],partial=r['partial'],base=r['base'],lines=[])
        for l in r['lines']:
            a,b,c=[scores[v] for v in l['views']]
            m={k:[scores[r['base']][k]-c[k],a[k],b[k]] for k in CHANNELS}
            x['lines'].append(dict(i=l['i'],start=l['start'],end=l['end'],n=l['n'],y=l['y'],raw=m))
        x['whole']={k:scores[r['base']][k] for k in CHANNELS}
        out.append(x)
    return out
def normalize(rows):
    x=[l for r in rows if r['label']=='human' for l in r['lines']]
    def moment(k,j):
        v=[l['raw'][k][j] for l in x]
        return [statistics.fmean(v),statistics.pstdev(v)]
    return dict(n=len(x),means={k:[moment(k,i) for i in range(3)] for k in CHANNELS})
def select(rows,parameters):
    for x in rows:
        y=x['lines']
        x['score']={};x['where']={}
        for k in CHANNELS:
            z=parameters['means'][k]
            v=[p['raw'][k] for p in y]
            def avg(u):return statistics.fmean((a-m)/s for a,(m,s) in zip(u,z,strict=True))
            for j,m in enumerate(METHODS):
                q=[a[j] if j<3 else avg(a) for a in v]
                best=max(range(len(q)),key=q.__getitem__)
                x['score'][k+'-'+m]=q[best]
                x['where'][k+'-'+m]=best
            x['score'][k+'-whole']=x['whole'][k]
            x['where'][k+'-whole']=x['where'][k+'-remove']
        x['where']['first']=0
        x['where']['longest']=max(range(len(y)),key=lambda i:y[i]['n'])
    return rows
def full(r):
    return 2*r['y']>=r['n'] and r['y']>0
def hit(r,k):
    return full(r['lines'][r['where'][k]])
def f1(t,n,y):
    return dict(true=t,marked=n,gold=y,precision=t/n if n else None,
                recall=t/y if y else None,f1=2*t/(n+y) if n+y else None)
def thresholds(rows):
    v=[r for r in rows if r['label']=='human']
    out={}
    for k in NAMES:
        x=sorted([r['score'][k] for r in v],reverse=True)
        out[k]={'n':len(x)}
        for tag,den in BUDGETS.items():
            j=(len(x)+1)//den
            assert j>0
            out[k][tag]=x[j-1]
            out[k][tag+'Alerts']=sum(a>x[j-1] for a in x)
    return out
def summary(rows):
    n=len(rows)
    m=[r for r in rows if r['label']=='mixed']
    y=sum(r['total'] for r in m)
    a=sum(l['y'] for r in m for l in r['lines'])
    return dict(abstracts=n,topics=len({r['owner'] for r in rows}),
      classes=dict(Counter(r['label'] for r in rows)),conditions=dict(Counter(r['label']+'/'+r['condition'] for r in rows)),
      originalWords=sum(r['n'] for r in rows if r['label']=='human'),mixedWords=sum(r['n'] for r in m),
      generatedWords=y,eligibleWords=sum(l['n'] for r in m for l in r['lines']),eligibleGenerated=a,
      sentences=sum(len(r['lines']) for r in m),partial=sum(r['partial'] for r in rows),
      ceiling=rate(sum(any(full(l) for l in r['lines']) for r in m),len(m)))
def location(m,k):
    q=[r['lines'][r['where'][k]] for r in m]
    return dict(majority=rate(sum(full(x) for x in q),len(q)),any=rate(sum(x['y']>0 for x in q),len(q)),
                tokens=f1(sum(x['y'] for x in q),sum(x['n'] for x in q),sum(r['total'] for r in m)))
def split(rows):
    return tuple([r for r in rows if r['label']==name] for name in ['human','mixed','ai'])
def metrics(rows,k,t):
    h,m,g=split(rows)
    def yes(x):return x['score'][k]>t
    def label(v):
        return dict(alert=rate(sum(map(yes,v)),len(v)),
          located=rate(sum(yes(r) and hit(r,k) for r in v),len(v)) if v[0]['label']=='mixed' else None)
    sub=defaultdict(list)
    for r in m+g:sub[r['label']+'/'+r['condition']].append(r)
    picked=[r['lines'][r['where'][k]] for r in h+m if yes(r)]
    return dict(threshold=t,human=label(h)['alert'],perK=1000*sum(map(yes,h))/sum(r['n'] for r in h),
                falseWords=sum(r['lines'][r['where'][k]]['n'] for r in h if yes(r)),
                mixed=label(m),generated=label(g)['alert'],
                byCondition={n:label(z) for n,z in sub.items()},
                tokens=f1(sum(q['y'] for q in picked),sum(q['n'] for q in picked),sum(r['total'] for r in m)))
def selectdev(analysis):
    tasks=[k for k in NAMES if k not in OLD and analysis[k]['p05']['human'][2]<=.08]
    if not tasks:return None
    return min(tasks,key=lambda k:(-analysis[k]['p05']['mixed']['located'][2],analysis[k]['p05']['human'][2],k))
def topic_resampling(rows):
    keys=sorted({r['owner'] for r in rows});n=len(keys)
    b=np.random.default_rng(SEED).integers(n,size=(R,n))
    freq=np.array([np.bincount(u,minlength=n) for u in b],dtype='float64')
    lookup={v:i for i,v in enumerate(keys)}
    return tuple(freq[:,[lookup[r['owner']] for r in y]] for y in split(rows))
def weighted_auc(h,g,u,v):
    # Weighted concordance via stable tie bounds. Paired topics receive the same multiplier.
    idx=np.argsort(h);p=h[idx]
    ranks=np.c_[np.zeros(R),np.cumsum(u[:,idx],axis=1)]
    l=np.searchsorted(p,g,side='left');r=np.searchsorted(p,g,side='right')
    values=((ranks[:,l]+ranks[:,r])*v).sum(axis=1)*.5/(v.sum(axis=1)*u.sum(axis=1))
    return [auc(h,g),*np.quantile(values,[.025,.975]).tolist()]
def assess(rows,bounds,ci):
    h,m,g=split(rows)
    assert h and m and g
    stats={k:location(m,k) for k in ['first','longest']+[n for n in NAMES if n not in OLD]}
    methods={}
    if ci:a,b,c=topic_resampling(rows)
    for k in NAMES:
        def vector(v):return np.array([r['score'][k] for r in v])
        out={tag:metrics(rows,k,bounds[k][tag]) for tag in BUDGETS}
        if ci:
            out['aucMixed']=weighted_auc(vector(h),vector(m),a,b)
            out['aucAI']=weighted_auc(vector(h),vector(g),a,c)
        methods[k]=out
    return dict(sample=summary(rows),pure=stats,methods=methods)
def paired(rows,bounds,k,j):
    _,m,_=split(rows);_,b,_=topic_resampling(rows)
    def hit_list(name):
        return np.array([r['score'][name]>bounds[name]['p05'] and hit(r,name) for r in m],dtype=int)
    x,y=hit_list(k),hit_list(j)
    diff=x-y
    result=b@diff/b.sum(axis=1)
    return dict(delta=float(diff.mean()),gain=int((diff>0).sum()),loss=int((diff<0).sum()),
        interval=np.quantile(result,[.025,.975]).tolist(),adjusted=np.quantile(result,[.025/4,1-.025/4]).tolist())
def acceptance(choice,data,rows,bounds):
    p=data['methods']
    controls=data['sample']['classes']['human'];mixed=data['sample']['classes']['mixed']
    if not choice:return dict(passed=False,reason='no development candidate')
    baseline=choice.split('-')[0]+'-whole'
    best=max(OLD,key=lambda v:p[v]['p05']['mixed']['located'][2])
    comparisons={v:paired(rows,bounds,choice,v) for v in OLD}
    a=p[choice]['p05'];b=p[baseline]['p05']
    rules=dict(power=min(controls,mixed)>=100,false=a['human'][2]<=.075,
               added=a['human'][2]-b['human'][2]<=.02,words=a['tokens']['f1']>=b['tokens']['f1'],
               improvement=all(comparisons[v]['adjusted'][0]>0 for v in [best,baseline]))
    return dict(passed=all(rules.values()),same=baseline,best=best,rules=rules,paired=comparisons)
def choose(docs,scores,check):
    dev=readings(docs,scores,'derive')
    normal=normalize(dev)
    cal=select(readings(docs,scores,'cal'),normal)
    bounds=thresholds(cal)
    val=select(readings(docs,scores,'valid'),normal)
    data=assess(val,bounds,False)
    choice=selectdev(data['methods'])
    save(PICK,dict(inputs=inputs(),normal=normal,derive=summary(dev),calibration=summary(cal),
                   thresholds=bounds,development=data,choice=choice),check)
    print('Development choice',choice,summary(val)['classes'],dh(PICK),flush=True)
def test(docs,scores,check):
    s=read(PICK)
    assert s['inputs']==inputs()
    x=select(readings(docs,scores,'test'),s['normal'])
    data=assess(x,s['thresholds'],True)
    decision=acceptance(s['choice'],data,x,s['thresholds'])
    exclusions=Counter(v['part']+'/'+v['reason'] for v in docs)
    exclusions_by_class=Counter(v['part']+'/'+v['label']+'/'+v['reason'] for v in docs)
    count=Counter((r['part']+'/'+('short' if r['count']<80 else 'long' if r['count']>360 else 'parse'))
        for r in docs if r['reason']=='abstract')
    save(RESULT,dict(seed=SEED,resamples=R,selection=dh(PICK),sampled=fingerprint(x),exclusions=dict(exclusions),
                     byLabel=dict(exclusions_by_class),length=dict(count),data=data,gate=decision),check)
    print('Complete',decision['passed'],data['sample']['classes'],dh(RESULT),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['choose','test'])
    p.add_argument('--check',action='store_true');a=p.parse_args()
    docs,scores=cached()
    (choose if a.mode=='choose' else test)(docs,scores,a.check)
