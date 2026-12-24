"""A paired, paper-level comparison of positioning methods on a fixed target grid."""
from pathlib import Path
import json,sys,gzip,hashlib,math
from collections import defaultdict,Counter
import numpy as np
from measure import OUT,ROOT,rate,auc,dump
from mixed import sha
from mixed_eval import roc,interval,SEED
from figure_eval import freeze
from quarter_scores import lines
from contextlib import ExitStack

METHODS=('edits','desklib')
VERSIONS=('single','adjacent','rolling')
BUDGETS={'p05':20,'p01':100}
BASE={'edits':'single','desklib':'adjacent'}
FILE=OUT/'quarter-frozen.json'
R=2400

def unpack():
    with ExitStack() as stack:
        def iterator(name):return lines(stack.enter_context(gzip.open(OUT/('quarter-'+name+'.jsonl.gz'))))
        scores=[iterator(name) for name in METHODS]
        digest=hashlib.sha256();ids=set();papers=set();n=0;clipped=[0,0]
        for a in iterator('index'):
            key=a['paper'];part=a['part']
            assert key not in papers and a['digest'] not in ids
            papers.add(key);ids.add(a['digest'])
            metrics=[];complete=True
            for slot,start,h in a['inputs']:
                digest.update((part+'-'+str(key)+'-'+str(slot)+'-'+str(start)+' '+h+'\n').encode())
                n+=1
                vals=[]
                for j,cursor in enumerate(scores):
                    raw,clip=next(cursor)
                    assert math.isfinite(raw) and clip in (0,1)
                    clipped[j]+=clip;complete&=not clip
                    vals.append(raw)
                metrics.append(vals)
            a['complete']=bool(complete)
            assert len(a['rows'])==4*a['windows'] or a['windows']<5 and not a['rows']
            a['mixed']=bool(a['labels'][0] and sum(a['labels'][2:]))
            a['origin']=np.asarray([r[5] for r in a['rows']],np.int64).reshape(-1,4)
            assert np.all(a['origin'].sum(axis=1)==30)
            a['eligible']=bool(a['rows']) and complete
            a['n']=len(a['inputs']);a['compared']=len(a['rows'])*30
            a['clean']=not (a['seen'] or a['fitted'])
            x=np.empty((len(a['rows']),2,3),dtype=float)
            for i,(slot,quarter,k,neighbors,contexts,y,role) in enumerate(a['rows']):
                assert a['inputs'][k][0:2]==[slot,0] and i%4==quarter
                assert 1<=len(contexts)<=4
                denom=sum(w for j,w in contexts)
                for m in (0,1):
                    s=metrics[k][m]
                    x[i,m]=[s,(2*s+sum(metrics[j][m] for j in neighbors))/(2+len(neighbors)),
                            sum(metrics[j][m]*w for j,w in contexts)/denom]
            a['x']=x
            a['role']=np.array([1 if r[-1]=='introduction120' else 2 if r[-1]=='figure120' else 0 for r in a['rows']],np.int8)
            window=a['origin'].reshape(-1,4,4).sum(axis=1)
            a['boundary']=np.repeat((window[:,0]>0)&(window[:,2]+window[:,3]>0),4)
            for arm,mask in [('negative',window[:,0]==120),('positive',window[:,2]+window[:,3]==120)]:
                get=lambda i:str(key)+'-'+str(a['rows'][i*4][0])
                best=min(np.flatnonzero(mask),key=lambda i:sha('control:'+get(i)),default=None)
                a[arm]=None if best is None else 4*best+int(sha('quarter:'+get(best))[:2],16)%4
            del a['rows'],a['inputs']
            yield a
        for i,s in enumerate(scores):
            assert next(s)==dict(inputs=n,clipped=clipped[i],order=digest.hexdigest(),method=METHODS[i])
            assert next(s,None) is None
        assert len(papers)>=2242

