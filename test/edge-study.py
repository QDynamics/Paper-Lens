"""Constructed checks for the one-word selection study. No classifiers are needed."""
import itertools
from pathlib import Path
import json
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'research/v2'))
from edge_metrics import mask, change, classify, paired, pair_state, summarize
from edge_replay import evaluate, flag
from edge_inputs import sha, SOURCE, enc, LOCAL, walk, sizes
from whole_replay import bounds
from whole_scores import environment, OFFSETS
import numpy as np

def span(n,mark):
    return dict(n=n,spans=[dict(n=k) for k in sizes(n)],decision={'quick':[dict(codes=mark)]})

def panel(center,keys):
    return [span(n,b) for n,b in zip(range(center-2,center+2),keys,strict=True)]

class Edge(unittest.TestCase):
    def test_nested_mask(self):
        for n in range(148,182):
            a,b=sizes(n),sizes(n+1)
            for x,y in itertools.product(itertools.product([0,1],repeat=len(a)),
                                         itertools.product([0,1],repeat=len(b))):
                r,s=mask(span(n,x),'quick',0),mask(span(n+1,y),'quick',0)
                before=[v for v,t in zip(x,a) for _ in range(t)]
                after=[v for v,t in zip(y,b) for _ in range(t)]
                gain=sum(i<j for i,j in zip(before,after[:-1],strict=True))
                loss=sum(i>j for i,j in zip(before,after[:-1],strict=True))
                self.assertEqual(change(r,s,n),[int(any(before)),int(any(after)),gain,loss])

    def test_moved_while_alerted(self):
        p=panel(180,[[1,0],[1,0],[1,0],[1,0]])
        row=summarize([p],180,'quick',0)
        z=row['steps'][1]
        self.assertEqual(z['change'][:2],[0,1])
        self.assertEqual((z['add'],z['remove'],z['bothAlertedButRelocated']),(30,0,1))
        self.assertEqual(row['delta'],[0.,0.,0.])

    def test_withhold(self):
        self.assertIsNone(mask(span(150,[1,None]),'quick',0))
        self.assertIsNone(flag('abstract',79,'luca','p05',1e6))
        self.assertIsNone(summarize([],90,'quick',0))
        p=panel(80,[[None],[None],[1],[0]])
        r=summarize([p],80,'quick',0)
        self.assertEqual(r['alerts'],[None,None,1,0])
        self.assertEqual(r['steps'][:2],[None,None])
        self.assertEqual(r['steps'][2]['vanish'],1)
        self.assertIsNone(r['delta'])

    def test_equal_to_cutoff(self):
        for m in ('quick',*LOCAL):
            name='contrast' if m=='quick' else m
            for p in ('p05','p01'):
                val=bounds('body','figure120',name,p)
                self.assertEqual(flag('figure',90,m,p,val),0)
                self.assertEqual(flag('figure',90,m,p,np.nextafter(val,np.inf)),1)

    def test_mechanism_grid(self):
        truth=['constant','joint','silent','text','silent','rule','cancel','either',
               'either','cancel','rule','silent','text','silent','joint','constant']
        self.assertEqual([classify(*t) for t in itertools.product([0,1],repeat=4)],truth)

    def test_repeatable_contrast(self):
        for t in itertools.product([0,1],repeat=3):
            expected=t[1]-(t[0]+t[2])*.5
            self.assertEqual(paired([t]*10),[expected]*3)
        data=[[1,0,1],[1,1,1],[0,1,1],[0,1,0]]
        x=paired(data)
        self.assertEqual(x,paired(data))
        self.assertAlmostEqual(x[0],.125)
        self.assertLess(x[1],x[0]);self.assertLess(x[0],x[2])

    def test_exit_on_clipping(self):
        def item(clipped):
            return dict(panels={'90':[dict(scores={m:dict(rows=[dict(clipped=clipped and m=='luca')])
                                                     for m in LOCAL})]})
        self.assertEqual(pair_state(item(False),item(False),90),'yes')
        self.assertEqual(pair_state(item(True),item(False),90),'clipped/partner')
        self.assertEqual(pair_state(item(False),item(True),90),'partner/clipped')
        self.assertEqual(pair_state(item(True),item(True),90),'clipped/clipped')
        self.assertEqual(pair_state(dict(panels={'90':'short'}),dict(panels={'90':'partner'}),90),'short/partner')

    def test_relocation_and_alert(self):
        p=panel(150,[[0],[0],[1,0],[0,0]])
        q=panel(150,[[1],[1],[0,0],[1,1]])
        r=summarize([p,q],150,'quick',0)
        self.assertEqual(r['alerts'],[1,1,1,1])
        step=r['steps'][1]
        self.assertEqual(step['change'][:2],[2,2])
        self.assertEqual((step['add'],step['remove'],step['appear'],step['vanish']),(75,149,1,1))
        self.assertEqual(r['delta'],[.5,.5,.5])

    def test_real_selector_and_replay_with_artificial_values(self):
        text='The two fields cross the reference line at different times. '*22
        rows=[]
        for s in ['abstract','introduction','figure']:
            q=dict(meta=dict(section=s,originalDigest=sha(text.encode())),text=text)
            rows.append(enc([q,q]))
        proc=subprocess.run(['node',str(SOURCE)],input=b''.join(rows),stdout=subprocess.PIPE,check=True)
        records=[json.loads(line)['entry'] for line in proc.stdout.splitlines()]
        self.assertEqual(len(records),6)
        for r in records:
            for v in walk(r):
                scores={}
                for m in LOCAL:
                    a={k:v for k,v in environment(m).items() if k in ('device','precision','revision')}
                    scores[m]=dict(schema='paper-lens-scores/2',engine=m,**a,
                                   rows=[dict(raw=OFFSETS[m],margin=0,clipped=j==1) for j in range(len(v['spans']))])
                v['scores']=scores
        result=evaluate(records,True)['counts']
        self.assertEqual((result['selections'],result['windows']),(40,52))
        self.assertEqual(result['compared.quick.p05'],48)
        self.assertEqual(result['compared.luca.p05'],36)
        self.assertEqual(result['grid.desklib.p01'],8)

if __name__=='__main__':
    unittest.main()
