"""Evaluate the frozen figure-reading cues, with paper-level uncertainty and source locators."""
from pathlib import Path
from collections import Counter
import argparse
import numpy as np
from reading_sample import labels,output,signature,select,HASH,read,dh,BASE,save,HERE
from paper_intervals import GroupIndex,interval
from measure import rate
TABLE=BASE/'reading-analysis.json'
POLICY=HERE.parent.parent/'lib'/'references'/'figure-reading.json'
OUT=HERE/'FIGURE-READING.md'
ARMS=['mention','same','suggested']
SAMPLES=['dev','test']
NAMES=dict(mention='只看图号',same='同句词表',suggested='跨句线索',dev='开发',test='主测',primary='去掉待定',positive='待定算解读',negative='待定算提图')
def one(part):
    src=read(output(part))
    assert src['series']==HASH[part] and src['labels']==dh(labels(part)) and src['program']==signature()
    verdicts=read(labels(part))
    owners=set()
    lines=[]
    for i,(v,r) in enumerate(zip(verdicts,src['rows'],strict=True),1):
        assert r['id']==v['id'] and r['digest']==v['digest'] and r['mention']
        owners.add(r['paper'])
        record=dict(order=i,key=r['id'],owner=r['paper'],role=v['role'],why=v['why'],scores={})
        for k in ARMS:
            choices=r[k]
            assert len(choices)<=2
            matched=[c for c in choices if c['start']<=v['start'] and c['end']>=v['end']]
            record['scores'][k]=dict(hit=int(bool(choices)),located=int(bool(matched)),n=len(choices))
        lines.append(record)
    assert len(owners)==37
    return dict(papers=len(owners),n=len(lines),counts=dict(Counter(v['role'] for v in lines)),input=dh(output(part)),
                rows=lines,**{key:assess(lines,k) for k,key in [(None,'primary'),(1,'positive'),(0,'negative')]}),owners
def quotient(a,b):
    return np.divide(a,b,out=np.full_like(a,np.nan,dtype=float),where=b>0)
def assess(rows,unknown):
    lines=[r for r in rows if unknown is not None or r['role']!='U']
    a=GroupIndex([r['owner'] for r in lines])
    actual=np.array([unknown if r['role']=='U' else int(r['role']=='R') for r in lines],dtype=int)
    visible=np.array([int(r['role']=='R') for r in lines],dtype=int)
    def total(x):
        t=a.totals(x)
        return np.r_[np.sum(t),a.w@t]
    pos=total(actual)
    known=total(visible)
    c=dict(n=len(lines),papers=a.n,positive=int(pos[0]),negative=len(lines)-int(pos[0]),methods={},diff={})
    arrays={}
    for k in ARMS:
        vote=np.array([r['scores'][k]['hit'] for r in lines])
        located=np.array([r['scores'][k]['located'] for r in lines])
        hit=total(actual*vote)
        pred=total(vote)
        loc=total(visible*located)
        tp,fp,fn=map(int,[hit[0],pred[0]-hit[0],pos[0]-hit[0]])
        assert 0<=loc[0]<=hit[0] and 0<=tp+fp+fn<=len(lines)
        values=arrays[k]=dict(precision=quotient(hit,pred),recall=quotient(hit,pos),
              f1=quotient(2*hit,pred+pos),anchor=quotient(loc,known))
        c['methods'][k]=dict(tp=tp,fp=fp,fn=fn,tn=len(lines)-tp-fp-fn,
                            anchored=int(loc[0]),known=int(known[0]),positions=sum(r['scores'][k]['n'] for r in lines),
                            **{m:report(value) for m,value in values.items()})
    for k in ARMS[:2]:
        c['diff'][k]={m:report(v-arrays[k][m]) for m,v in arrays['suggested'].items()}
    return c
def report(v):
    z=v[1:]
    return dict(value=float(v[0]) if np.isfinite(v[0]) else None,ci=interval(z),valid=int(np.sum(np.isfinite(z))))
def gate(c):
    x=c['methods']['suggested']
    requirements=dict(positive=c['positive']>=20,negative=c['negative']>=10,accuracy=x['precision']['value']>=.8,
                      improvement=c['diff']['same']['f1']['value']>=.10,anchors=x['anchor']['value']>=.50)
    return dict(enabled=all(requirements.values()),requirements=requirements)
def research(checking):
    result={};papers=set()
    for part in SAMPLES:
        out,owners=one(part)
        assert not owners&papers
        papers.update(owners)
        result[part]=out
        print(part,[(k,x['tp'],x['fp'],x['anchored']) for k,x in out['primary']['methods'].items()])
    z=result['test']['primary']
    decision=gate(z)
    print(decision,z['diff']['same']['f1'])
    result['decision']=decision
    save(TABLE,result,checking)
    x=z['methods']['suggested']
    policy=dict(enabled=decision['enabled'],study='SciDet-Bench · figure reading',papers=z['papers'],
                positives=z['positive'],negatives=z['negative'],hits=x['tp'],false=x['fp'],located=x['anchored'],
                omitted=result['test']['counts'].get('U',0),reference=dh(TABLE))
    save(POLICY,policy,checking)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    research(p.parse_args().check)
