"""§55. Paired boundary sensitivity. Never assign an unavailable reading a zero."""
from collections import Counter
import argparse
import json
import numpy as np

from edge_inputs import HERE, LOCAL, BUDGETS, LIMITS, pairs, sha, load
from edge_replay import SUMMARY, validated, METHODS
from second_read import wilson, ident

SEED=202612240738
DRAWS=5000
OUT=HERE/'edge-results.json'
PANEL=('introduction','quant-introduction','all','cue','abstract','quant-abstract')
GRID=('constant','silent','cancel','rule','text','joint','either')

def mask(v,m,p):
    d=v['decision'][m][p]
    states=d['codes']
    assert len(states)==len(v['spans']) and len(states)>0
    if any(x is None for x in states):return None
    at=code=0
    for b,x in zip(v['spans'],states,strict=True):
        assert x in (0,1) and b['n']>0
        if x:code|=((1<<b['n'])-1)<<at
        at+=b['n']
    assert at==v['n']
    return code

def change(a,b,n):
    assert a is not None and b is not None and 0<=a<1<<n and 0<=b<1<<(n+1)
    before=(1<<n)-1
    return [int(bool(a)),int(bool(b)),(b&~a&before).bit_count(),(a&~b&before).bit_count()]

def classify(a,b,c,d):
    # (earlier input at 60, at 120; later input at 60, at 120).
    assert {a,b,c,d}<={0,1}
    if a==d:
        if a==b==c:return 'constant'
        return 'cancel' if b==c else 'silent'
    if a==c and b==d:return 'rule'
    if a==b and c==d:return 'text'
    assert b==c
    return 'joint' if b==a else 'either'

def inspect_grid(rows,m,p):
    grid=Counter()
    reasons=Counter()
    for panel in rows:
        a,b=[v['decision'][m][p] for v in panel[1:3]]
        bits=a['grid']+b['grid']
        assert [bits[0],bits[3]]==a['codes']+b['codes']
        grid[''.join(map(str,bits))]+=1
        reasons[classify(*bits)]+=1
    return dict(grid={f'{i:04b}':grid[f'{i:04b}'] for i in range(16)},
                reasons={k:reasons[k] for k in GRID})

def paired(steps):
    # Each row is a paper. Use an identical sequence of draws for the same
    # denominator across methods, budgets and arms. Round only for display.
    arr=np.array(steps,dtype=np.int8)
    assert len(arr)>0 and arr.shape==(len(arr),3) and np.all((arr==0)|(arr==1))
    twice=2*arr[:,1]-arr[:,0]-arr[:,2]
    rng=np.random.default_rng(SEED)
    boost=[]
    for i in range(0,DRAWS,200):
        idx=rng.integers(len(arr),size=(min(DRAWS-i,200),len(arr)),dtype=np.int32)
        boost.extend(twice[idx].sum(axis=1).tolist())
    scale=2*len(arr)
    lo,hi=np.percentile(boost,[2.5,97.5])
    return [int(twice.sum())/scale,float(lo)/scale,float(hi)/scale]

def summarize(rows,center,m,p):
    n=len(rows)
    if not n:return None
    entries=[[mask(v,m,p) for v in panel] for panel in rows]
    assert all(len(x)==4 for x in entries)
    alerts=[]
    for j in range(4):
        if center==80 and j<2:
            assert all(x[j] is None for x in entries)
            alerts.append(None)
        else:
            assert all(x[j] is not None for x in entries)
            alerts.append(sum(bool(x[j]) for x in entries))
    steps=[[] for _ in range(n)]
    report=[]
    for j in range(3):
        if alerts[j] is None:
            report.append(None);continue
        words=center-2+j
        cells=Counter()
        added=removed=touched=unchanged_alert=0
        for i,r in enumerate(entries):
            a,b,g,l=change(r[j],r[j+1],words)
            cells[a,b]+=1
            added+=g
            removed+=l
            touched+=int(g+l>0)
            unchanged_alert+=int(a==b==1 and g+l>0)
            steps[i].append(int(a!=b))
        assert cells[1,0]+cells[1,1]==alerts[j] and cells[0,1]+cells[1,1]==alerts[j+1]
        assert added+removed<=n*words
        report.append(dict(start=words,appear=cells[0,1],vanish=cells[1,0],
                           change=wilson(cells[1,0]+cells[0,1],n),same=n*words,add=added,remove=removed,
                           touched=wilson(touched,n),bothAlertedButRelocated=unchanged_alert))
    out=dict(alerts=alerts,steps=report,delta=paired(steps) if center!=80 else None)
    if center==90:
        extra=inspect_grid(rows,m,p)
        assert sum(extra['grid'].values())==n
        assert sum(extra['reasons'][k] for k in GRID[3:])==report[1]['change'][0]
        out.update(extra)
    return out

def tags(r):
    if r['section']=='figure':return [r['domain']]
    s=r['section']
    return [s]+(['quant-'+s] if r['domain']=='quant-ph' else [])

def pair_state(a,b,center):
    key=str(center)
    pa,pb=a['panels'][key],b['panels'][key]
    if isinstance(pa,str):
        assert isinstance(pb,str)
        return pa+'/'+pb
    cuts=[any(x['clipped'] for v in panel for k in LOCAL for x in v['scores'][k]['rows'])
          for panel in (pa,pb)]
    if any(cuts):return '/'.join('clipped' if x else 'partner' for x in cuts)
    return 'yes'

def cohort(data,center):
    ids=[]
    cases=[[],[]]
    ledger=Counter()
    for a,b in data:
        state=pair_state(a,b,center)
        ledger[state]+=1
        if state=='yes':
            ids.append(a['paper'])
            for arm,item in enumerate([a,b]):cases[arm].append(item['panels'][str(center)])
    assert len(ids)==len(set(ids))
    out=dict(initial=len(data),n=len(ids),ids=ident(sorted(ids)),ledger=dict(sorted(ledger.items())))
    out['results']={budget:{m:[summarize(rows,center,m,i) for rows in cases] for m in METHODS}
                    for i,budget in enumerate(BUDGETS)}
    return out

def compute():
    records,headers,summary=validated()
    groups={g:[(a,b) for a,b in pairs(records) if g in tags(a)] for g in PANEL}
    panels={}
    for g,data in groups.items():
        assert data and len(data)==len({a['paper'] for a,b in data})
        panels[g]={str(k):cohort(data,k) for k in LIMITS[data[0][0]['section']]}
    ids=[{a['paper'] for a,b in groups[g]} for g in ('all','cue')]
    return dict(schema='paper-lens-edge-stability/1',receipts={
               p.relative_to(HERE).as_posix():sha(p.read_bytes()) for p in
               (SUMMARY,HERE/'edge_metrics.py',HERE/'second_read.py')},
               seed=SEED,draws=DRAWS,inputs=summary['counts'],runtime=headers,
               commonFigurePapers=len(ids[0]&ids[1]),panels=panels)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    a=parser.parse_args()
    if not __debug__ or a.record and OUT.exists():
        parser.error('Enable assertions. Record to a fresh file only.')
    report=compute()
    if a.record:
        with OUT.open('x',encoding='utf8',newline='\n') as f:
            json.dump(report,f,allow_nan=False,indent=1)
            f.write('\n')
    assert report==load(OUT)
    print('Comparable papers',{k:[v['n'] for v in group.values()] for k,group in report['panels'].items()},
          sha(OUT.read_bytes()))
