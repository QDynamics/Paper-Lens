"""Frozen comparison of sentence retrieval policies. Same-session labels, never a user study."""
import argparse, json, hashlib
from collections import Counter
from pathlib import Path
import numpy as np
from measure import HERE,ROOT
from matched import save

BASE=HERE/'measurement'
METHODS=BASE/'reading-methods.json'
LOCK=BASE/'reading-lock.json'
RANGES=BASE/'reading-instrument-ranges.json'
LABELS=BASE/'reading-instrument-labels.json'
REPORT=BASE/'reading-comparison.json'
ROLES={'abstract':['Question','Method','Mechanism','Baseline','Quantitative result','Scope','Result'],
       'introduction':['Prior work','Gap','Limitation','Mechanism','Contribution'],
       'figure':['Observation','Comparison','Interpretation','Causal claim']}
TAGS=['broad','strict','fresh','instrument']
def read(path):return json.loads(path.read_bytes())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def methods(check):
    names=['lib/reading.js','lib/reading-links.js','lib/structure.js','lib/science.js',
           'research/v2/reading-history.cjs','research/v2/reader-eval.cjs','research/v2/reader.cjs',
           'research/v2/measurement/reading-instrument-ranges.json','research/v2/measurement/reading-set.json']
    out=dict(roles=ROLES,sha256={n:digest(ROOT/n) for n in names},
             config='20 papers · 16 prompts · one coding session · document-paired differences · 10000 resamples · seed 20261223')
    save(METHODS,out,check)
    print('Methods',digest(METHODS))

def labels(check):
    methods(True)
    labels=read(LABELS)
    ranges=read(RANGES)
    assert len(ranges)==len(labels)==60
    papers=set()
    samples=read(BASE/'reading-set.json')
    answers=Counter()
    for i,(r,g,s) in enumerate(zip(ranges,labels,samples,strict=True)):
        assert (r['paper'],r['role'])==(g['paper'],g['role'])
        assert s=={k:r[k] for k in ('paper','role','digest')}
        role=list(ROLES)[i%3]
        assert role==r['role'] and list(g['answers'])==ROLES[role]
        if i%3==0:
            assert r['paper'] not in papers
            papers.add(r['paper'])
        else:assert r['paper']==ranges[i-i%3]['paper']
        for ids in g['answers'].values():
            assert sorted(set(ids))==ids
            assert all(type(x) is int and 1<=x<=len(r['spans']) for x in ids)
            answers['present' if ids else 'absent']+=1
    assert sum(answers.values())==320
    save(LOCK,dict(labels=digest(LABELS),candidate=digest(METHODS),n=len(papers),counts=dict(answers),
            model='gpt-6.3-astra',scope='One developer annotated displayed sentences before seeing either output on these excerpts.'),check)
    print('Labels',digest(LABELS),dict(answers))

def result(tag,which):
    folder=BASE if tag=='instrument' else HERE/'results'
    return read(folder/('reading-'+tag+'-'+which+'.json'))
def comparison(tags):
    a=[];b=[];pointers=Counter()
    for tag in tags:
        first=result(tag,'release')
        second=result(tag,'candidate')
        assert not second['pointers']['wrong']
        pointers.update(second['pointers'])
        a.extend(first['rows']);b.extend(second['rows'])
    ids=sorted(set(x['paper'] for x in a))
    assert len(ids)*16==len(a)==len(b)
    for x,y in zip(a,b,strict=True):
        for key in ('paper','role','question','gold','digest'):assert x[key]==y[key]
    sample=np.random.default_rng(20261223).integers(0,len(ids),size=(10000,len(ids)))
    byid={k:i for i,k in enumerate(ids)}
    def test(subset,outcome):
        mat=np.zeros((len(ids),3),dtype=np.int32)
        gains=losses=0
        for x,y in zip(a,b,strict=True):
            if not subset(x):continue
            i=byid[x['paper']]
            u,v=int(outcome(x)),int(outcome(y))
            gains+=int(u<v);losses+=int(u>v)
            mat[i]+=(1,u,v)
        n,base,new=map(int,mat.sum(axis=0))
        assert gains-losses==new-base
        if not n:return dict(n=0)
        draws=mat[sample].sum(axis=1)
        valid=draws[draws[:,0]>0]
        delta=(valid[:,2]-valid[:,1])/valid[:,0]
        return dict(n=n,before=base,after=new,gained=gains,lost=losses,delta=(new-base)/n,
             draws=int(len(valid)),interval=np.quantile(delta,[.025,.975]).tolist())
    def group(take):
        return {'first':test(lambda r:take(r) and r['gold'],lambda r:r['hit']),
                'top3':test(lambda r:take(r) and r['gold'],lambda r:r['top3']),
                'abstain':test(lambda r:take(r) and not r['gold'],lambda r:r['empty']),
                'any':test(take,lambda r:r['hit'] if r['gold'] else r['empty']),
                'review':test(take,lambda r:r['top3'] if r['gold'] else r['empty'])}
    overall=group(lambda r:True)
    byrole={role:group(lambda r:r['role']==role) for role in ROLES}
    byquestion={q:group(lambda r:r['question']==q) for q in sorted({r['question'] for r in a})}
    return dict(papers=len(ids),overall=overall,roles=byrole,questions=byquestion,pointers=dict(pointers))

def summary(check):
    labels(True)
    old=comparison(TAGS[:3]);held=comparison(TAGS[-1:])
    def change(row):return row['after']-row['before']
    test=held['overall']
    criteria=dict(first=change(test['first'])>0,
                  review=change(test['review'])>=0,
                  mechanism=change(held['questions']['Mechanism']['first'])>=2,
                  eachRole=all(change(row['first'])>=-2 for row in held['roles'].values()),
                  falseLinks=change(test['abstain'])>=-2)
    outcome=dict(lock=digest(LOCK),development=old,held=held,criteria=criteria,admitted=all(criteria.values()))
    save(REPORT,outcome,check)
    for name,data in [('development',old),('held',held)]:
        print(name,data['overall'],data['pointers'])
    print('Mechanisms',held['questions']['Mechanism']['first'],'criteria',criteria)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    p.add_argument('--methods',action='store_true')
    p.add_argument('--labels',action='store_true')
    a=p.parse_args()
    (methods if a.methods else labels if a.labels else summary)(a.check)
