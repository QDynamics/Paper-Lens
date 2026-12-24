"""Independent empirical ROC enumeration and bootstrap regression checks."""
import itertools
import unittest
import numpy as np
from cutoff_inputs import Panel,BUDGETS
from cutoff_audit import Scores,DENOM,counts,generate

def sweep(a,b,n):
    # Move at once over each block of tied original and changed records.
    # Integrate up to the desired original count, interpolating a partial step.
    limit=len(a)/n
    fp=0;tp=0;area=0
    for t in sorted(set(a+b),reverse=True):
        dx=a.count(t);dy=b.count(t)
        if dx==0:
            tp+=dy
            continue
        if fp==limit:break
        step=min(dx,limit-fp)
        right=tp+dy*step/dx
        area+=step*(tp+right)/2
        tp=right
        fp+=step
        if step<dx:break
    return tp/len(b),area/(limit*len(b))

class Math(unittest.TestCase):
    def test_enumeration(self):
        gen=np.random.default_rng(173)
        choices=[(list(a),list(b)) for a in itertools.combinations_with_replacement(range(3),3)
                 for b in itertools.combinations_with_replacement(range(3),3)]
        for n in [20,57,100,243]:
            choices.append((gen.integers(0,8,n).tolist(),gen.integers(0,10,12).tolist()))
        for x,y in choices:
            h=np.array(x);v=np.array(y)
            def samples(size):return np.vstack([np.ones(size,dtype=int),counts(gen,size,3)])
            wh=samples(len(h));wv=samples(len(v))
            cut=gen.integers(-1,10,size=(len(wh),len(DENOM)))
            actual,cal=Scores(h,v).evaluate(cut,wh,wv)
            for i,(a,b) in enumerate(zip(wh,wv)):
                human=np.repeat(h,a).tolist();variant=np.repeat(v,b).tolist()
                for j,den in enumerate(DENOM):
                    t=cut[i,j]
                    rate=lambda z:sum(u>t for u in z)/len(z)
                    expected=[rate(human),rate(variant),*sweep(human,variant,den)]
                    np.testing.assert_allclose(actual[i,j],expected,atol=1e-12)
                    np.testing.assert_allclose(cal[i,j],[rate(x),rate(y)],atol=1e-12)
    def test_extreme_ties(self):
        for first,last in [(0,1),(1,0),(3,3)]:
            h=np.full(200,first);a=np.full(43,last)
            val,_=Scores(h,a).evaluate(np.array([[1,2]]),np.ones((1,200),int),np.ones((1,43),int))
            for j,d in enumerate(DENOM):
                target=[1/d,.5/d] if first==last else [float(first<last)]*2
                np.testing.assert_allclose(val[0,j,2:],target)
    def test_batch_and_pairing(self):
        make=lambda p,n:[(p+str(i),str(i)+p,[i,i]) for i in range(n)]
        m=('first','copy')
        for field in [True,False]:
            cal=[make('ref',160),make('other',100)]
            # Higher cutoffs are always from the larger index range in the first pool.
            targets=[152,159] if field else [151,158]
            exp={(k,b):(t,161-t,161-t) for k in m for b,t in zip(BUDGETS,targets)}
            group=Panel('demo',m,cal,make('test',162),make('test',162),True,exp,{},field)
            a=generate(group,41,batch=11)
            self.assertEqual(a,generate(group,41,batch=7))
            for b in BUDGETS:
                row=a['budgets'][b]['copy']
                self.assertTrue(all(v==[0,0,0] for v in row['delta'].values()))
                self.assertEqual(row['joint']['fpr'],row['joint']['tpr'])
            group.controls[0][0]=group.human[0]
            with self.assertRaises(AssertionError):group.matrices()

if __name__=='__main__':unittest.main(verbosity=2)
