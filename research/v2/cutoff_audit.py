"""Calibration and test variation at the original budgets. Frozen scores only.

The empirical ROC quantities below are descriptive. The code does not return
test-set thresholds, train a score or feed a threshold back to the app.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from cutoff_inputs import HERE,panels,BUDGETS,read

DEST=HERE/'cutoff-audit.json'
REPS=2000
DENOM=(20,100)
BATCH=48
NAMES=('fpr','tpr','rocAt','meanLowRoc')
def number(v):
    assert np.isfinite(v)
    return round(float(v),9)
def interval(v):
    return list(map(number,np.quantile(v,[.025,.975],method='linear')))
def counts(rng,n,d):
    draws=rng.integers(0,n,size=(d,n),dtype=np.int64)+np.arange(d)[:,None]*n
    return np.bincount(draws.ravel(),minlength=d*n).reshape(d,n)
def prefix(w,order):
    out=np.zeros((len(w),len(order)+1),dtype=np.int64)
    np.cumsum(w[:,order],axis=1,out=out[:,1:])
    return out

class Scores:
    def __init__(self,x,y):
        self.horder=np.argsort(x,kind='stable')
        self.aorder=np.argsort(y,kind='stable')
        self.h=x[self.horder]
        self.a=y[self.aorder]
        self.lo=np.searchsorted(self.h,self.a,'left')
        self.hi=np.searchsorted(self.h,self.a,'right')
    def evaluate(self,cut,wx,wy):
        # Rows of wx/wy contain the multiplicities of papers within each draw.
        # The zeroth draw is the untouched sample, without any resampling.
        hp=prefix(wx,self.horder)
        ap=prefix(wy,self.aorder)
        x,y=len(self.h),len(self.a)
        assert np.all(hp[:,-1]==x) and np.all(ap[:,-1]==y)
        i=np.searchsorted(self.h,cut,side='right')
        j=np.searchsorted(self.a,cut,side='right')
        cal_only=np.stack([1-i/x,1-j/y],axis=-1)
        fpr=1-np.take_along_axis(hp,i,axis=1)/x
        tpr=1-np.take_along_axis(ap,j,axis=1)/y
        # At a variant's score, g and t are counts of higher and tied originals.
        hi=hp[:,self.hi]
        g=x-hi
        t=hi-hp[:,self.lo]
        weight=wy[:,self.aorder]/y
        top=[];mean=[]
        for den in DENOM:
            # Work in scaled original counts to avoid left/right rounding at ties.
            z=x-den*g
            span=den*t
            w=np.minimum(np.maximum(z,0),span)
            b=w/np.maximum(span,1)
            # No negative tied: include the upper vertical endpoint of the ROC.
            hit=np.where(t>0,b,z>=0)
            area=np.where(t>0,b*(z-w/2),np.maximum(z,0))/x
            top.append(np.sum(weight*hit,axis=1))
            mean.append(np.sum(weight*area,axis=1))
        return np.stack([fpr,tpr,np.stack(top,axis=1),np.stack(mean,axis=1)],axis=-1),cal_only

def calibrate(controls,orders,k,ws):
    # Reapply exactly the panel's order statistic, then its maximum rule
    # for the separate physics and archive references (if both are used).
    blocks=[]
    for ref,order0,indices,w in zip(controls,orders,k,ws,strict=True):
        values=[]
        for m,order in enumerate(order0):
            p=prefix(w,order)[:,1:]
            ix=np.stack([np.count_nonzero(p<=j,axis=1) for j in indices],axis=1)
            values.append(ref[order,m][ix])
        blocks.append(np.stack(values,axis=-1))
    return np.maximum.reduce(blocks)
def generate(panel,replicates=REPS,batch=BATCH):
    meta,cs,h,a,fixed=panel.confirm()
    engines=[Scores(x,y) for x,y in zip(h.T,a.T)]
    orders=[[np.argsort(col,kind='stable') for col in c.T] for c in cs]
    k=[panel.thresholds(len(c)) for c in cs]
    methods=panel.methods
    seed=int(hashlib.sha256(('paper-lens-budget/1:'+panel.name).encode()).hexdigest()[:16],16)
    # Independent streams let the results stay invariant to the batch size.
    streams=[np.random.Generator(np.random.PCG64(s)) for s in np.random.SeedSequence(seed).spawn(len(cs)+2)]
    cutoffs=[];samples=[];conditional=[]
    for pos in range(0,replicates+1,batch):
        n=min(batch,replicates+1-pos)
        def resample(size,source):
            data=counts(source,size,n-int(pos==0))
            if pos==0:data=np.vstack([np.ones((1,size),dtype=np.int64),data])
            return data
        ws=[resample(len(c),rng) for c,rng in zip(cs,streams)]
        wh=resample(len(h),streams[-2])
        wa=wh if panel.paired else resample(len(a),streams[-1])
        cut=calibrate(cs,orders,k,ws)
        if pos==0:np.testing.assert_array_equal(cut[0],fixed)
        cutoffs.append(cut)
        z=[engine.evaluate(cut[:,:,m],wh,wa) for m,engine in enumerate(engines)]
        samples.append(np.stack([v[0] for v in z],axis=2))
        conditional.append(np.stack([v[1] for v in z],axis=2))
    raw=np.concatenate(samples)
    cond=np.concatenate(conditional)
    bounds=np.concatenate(cutoffs)
    assert raw.shape==(replicates+1,2,len(methods),4) and np.all(np.isfinite(raw))
    assert raw.min()>=-1e-9 and raw.max()<=1+1e-9
    assert np.all(raw[:,:,:,3]<=raw[:,:,:,2]+1e-10)
    assert np.all(raw[:,1,:,2:]<=raw[:,0,:,2:]+1e-10)
    assert np.allclose(raw[0,:,:,:2],cond[0])
    def columns(x):
        return {key:[number(x[0,j]),*interval(x[1:,j])] for j,key in enumerate(NAMES)}
    meta.update(first=methods[0],budgets={},seed=str(seed))
    for b,name in enumerate(BUDGETS):
        sub=meta['budgets'][name]={}
        for i,m in enumerate(methods):
            digits=bounds[1:,b,i]
            # Use unrounded quantiles in the same strict comparison as the app.
            low,high=np.quantile(digits,[.025,.975],method='linear')
            uncertain=lambda x:int(((x[:,i]>low)&(x[:,i]<=high)).sum())
            at=columns(raw[:,b,i])
            fp,tp=panel.expected[m,name][1:]
            assert number(fp/len(h))==at['fpr'][0] and number(tp/len(a))==at['tpr'][0]
            sub[m]=dict(historicalCounts=[fp,tp],cut=[number(fixed[b,i]),number(low),number(high)],
                        thresholdSensitive=[uncertain(h),uncertain(a)],
                        calibrationOnly=dict(fpr=interval(cond[1:,b,i,0]),tpr=interval(cond[1:,b,i,1])),
                        joint=at)
            if i:sub[m]['delta']=columns(raw[:,b,i]-raw[:,b,0])
    return meta

def signatures():
    sources=['cutoff_inputs.py','cutoff_audit.py','fields/scores.json.gz','fields/selection.json',
        'fields/comparison.json','fields/calibration.json','field_eval.py','field_run.py','figure_eval.py',
        'ledger_eval.py',*['results/'+s for s in ['ledger-final.json','ledger-reference.json',
        'ledger-develop-scores.jsonl.gz','ledger-prospective-scores.jsonl.gz','fig-study-index.json.gz',
        'fig-study-scores.json.gz','fig-study-frozen.json','fig-study.json']]]
    return {s:hashlib.sha256((HERE/s).read_bytes()).hexdigest() for s in sources}
def run(record):
    out=dict(schema='paper-lens-calibration-audit/1',methods=signatures(),replicates=REPS,panels={})
    if not record:saved=read(DEST)
    for p in panels():
        entry=generate(p)
        if not record:assert saved['panels'][p.name]==entry,p.name
        out['panels'][p.name]=entry
        print(p.name,'n',entry['originals'],entry['variants'],flush=True)
    assert len(out['panels'])==16
    if record:
        with DEST.open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,indent=1,allow_nan=False);f.write('\n')
    else:assert out==saved
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true',help='Create a new ledger. By default recompute and compare.')
    run(p.parse_args().record)
