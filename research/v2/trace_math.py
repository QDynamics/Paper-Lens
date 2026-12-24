"""Check tied scores against brute-force comparisons and replicated topic rows."""
import numpy as np
from measure import auc
import trace_eval as t,brief_eval as b

def brute(h,g):
    return sum(float(v>w)+.5*float(v==w) for v in g for w in h)/(len(h)*len(g))
def fixture():
    r=np.random.default_rng(32)
    for n in [3,7,100]:
        x,y=r.integers(0,8,size=(2,n))
        one=np.ones((4000,n))
        a=t.weighted_auc(x,y,one,one)
        raw=brute(x,y)
        assert np.allclose(a,[raw]*3,atol=1e-14,rtol=0),(a,raw)
        u,v=b.weights(list(zip(range(n),x)),list(zip(range(n),y)))
        assert np.array_equal(u,v) and np.all(u.sum(axis=1)==n)
        a=t.weighted_auc(x,y,u,v)
        z=[auc(np.repeat(x,k.astype(int)),np.repeat(y,k.astype(int))) for k in u]
        assert np.allclose(a[1:],np.quantile(z,[.025,.975]),atol=1e-14,rtol=0)
    # Partial topic overlap, different class sizes.
    x,y=r.integers(0,12,45),r.integers(0,10,31)
    u,v=b.weights(list(zip(range(45),x)),list(zip(range(20,51),y)))
    assert np.array_equal(u[:,20:45],v[:,:25])
    z=[auc(np.repeat(x,a.astype(int)),np.repeat(y,c.astype(int))) for a,c in zip(u,v)]
    assert np.allclose(t.weighted_auc(x,y,u,v),[brute(x,y),*np.quantile(z,[.025,.975])],atol=1e-14,rtol=0)
    for n in [100,119,199,200,399]:
        scores=[0]*3+list(range(n-3))
        rows=[dict(label='human',score={k:v for k in [*t.NAMES,*b.METHODS]}) for v in scores]
        for obj in [t.thresholds(rows),b.limits(list(enumerate(rows)))]:
            for name,a in obj.items():
                if name=='n':continue
                for tag,d in t.BUDGETS.items():
                    bound=sorted(scores)[n-((n+1)//d)]
                    assert a[tag]==bound and a[tag+'Alerts']==sum(v>bound for v in scores)
    assert not t.full(dict(n=11,y=5)) and t.full(dict(n=10,y=5))
    print('Counts, ties, thresholds, aligned topics and direct resampling OK.')
if __name__=='__main__':fixture()
