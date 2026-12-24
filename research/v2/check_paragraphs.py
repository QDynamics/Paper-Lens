"""Independently enumerate bootstrap rows, nested comparisons, cutoffs and admission costs."""
import unittest
import numpy as np
from paper_intervals import GroupIndex
from measure import auc
from field_eval import thresholds
from paragraph_eval import selection,gate,existing_raw,expand,PRIMARY,TASKS

class ResamplingTests(unittest.TestCase):
    def test_paired_repeated_sources_and_ties(self):
        rows=np.array(['p2','p3','p1','p2','p1','p1','p2','p2','p1','p1'])
        x=np.array([0.,0.,1.,1.,1.,1.,1.,2.,3.,4.])
        controls=np.array(['p1','p1','p3','p2','p3'])
        h=np.array([1.,3.,5.,0.,1.])
        g=GroupIndex(rows,102)
        a=g.compare(controls,h,x)
        def duplicate(y,p,w):return np.repeat(y,w[np.searchsorted(g.papers,p)].astype(int))
        slow=[auc(duplicate(h,controls,w),duplicate(x,rows,w)) for w in g.w]
        self.assertAlmostEqual(a['value'],auc(h,x))
        np.testing.assert_allclose(a['ci'],np.quantile(slow,[.025,.975]))
        pairs=[auc(h[controls==u],x[rows==v]) for u in g.papers for v in g.papers]
        self.assertAlmostEqual(np.mean(pairs),a['equalPaper'])
        dif=g.paired(controls,{'a':h,'b':-h},{'a':x,'b':-x},['a','b'])
        np.testing.assert_allclose(dif['change']['ci'],np.quantile(np.array(slow)*2-1,[.025,.975]))
    def test_rate_difference_balances_articles(self):
        g=GroupIndex(['p','q','q','q'],64)
        x=g.change([0,1,1,1],[1,0,0,0])
        self.assertAlmostEqual(x['value'],.5)
        self.assertAlmostEqual(x['equalPaper'],0)
        self.assertEqual((x['gained'],x['lost']),(3,1))
        h=g.hits([False,True,True,False],[200,100,100,200])
        self.assertEqual(h['anyPaper'],1)
        self.assertAlmostEqual(h['perK'],1000/300)
        self.assertAlmostEqual(h['coverage'],1/3)
        self.assertEqual(h['rate'][:2],[2,4])
    def test_single_paper_and_control_mismatch(self):
        g=GroupIndex([1,1,1],8)
        self.assertIsNone(g.describe(np.array([1,1,0]))['ci'])
        self.assertRaises(AssertionError,g.compare,[3],[1],[3,2,1])
        self.assertRaises(ValueError,GroupIndex,[])

class DecisionTests(unittest.TestCase):
    def test_budget_floor_strict_and_tied(self):
        self.assertEqual(thresholds(range(18)),dict(p05=None,p01=None))
        self.assertEqual(thresholds(range(99)),dict(p05=94,p01=98))
        self.assertEqual(thresholds([0]*100+[1]*12)['p05'],1)
    def test_any_component_truncation_removes_pair(self):
        p={'id':'hg','human':'hg','paper':'pp','arm':'h','part':'test','slots':[{'index':0},{'index':1}]}
        q={'id':'aa','human':'hg','paper':'pp','arm':'a','part':'test','skip':'length'}
        by,f=expand([p,q],[dict(luca=dict(clipped=False),desklib=dict(clipped=value)) for value in [False,True]])
        self.assertEqual(p['skip'],'clipped')
        self.assertEqual(f['test/h']['clipped'],1)
        self.assertEqual(selection([q],by),([],{'source/clipped + variant/length':1}))
        b={'id':'bb','human':'hg','original':'aa'}
        self.assertEqual(selection([b],by,True),([],{'source/clipped + initial/length':1}))
    def test_revision_wording_uses_only_exact_blocks_in_application(self):
        self.assertEqual(existing_raw('cross',dict(n=119,contrast=3,cross=2)),3)
        self.assertEqual(existing_raw('cross',dict(n=120,contrast=3,cross=2)),2)
    def test_decision_boundaries_are_conjunctive(self):
        def mock(effect):
            return dict(n=250,papers=70,methods={PRIMARY:dict(
                p05=dict(change=dict(value=effect,ci=[.001,.092],equalPaper=.1),full=dict(value=.07)),
                p01=dict(full=dict(value=.03)))})
        cal=mock(0)
        v=dict(original=mock(.02),tests={t:mock(.05) for t in TASKS+['source']},
               byOriginal={'section/introduction':mock(.01),'figure':mock(0)},
               bySourceTask={'section/introduction':mock(0),'figure':mock(0)})
        self.assertTrue(gate(v,cal)['enabled'])
        v['byOriginal']['figure']['papers']=19
        v['tests']['notes']=mock(0)
        v['tests']['topic']=mock(-.03)
        v['tests']['continuation']=mock(-.031)
        v['tests']['source']['methods'][PRIMARY]['p05']['change']['ci'][0]=0
        v['original']['methods'][PRIMARY]['p01']['full']['value']=.03001
        self.assertEqual({k for k,x in gate(v,cal)['requirements'].items() if not x},
                         {'figureEnough','notes','continuation','uncertainty','budget1'})
        self.assertFalse(gate(v,cal)['enabled'])
if __name__=='__main__':unittest.main()
