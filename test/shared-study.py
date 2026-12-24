"""Numerical checks of the paired budget experiment, without source texts."""
from fractions import Fraction
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"research/v2"))
from shared_math import rank_index, tails, classify, Order, analyze, seed
from shared_inputs import paired_codes
from shared_eval import gate


def direct(x,y,den):
    wins = sum((1 if b>a else .5 if b==a else 0) for a in x for b in y)/(len(x)*len(y))
    limit = Fraction(len(x),den)
    fp=tp=0
    for value in sorted(set(x+y), reverse=True):
        a,b = x.count(value),y.count(value)
        if fp+a > limit:
            tp += b*(limit-fp)/a
            break
        fp+=a
        tp+=b
    return wins,float(tp/len(y))


class SharedTests(unittest.TestCase):
    def test_integer_resolution(self):
        for k in (20,40,100,200):
            self.assertIsNone(rank_index(k-2,k))
            self.assertEqual(rank_index(k-1,k),k-2)
            self.assertEqual(rank_index(2*k-1,k),2*k-3)
        self.assertIsNone(rank_index(198,200))
        self.assertIsNone(rank_index(160,200))
        self.assertEqual(rank_index(199,200),198)
        with self.assertRaises(ValueError):
            rank_index(0,20)

    def test_ranks_against_exact_fractions(self):
        rng=np.random.default_rng(431)
        for n in (39,40,79,99,159,198,199,200,500,1000):
            for high in (4,2100):
                cs=[rng.integers(0,high,(n,2)),rng.integers(0,high,(n+9,2))]
                x=rng.integers(-1,high+2,(21,2))
                y=tails(cs,x)
                for i in range(len(x)):
                    for j in range(2):
                        p=max(Fraction(1+int(np.sum(c[:,j]>=x[i,j])),1+len(c)) for c in cs)
                        self.assertEqual(y[i,j],float(p))
                        for k in (20,40,100,200):
                            self.assertEqual(bool(y[i,j]<=1/k),p<=Fraction(1,k))
                            if n+1>=k:
                                z=max(sorted(c[:,j],reverse=True)[(len(c)+1)//k-1] for c in cs)
                                self.assertEqual(bool(x[i,j]>z),p<=Fraction(1,k))
                self.assertTrue(np.all(y<=1))
        with self.assertRaises(ValueError):
            tails([np.zeros((2,2))],np.array([[np.nan,1]]))

    def test_disjoint_and_identical_tails(self):
        n=199
        a=np.arange(n)
        j=rank_index(n,40)
        for b,count in ((a,4),(a[::-1],8)):
            x=np.column_stack((a,b))
            z=classify(x,{0:[180,180],2:[189,189],4:[j,j]},0)
            self.assertEqual(z[:,-1].sum(),count)
            self.assertLessEqual(z[:,-1].mean(),.05)
            np.testing.assert_array_equal(z[:,-1],(tails([x],x)<=.025).any(axis=1))
        self.assertTrue(np.all(tails([np.ones((199,2))],np.ones((2,2)))==1))

    def test_ordinal_grids(self):
        x=np.array([[0,0],[0,1],[1,0],[1,1]])
        np.testing.assert_array_equal(paired_codes(x,x[::-1],[0,0]),np.fliplr(np.identity(4,dtype=int)))
        np.testing.assert_array_equal(paired_codes(x,x,[1,1]),np.diag([4,0,0,0]))

    def test_rank_curves(self):
        rng=np.random.default_rng(14)
        for n in (5,20,59,100,201):
            for k in (1,3,90):
                x,y=rng.integers(0,k,(2,n))
                w=rng.multinomial(n,np.full(n,1/n),6)
                out=Order(x,y).run(w)
                check=[]
                for m in w:
                    a,b=np.repeat(x,m).tolist(),np.repeat(y,m).tolist()
                    auc,five=direct(a,b,20)
                    check.append([auc,five,direct(a,b,100)[1]])
                np.testing.assert_allclose(out,check,rtol=0,atol=1e-12)

    def test_bootstrap_and_batch(self):
        rng = np.random.default_rng(86)
        cal = [rng.integers(0,1000,(n,2)) for n in [199,269]]
        h,v = rng.integers(0,1280,(2,37,2))
        old = np.maximum.reduce([np.sort(x,axis=0)[[len(x)-1-len(x)//d for d in (20,100)]] for x in cal])
        meta = {"name":"simulation","paired":True}
        out = analyze(meta,cal,h,v,old,61,7)
        self.assertEqual(out, analyze(meta,cal,h,v,old,61,19))
        streams = [np.random.default_rng(s) for s in np.random.SeedSequence(seed(meta["name"])).spawn(3)]
        data = []
        for j in range(61):
            samples=[c[z.integers(0,len(c),len(c),dtype=np.int64)] for c,z in zip(cal,streams)]
            pair = streams[-1].integers(0,len(h),len(h),dtype=np.int64)
            changes = []
            for d in (20,100):
                def order(k):
                    return np.array([max(sorted(g[:,i],reverse=True)[(len(g)+1)//k-1] for g in samples)
                                     for i in (0,1)])
                first, combined = order(d),order(2*d)
                def delta(x):
                    at = x[pair]
                    return np.mean((at>combined).any(axis=1))-np.mean(at[:,0]>first[0])
                changes.append([delta(h),delta(v)])
            data.append(changes)
        bands=np.quantile(data,[.025,.975],axis=0)
        for j,b in enumerate(["p05","p01"]):
            for k,arm in enumerate(["reference","variant"]):
                z=out["results"][b]["counts"]["shared"]["delta"]["finiteD"][arm]
                np.testing.assert_allclose(bands[:,j,k],z["recalibrated"],rtol=0,atol=1e-9)

    def test_no_replacement_for_missing(self):
        x = np.arange(160).reshape(-1,1)*np.array([[1,1]])
        h = x[::7]
        v = h[::-1]
        bounds = x[[151,158]]
        a = analyze({"name":"sim","paired":True},[x],h,v,bounds,17,8)
        p = a["results"]["p01"]
        self.assertEqual(p["resolution"],"insufficient")
        self.assertIsNone(p["thresholds"]["shared"])
        self.assertNotIn("shared",p["counts"])
        self.assertIn("finiteL",p["counts"])
        self.assertIn("shared",a["results"]["p05"]["counts"])
        with self.assertRaises(AssertionError):
            analyze({"name":"sim","paired":True},[x],h,v,bounds+1,17,8)

    def test_conditions(self):
        d={"reference":{"count":5},"delta":{}}
        r={"originals":100,"variants":100,"results":{"p05":{"counts":{"shared":d}}},"ranking":{"delta":{}}}
        for suffix in ("D","L"):
            d["delta"]["finite"+suffix]={"variant":{"gain":8,"loss":5,"recalibrated":[.0005,.09]}}
            r["ranking"]["delta"]["raw"+suffix]={"at05":[.001,-.01,.04]}
        self.assertTrue(all(gate(r).values()))
        d["delta"]["finiteL"]["variant"]["loss"]=6
        self.assertFalse(all(gate(r).values()))
        self.assertTrue(all(gate(r,True).values()))
        d["reference"]["count"]=6
        self.assertFalse(all(gate(r,True).values()))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Use assertions.")
    unittest.main(verbosity=2)
