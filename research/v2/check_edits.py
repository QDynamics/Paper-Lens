"""Small independent checks for the revision-study estimators. No source corpus needed."""
import unittest
import numpy as np

from postedit_eval import match, batch_auc, summarize
from edit_results import compare_regions, metric
from measure import auc

class StudyTests(unittest.TestCase):
    def test_reassign_editor(self):
        items=[dict(article=p,person=u,order=o) for o,(p,u) in enumerate(
            [('a','x'),('a','y'),('b','x'),('c','z')])]
        for seq in (items,list(reversed(items))):
            found={k:v['person'] for k,v in match(seq).items()}
            self.assertEqual(found,{'b':'x','a':'y','c':'z'})
        self.assertEqual(len(match([*items,dict(article='d',person='z',order=4)])),3)
    def test_repeated_draws_and_ties(self):
        x=np.array([1,2,7]);y=np.array([2,7,4])
        draws=np.array([[1,1,1],[3,0,0],[1,2,0],[0,1,2]])
        actual=batch_auc(x,y,draws)
        expected=[auc(np.repeat(x,d),np.repeat(y,d)) for d in draws]
        self.assertTrue(np.allclose(actual,expected,rtol=0,atol=1e-12))
    def test_transfer_accounting(self):
        def sample(v,n):
            return {s:{'n':n,'r':v+i} for i,s in enumerate(('start','end'))}
        pairs=[dict(Human=sample(1,90),AI=sample(2,100)),
               dict(Human=sample(-.4,180),AI=sample(-.4,100))]
        p=summarize(pairs,'r',{'test':{'p05':1.5}})
        self.assertEqual(p['initial'][0],.625)
        self.assertEqual(p['delta'][0],0)
        u=p['tests']['test-p05']['Human']
        self.assertEqual(u['difference']['gained'],1)
        self.assertAlmostEqual(u['perK'][1],1000/270)
        self.assertAlmostEqual(u['coverage'][1],1/3)
        self.assertEqual(u['both']+u['neither'],1)
    def test_extents(self):
        self.assertIsNone(metric([4,0,0,9])['precision'])
        self.assertEqual(metric([4,2,2,9])['spill'],0)
        counts=np.array([[[4,1,1,10],[4,4,4,10]],[[4,3,3,10],[4,6,4,10]]])
        v=compare_regions(counts)
        self.assertAlmostEqual(v['sentence']['f1'],16/18)
        self.assertAlmostEqual(v['word']['f1'],8/12)
        self.assertAlmostEqual(v['sentence']['spill'],2/12)
        self.assertLess(v['ci'][0],v['delta'])
        self.assertGreater(v['ci'][1],v['delta'])
    def test_non_identifiable(self):
        empty=np.array([[[0,1,0,20],[0,0,0,20]]])
        m=compare_regions(empty)
        self.assertIsNone(m['delta'])
        self.assertIsNone(m['ci'])

if __name__=='__main__':
    unittest.main()
