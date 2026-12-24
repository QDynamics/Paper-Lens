"""Small unit cases for field assignment, conservative ranks, declared release gates."""
import unittest
from field_eval import decision,thresholds,MAIN,archive
from field_input import month,TASKS

def stub(gains=(.15,.2,.015),later=(.11,.05,.00),base=.05,false=-.01):
    result=dict(n=1000)
    for phase,effects in [('test',gains),('later',later)]:
        def control(x):
            return dict(field=dict(rate=[0,1,x]),change=dict(value=false,ci9833=[false-.01,false+.01]))
        d=result[phase]=dict(original=dict(n=1000,methods={MAIN:dict(p05=control(base),p01=control(.01))}),tasks={})
        for label,v in zip(TASKS,effects):
            d['tasks'][label]=dict(primary=dict(methods={MAIN:dict(p05=dict(change=dict(value=v,ci9833=[v-.01,v+.01])))}))
    return result

class FieldTests(unittest.TestCase):
    def test_legacy_and_modern_arxiv(self):
        self.assertEqual(month('quant-ph/9607001'),199607)
        self.assertEqual(month('0704.0001'),200704)
        self.assertEqual(month('1811.05678'),201811)
        for s in ['12','hep-th/0100001','1413.88888','doi/10.000.000']:
            self.assertEqual(0,month(s))
    def test_nonparametric_rank_and_ties(self):
        self.assertIsNone(thresholds(range(18))['p05'])
        self.assertEqual(thresholds(range(19))['p05'],18)
        self.assertEqual(thresholds(range(99)),dict(p05=94,p01=98))  # fifth largest of 0 through 98
        for n in (19,39,99,100,110,127,450):
            reference=list(range(n))
            for value in (0,n-8,n-4,n-1,n):
                p=(1+sum(v>=value for v in reference))/(n+1)
                self.assertEqual(p<=.05,value>thresholds(reference)['p05'])
        points=[.1]*80+[.2]*20
        self.assertFalse(any(x>thresholds(points)['p05'] for x in points))
    def test_only_prespecified_direction(self):
        self.assertTrue(decision(stub(),MAIN)['enabled'])
        self.assertFalse(decision(stub(base=.071),MAIN)['enabled'])
        self.assertFalse(decision(stub(later=(.13,0,0)),MAIN)['enabled'])
        self.assertFalse(decision(stub(gains=(.18,.2,-.031)),MAIN)['enabled'])
        self.assertTrue(decision(stub(gains=(-.075,0,0),false=-.05),MAIN)['enabled'])
        self.assertFalse(decision(stub(gains=(-.082,0,0),false=-.06),MAIN)['enabled'])
        few=stub()
        few['later']['original']['n']=299
        self.assertFalse(decision(few,MAIN)['enabled'])
    def test_physics_threshold_has_base_floor(self):
        for c in archive().values():
            for k,t in c['physics'].items():self.assertGreaterEqual(t,c['archive'][k])

if __name__=='__main__':unittest.main()
