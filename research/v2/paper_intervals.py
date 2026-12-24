"""Reproducible paper bootstrap. A complete paper is the sampling unit, even with many derivatives."""
import numpy as np
from measure import rate,auc

SEED=20261223
REPS=10000
AUC_REPS=2000
def interval(draws,limits=(.025,.975)):
    valid=draws[np.isfinite(draws)]
    if not len(valid):return None
    return np.quantile(valid,list(limits)).tolist()

class GroupIndex:
    def __init__(self,owners,replicates=REPS):
        self.papers, self.ids, amount=np.unique(owners,return_inverse=True,return_counts=True)
        if not len(owners):raise ValueError('Empty panel')
        self.n=len(self.papers)
        self.amount=amount.astype(float)
        self.reps=replicates
        weights=np.full(self.n,1/self.n)
        rng=np.random.default_rng(SEED)
        self.w=rng.multinomial(self.n,weights,replicates).astype(float)
        self.den=self.w@self.amount
        assert np.all(self.den>0)
    def totals(self,v):
        assert len(v)==len(self.ids)
        return np.bincount(self.ids,weights=np.asarray(v,dtype=float),minlength=self.n)
    def draws(self,v):
        total=self.totals(v)
        return self.w@total/self.den
    def describe(self,v):
        v=np.asarray(v)
        assert len(v)==len(self.ids)
        return dict(value=float(v.mean()),equalPaper=float(np.mean(self.totals(v)/self.amount)),
                    ci=interval(self.draws(v)) if self.n>=2 else None)
    def hits(self,y,words):
        y=np.asarray(y,dtype=bool)
        assert len(words)==len(y)==len(self.ids)
        words=np.asarray(words)
        x=self.describe(y)
        x.update(rate=rate(int(y.sum()),len(y)),perK=1000*int(y.sum())/int(words.sum()),
                 coverage=int(words[y].sum())/int(words.sum()),anyPaper=int(np.sum(self.totals(y)>0)))
        return x
    def change(self,a,b):
        diff=np.asarray(a,dtype=int)-np.asarray(b,dtype=int)
        assert np.all(np.abs(diff)<=1)
        return dict(**self.describe(diff),gained=int((diff>0).sum()),lost=int((diff<0).sum()))
    def pair_matrix(self,origins,original,positive):
        """Row i, column j sums wins incl. half ties, all variants in i vs controls in j."""
        assert len(self.ids)==len(positive) and len(origins)==len(original)
        order=np.searchsorted(self.papers,np.asarray(origins))
        assert np.all(order<self.n) and np.array_equal(self.papers[order],origins)
        negative=np.bincount(order,minlength=self.n).astype(float)
        assert np.all(negative>0)
        # Sort the variant array once. Column wins can be computed on a cumulative
        # histogram over all original scores, including repeated scores.
        x=np.asarray(positive)
        h=np.asarray(original)
        wins=np.empty((self.n,self.n),dtype=float)
        for k in range(self.n):
            z=np.sort(h[order==k])
            counts=np.searchsorted(z,x,side='left')+np.searchsorted(z,x,side='right')
            wins[:,k]=self.totals(counts)*.5
        return wins,negative
    def compare(self,origins,original,positive,draws=None):
        wins,negative=self.pair_matrix(origins,original,positive)
        point=float(wins.sum()/len(original)/len(positive))
        direct=auc(np.asarray(original),np.asarray(positive))
        assert abs(direct-point)<1e-12
        w=self.w[:AUC_REPS]
        weighted=np.sum((w@wins)*w,axis=1)
        denominator=self.den[:len(w)]*(w@negative)
        if draws is not None:draws.append(weighted/denominator)
        return dict(value=direct,ci=interval(weighted/denominator) if self.n>=2 else None,
                    equalPaper=float((wins/self.amount[:,None]/negative[None,:]).mean()))
    def paired(self,origins,negative,positive,arms):
        """Difference of two AUCs using identical papers and bootstrap weights."""
        a,b=arms
        draws=[]
        z={k:self.compare(origins,negative[k],positive[k],draws) for k in (a,b)}
        z['change']=dict(value=z[a]['value']-z[b]['value'],
                         equalPaper=z[a]['equalPaper']-z[b]['equalPaper'],
                         ci=interval(draws[0]-draws[1]) if self.n>=2 else None)
        return z
