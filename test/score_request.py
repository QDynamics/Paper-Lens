"""Input splitting checks using a deterministic counter, without ML dependencies."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from classify import Session, parse_request, fingerprint

class Counter:
    name='counter'
    revision='test'
    device='cpu'
    precision='fp32'
    def __init__(self):
        self.calls=[]
    def score(self,data):
        self.calls.append(data)
        return [dict(margin=len(t),raw=[len(t)],clipped=False) for t in data]

class RequestTests(unittest.TestCase):
    def setUp(self):
        self.session=Session.__new__(Session)
        self.session.det=Counter()
        self.session.cache={}
        self.session.setup=0
        self.texts=['a','b','a','c','b','d']
        self.request=dict(schema='paper-lens-input/2-omissions',texts=self.texts,primary=3)

    def test_preserve_initial_batch(self):
        result=self.session.check(*parse_request(self.request))
        self.assertEqual(self.session.det.calls,[['a','b'],['c','d']])
        self.assertEqual(result['primary'],3)
        self.assertEqual(result['evaluated'],4)
        self.assertEqual(result['fingerprint'],fingerprint(self.texts))
        self.assertEqual(len(result['rows']),6)
        again=self.session.check(*parse_request(self.request,stream=True))
        self.assertEqual(again['evaluated'],0)
        self.assertEqual(again['rows'],result['rows'])
        self.assertEqual(len(self.session.det.calls),2)

    def test_only_explicit_valid_boundaries(self):
        for n in [None,True,False,0,-1,6,7,1.1,'2']:
            with self.subTest(n=n),self.assertRaises(ValueError):
                parse_request(dict(self.request,primary=n))
        for v in [self.texts,{},dict(self.request,schema='paper-lens-input/2'),
                  dict(self.request,schema='another'),dict(self.request,texts=['a']*1201)]:
            with self.assertRaises(ValueError):parse_request(v)
        self.assertFalse(self.session.det.calls)

    def test_original_file_and_stream_requests(self):
        self.assertEqual(parse_request(self.texts,stream=True),(self.texts,None))
        req=dict(texts=self.texts,schema='paper-lens-input/2')
        result=self.session.check(*parse_request(req))
        self.assertNotIn('primary',result)
        self.assertEqual(result['evaluated'],4)
        self.assertEqual(self.session.det.calls,[['a','b','c','d']])

if __name__=='__main__':unittest.main(verbosity=2)