def prepare(data):
    ref=[r['x'][r['negative']] for r in data if r['part']=='cal' and r['eligible'] and r['clean'] and r['negative'] is not None]
    assert len(ref)>=400
    thresholds=np.sort(np.stack(ref),axis=0)[::-1]
    config=dict(n=len(ref),values={},calibration={})
    for j,method in enumerate(METHODS):
        by=config['values'][method]={}
        cal=config['calibration'][method]={}
        for k,v in enumerate(VERSIONS):
            by[v]={name:float(thresholds[len(ref)//d,j,k]) for name,d in BUDGETS.items()}
            cal[v]={name:rate(int((thresholds[:,j,k]>cutoff).sum()),len(ref)) for name,cutoff in by[v].items()}
    freeze(FILE,config)
    print('Quantiles frozen on',len(ref),'separate originals',flush=True)
    return config

def describe(rows):
    eligible=[r for r in rows if r['eligible']]
    return dict(articles=len(rows),fitted=sum(int(r['fitted']) for r in rows),seen=sum(int(r['seen']) for r in rows),
        clean=sum(r['clean'] for r in rows),small=sum(r['windows']<5 for r in rows),clipped=sum(not r['complete'] for r in rows),
        eligible=len(eligible),mixed=sum(r['mixed'] for r in eligible),inputs=sum(r['n'] for r in rows),
        prose=sum(sum(r['prose']) for r in rows),body=sum(r['body'] for r in rows),
        compared=sum(r['compared'] for r in eligible),windows=sum(r['windows'] for r in eligible),
        original=sum(r['negative'] is not None for r in eligible),modified=sum(r['positive'] is not None for r in eligible))

def resample(n):
    # Multinomial paper weights preserve every alignment of arms and thresholds.
    indices=np.random.default_rng(SEED).integers(n,size=(R,n))
    counts=np.zeros((R+1,n));counts[0]=1
    for i,row in enumerate(indices,1):counts[i]=np.bincount(row,minlength=n)
    return counts

def tally(data,condition=None):
    # Include label 1 for the secondary strict precision, never as a primary positive.
    records=[]
    for r in data:
        include=condition(r) if condition else slice(None)
        y=r['origin'][include]
        marked=r['alert'][include]
        if not len(y):continue
        records.append(np.r_[y.sum(axis=0),y[marked].sum(axis=0),int(marked.any()),int(np.sum(marked&(y[:,0]==30)))])
    return np.stack(records) if records else np.empty((0,10))

def measures(t,weights):
    if not len(t):return None,{}
    a=weights@t if weights is not None else t.sum(axis=0,keepdims=True)
    h,u,p,s,H,U,P,S,flag,original=a.T
    with np.errstate(divide='ignore',invalid='ignore'):
        ratios=dict(precision=(P+S)/(P+S+H),strictPrecision=(P+S)/(P+S+H+U),recall=(P+S)/(p+s),
                    f1=2*(P+S)/(P+S+H+p+s),false=H/h,paraphrase=P/p,summary=S/s,synonym=U/u)
    counts=a[0].astype(int).tolist()
    # No true positive class exists in the historical negative control.
    # F1 and precision there cannot measure detection quality.
    if not sum(counts[2:4]):
        for k in ('precision','strictPrecision','f1'):ratios[k][:]=np.nan
    point=dict(articles=len(t),words=counts[:4],flagged=counts[4:8],any=rate(counts[8],len(t)),
               originalAlerts=counts[9],perK=1000*counts[9]/counts[0] if counts[0] else None)
    for k,v in ratios.items():
        point[k]=interval(v) if weights is not None else ([float(v[0])] if np.isfinite(v[0]) else None)
    return point,ratios

def review(data,cfg,screen=True):
    output={}
    clean=[r for r in data if r['eligible'] and (not screen or r['clean'])]
    test=[r for r in clean if r['part']=='test']
    prior=[r for r in clean if r['part']=='later']
    mixed=[r for r in test if r['mixed']]
    def choose(r,arm,m,k):
        i=r[arm]
        return np.nan if i is None else r['x'][i,m,k]
    strata={'mixed':(mixed,None),'boundary':(mixed,lambda r:r['boundary']),
            'introduction':(mixed,lambda r:r['role']==1),'figure':(mixed,lambda r:r['role']==2),
            'whole':(test,None),'later':(prior,None)}
    sizes={key:sum(bool(np.any(f(r))) if f else 1 for r in rows) for key,(rows,f) in strata.items()}
    weights={g:resample(n) if screen and n>=20 else None for g,n in sizes.items()}
    for j,method in enumerate(METHODS):
        by=output[method]={}
        comparisons={}
        for k,v in enumerate(VERSIONS):
            item=by[v]={}
            a,b=[np.asarray([choose(r,key,j,k) for r in test]) for key in ('negative','positive')]
            if screen:item['auc']=roc(a,b)
            else:item['auc']=[auc(a[np.isfinite(a)],b[np.isfinite(b)])]
            for budget,q in cfg['values'][method][v].items():
                measure=item[budget]={'cutoff':q}
                for name,vals in [('fpr',a),('tpr',b),('lateFpr',np.array([choose(r,'negative',j,k) for r in prior]))]:
                    measure[name]=rate(int(np.sum(vals>q)),int(np.sum(np.isfinite(vals))))
                for r in test+prior:r['alert']=r['x'][:,j,k]>q
                for name,(rows,selector) in strata.items():
                    table=tally(rows,selector)
                    assert len(table)==sizes[name]
                    measure[name],ratios=measures(table,weights[name])
                    if not screen or not ratios:continue
                    if v==BASE[method]:comparisons[name,budget]=ratios
                    if v=='rolling':
                        base=comparisons[name,budget]
                        change=measure[name]['change']={}
                        for target in ('precision','recall','f1','false'):
                            delta=ratios[target]-base[target]
                            change[target]=interval(delta) if weights[name] is not None else None
                            if target=='f1' and name=='mixed':
                                assert np.all(np.isfinite(delta))
                                change['adjustedLower']=float(np.quantile(delta[1:],.0125))
    return output

def check(data,cfg,screen):
    test=[r for r in data if r['eligible'] and r['clean'] and r['part']=='test']
    n=sum(r['mixed'] for r in test)
    gates={}
    for method in METHODS:
        b=screen[method][BASE[method]]['p05']
        a=screen[method]['rolling']['p05']
        delta=a['mixed']['change']
        flags=dict(enough=bool(cfg['n']>=400 and a['fpr'][1]>=400 and n>=500),
            f1=delta['adjustedLower']>0,boundary=a['boundary']['change']['f1'][1]>0,recall=delta['recall'][0]>=-.01,
            fpr=a['fpr'][2]<=.06,controlIncrease=a['fpr'][2]-b['fpr'][2]<=.01,
            historical=a['later']['false'][0]-b['later']['false'][0]<=.01)
        gates[method]=dict(ready=all(flags.values()),requirements=flags)
        print(method,gates[method])
    return gates

def main():
    if '--freeze' not in sys.argv and not FILE.is_file():raise ValueError('Freeze calibration first')
    data=list(unpack())
    cfg=prepare(data)
    if '--freeze' in sys.argv:return
    results={}
    for condition in ['unfiltered','screened']:
        use=condition=='screened'
        panel={p:describe([r for r in data if r['part']==p and (not use or r['clean'])]) for p in ['cal','test','later']}
        metrics=review(data,cfg,use)
        results[condition]=dict(counts=panel,metrics=metrics)
    results['gate']=check(data,cfg,results['screened']['metrics'])
    freeze(OUT/'quarter-comparison.json',results)

if __name__=='__main__':main()
