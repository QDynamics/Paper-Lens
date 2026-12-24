"""Sanity checks on the figures admission procedure with invented small arrays."""
import unittest
import numpy as np
from dual_eval import prepare,sample,precision,summary
from dual_rules import apply,empirical,top_tail,delta,calibrate,PRIMARY,CORE,METHODS

class TestRules(unittest.TestCase):
    def test_tail_counts_ties_conservatively(self):
        self.assertEqual([top_tail([0,1,1,1,2],v) for v in [-1,0,1,2,3]],[6,6,5,2,1])
        data={m:[.1,.2,.3,.4] for m in ('desklib','luca','cross')}
        val=apply(dict(desklib=.5,luca=.2,cross=.1,contrast=99),data)
        self.assertEqual(val['both'],-4);self.assertEqual(val['three'],-20)
        self.assertEqual(val['deskWord'],-5)
        self.assertGreater(val['both'],val['lucaWord'])
    def test_budget_preserves_stricter_cut(self):
        a=[dict.fromkeys(METHODS,i) for i in range(100)]
        b=[dict.fromkeys(METHODS,i+12) for i in range(100)]
        cfg=calibrate(a,b)
        self.assertEqual(cfg['both']['local']['p05'],95)
        self.assertEqual(cfg['both']['guard']['p05'],107)
        self.assertEqual(cfg['both']['guard']['p01'],111)
        self.assertRaises(ValueError,calibrate,a[:92],b)
    def test_one_paper_one_pair(self):
        def add(id,arm,h,cue):return dict(paper=id,origin=arm,order=h,cue=cue)
        rows=[add(1,'original','b',True),add(1,'original','a',False),add(1,'paraphrase','c',True),
              add(2,'mixed','z',False),add(3,'original','a',True)]
        h,g,u,v=sample(rows)
        self.assertEqual([len(h),len(g),len(u),len(v)],[2,1,1,1])
        self.assertEqual(u[0]['order'],'a')
        self.assertEqual(sample(rows,True)[2][0]['order'],'b')
    def test_boundary_spill_is_distinct_from_other_methods(self):
        def item(p,m,s):return dict(paper=p,mix=m,value=dict.fromkeys(METHODS,s))
        a=[item(1,[50,0,70,0],1),item(2,[100,0,20,0],0),item(3,[1,119,0,0],1)]
        limits={m:{'guard':dict(p05=.5,p01=1)} for m in METHODS}
        result=precision(a,limits)
        self.assertEqual(result['other']['windows'],1)
        b=result['boundary']['methods']['both']['p05']
        self.assertAlmostEqual(b['spill'],50/150)
        self.assertAlmostEqual(b['precision'],70/120)
        self.assertAlmostEqual(b['recall'],70/90)
        self.assertAlmostEqual(b['f1'],140/210)
    def test_paired_transition_cost(self):
        r=delta(np.array([1,1,0,1]),np.array([0,0,1,1]))
        self.assertEqual((r['won'],r['lost'],r['value']),(2,1,.25))
        self.assertLessEqual(r['ci975'][0],r['ci'][0])
        self.assertGreaterEqual(r['ci975'][1],r['ci'][1])
if __name__=='__main__':unittest.main()
