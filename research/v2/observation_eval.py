"""Evaluate unchanged observations, modified readings and the always-abstain comparison."""
from collections import Counter
import argparse
import numpy as np
from observation_input import (DIR,METHODS,SAMPLE,SCORES,SEALED,LIST,KEYS,read,sha,table,sealed,controls,freeze)
from measure import rate
RESULT=DIR/'analysis.json'
def delta(xs):
    # Exactly one article per row. Preserve the size of each design stratum.
    rng=np.random.default_rng(20261223)
    total=np.zeros(10000,dtype=int)
    changes=Counter()
    for k in KEYS:
        block=[r for r in xs if r['before']==k]
        if not block:continue
        v=np.array([int(r['after']==r['label'])-int(r['before']==r['label']) for r in block])
        changes.update(map(int,v))
        total+=v[rng.integers(0,len(v),(10000,len(v)))].sum(axis=1)
    return dict(better=changes[1],worse=changes[-1],same=changes[0],
        delta=(changes[1]-changes[-1])/len(xs),ci=np.quantile(total/len(xs),[.025,.975]).tolist())
def original(rows,m):
    correct=false=pred=realpositive=0
    matrix={x:{v:0 for v in KEYS} for x in KEYS}
    for r in rows:
        y=r['label']
        p=r[m] if m!='drop' else ('insufficient' if r['before']=='conflict' else r['before'])
        matrix[y][p]+=1
        correct+=int(y==p)
        false+=int(p=='conflict' and y!='conflict')
        pred+=int(p=='conflict')
        realpositive+=int(y=='conflict')
    return dict(n=len(rows),correct=rate(correct,len(rows)),false=false,predicted=pred,
             precision=rate(pred-false,pred),recall=rate(pred-false,realpositive),matrix=matrix)
def experiment(xs):
    skipped=Counter(r['trial']['skip'] for r in xs if 'skip' in r['trial'])
    rows=[r['trial'] for r in xs if 'skip' not in r['trial']]
    def caught(r,m):
        return r['same'] and m!='drop' and r[m]=='conflict'
    def item(m):
        same=[r for r in rows if r['same']]
        return dict(all=rate(sum(caught(r,m) for r in rows),len(rows)),
          matched=rate(sum(caught(r,m) for r in same),len(same)))
    old=[r for r in rows if caught(r,'before')]
    lost=[r for r in old if not caught(r,'after')]
    return dict(skipped=skipped,n=len(rows),keptLink=sum(r['same'] for r in rows),old=len(old),lost=len(lost),
          retained=rate(len(old)-len(lost),len(old)),why=Counter(r['reason'] for r in lost),
          results={m:item(m) for m in ('before','after','drop')})
def describe(rows):
    for r in rows:
        assert r['same'] and r['label'] in KEYS and r['before'] in KEYS
        assert r['after']==r['before'] or (r['before']=='conflict' and r['after']=='insufficient' and r['reason'])
        if 'skip' not in r['trial']:
            assert r['label']==r['before']=='supported' and len(r['trial']['hash'])==64
    summary={m:original(rows,m) for m in ['before','after','drop']}
    a,b=summary['before'],summary['after']
    return dict(n=len(rows),full=summary,difference=delta(rows),trial=experiment(rows),
          bad=sum(r['bad']+r['trial'].get('bad',0) for r in rows),
          triggers=Counter(r['reason'] for r in rows if r.get('reason')),
          withdrawn=rate(a['false']-b['false'],a['false']),
          sacrificed=a['predicted']-a['false']-b['predicted']+b['false'])
def gate(d,examples):
    plan=read(METHODS)['gate']
    result=d['full']['before']
    diff=d['difference'];trial=d['trial']
    removed=(d['withdrawn'] or [0,0,0])[2]
    keep=(trial['retained'] or [0,0,0])[2]
    items=dict(size=result['predicted']>=plan['minOriginal'] and
                      result['matrix']['insufficient']['conflict']>=plan['minFalse'],
               benefit=diff['delta']>=plan['minBenefit'],uncertainty=diff['ci'][0]>0,
               errors=removed>=plan['minRelativeRemoval'],misses=d['sacrificed']<=1,
               examples=len(examples)>=13 and all(r['before']==r['after']=='conflict' for r in examples),
               positives=trial['old']>=plan['minBaseline'],retained=keep>=plan['minRetained'],
               tradeoff=removed>1-keep,offsets=d['bad']==0)
    return dict(items=items,enabled=all(items.values()))
def main(verify):
    labels=sealed(True)
    cases=read(SCORES)
    assert cases['controls']==controls() and cases['seal']==sha(SEALED)
    index={r['paper']:r for r in table(LIST)}
    for x,r in zip(labels,cases['new'],strict=True):
        assert x['key']==r['key'] and x['i']==r['i'] and x['label']==r['label']
        assert index[x['paper']]['status']=='ok'
    assert len({x['paper'] for x in labels})==len(labels)
    data=describe(cases['new'])
    result=dict(scores=sha(SCORES),sample=sha(SAMPLE),check=sha(SEALED),
        development={k:describe(v) for k,v in cases['development'].items()},new=data,
        controls=len(cases['controls']),decision=gate(data,cases['controls']))
    freeze(RESULT,result,verify)
    print(result['decision'],sha(RESULT))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    main(p.parse_args().check)
