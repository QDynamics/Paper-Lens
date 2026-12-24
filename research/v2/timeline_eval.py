"""Development-only calibration on natural abstract revisions, with no replacement of missing data."""
import argparse,math
from collections import Counter
import numpy as np
from timeline_score import BASE,HERE,DATA,LEDGER,COUNT,TIME,dh,read,save,cached,assignment
from field_eval import thresholds
from measure import auc,rate
from paper_intervals import GroupIndex,interval
DEV=BASE/'development.json'
LOCK=BASE/'lock.json'
OUTPUT=BASE/'test.json'
OFFLINE=['rank','shift','combined']
EXTERNAL=['luca','desklib']
END=OFFLINE+EXTERNAL
CANDIDATES=['d-'+k for k in OFFLINE]+['delta','half','edit']
METHODS=END+['amount','final']+CANDIDATES+['d-'+k for k in EXTERNAL]
BUDGETS=['p05','p01']
LEVELS=[0,.05,.10,.20,.30,.40,.60,1.0]
def application(r,k,alternate=False):
    chosen=r['prompts'][k]
    if alternate:chosen='1' if chosen=='4' else '4'
    return k+chosen
def why(r,k='polish',alternate=False):
    required=['initial','original']
    if r['split']!='cal':required.append(application(r,k,alternate))
    for name in required:
        v=r['fields'][name]
        if 'skip' in v:return name.rstrip('14')+'/'+v['skip']
        if v['clipped']:return name.rstrip('14')+'/clipped'
    if r['changes']['original']['amount']==0:return 'unchanged visible words'
    return 'ok'
def select(rows,split,k='polish',alternate=False):
    sub=[r for r in rows if r['split']==split]
    reasons=[why(v,k,alternate) for v in sub]
    rs=[r for r,y in zip(sub,reasons,strict=True) if y=='ok']
    assert len({r['paper'] for r in rs})==len(rs)
    info=dict(n=len(sub),evaluated=len(rs),why=dict(Counter(reasons)),parts=dict(Counter(v['role'] for v in rs)))
    if split!='cal':
        info['unchangedEnd']=sum(r['fields'][application(r,k,alternate)]['hash']==r['fields']['original']['hash'] for r in rs)
        info['noChangeVsFirst']=sum(r['changes'][application(r,k,alternate)]['amount']==0 for r in rs)
    return rs,info

def score(r,method,name='original',direct=False):
    p='original' if direct and name!='original' else 'initial'
    v=r['fields'][name]['values']
    if method in END:return v[method]
    if method.startswith('d-'):
        k=method[2:]
        return v[k]-r['fields'][p]['values'][k]
    return r['changes'][('direct-' if p=='original' else '')+name][method]
def arrays(rows,method,k='polish',alternate=False,direct=False):
    a=[score(v,method) for v in rows]
    b=[score(v,method,application(v,k,alternate),direct) for v in rows]
    assert all(map(math.isfinite,a+b))
    return np.array(a),np.array(b)
def strata(rows,k='polish',alternate=False,direct=False):
    a,b=arrays(rows,'amount',k,alternate,direct)
    def sets(v):
        seq=np.searchsorted(np.array(LEVELS)[1:-1],v,side='right')
        return [seq==i for i in range(len(LEVELS)-1)]
    bins=[(x,y,min(int(x.sum()),int(y.sum()))) for x,y in zip(sets(a),sets(b),strict=True)]
    assert sum(x.sum() for x,y,n in bins)==sum(y.sum() for x,y,n in bins)==len(rows)
    return bins,np.abs(a-b)<=.05+1e-12

def single(v,cut):
    return rate(int((v>cut).sum()),len(v))
def metrics(rows,cut,method,k='polish',alternate=False,direct=False,levels=None):
    assert rows and cut is not None
    h,g=arrays(rows,method,k,alternate,direct)
    no=h>cut;yes=g>cut
    words=np.array([v['fields']['original']['n'] for v in rows])
    new=np.array([v['fields'][application(v,k,alternate)]['n'] for v in rows])
    fp=int(no.sum());tp=int(yes.sum());p=int((yes*new).sum());q=int((no*words).sum())
    a=dict(cut=cut,n=len(rows),human=single(h,cut),polish=single(g,cut),auc=auc(h,g),
        within=float(np.mean((g>h)+.5*(g==h))),precision=tp/(tp+fp) if tp+fp else None,
        fpPerK=1000*fp/int(words.sum()),markedPerK=1000*q/int(words.sum()),
        wordRecall=p/int(new.sum()),wordPrecision=p/(p+q) if p+q else None,wordF1=2*p/(int(new.sum())+p+q))
    if levels is not None:
        bins,close=levels
        common=sum(n for x,y,n in bins)
        a['common']=common
        if common:
            a['adjusted']=dict(auc=sum(auc(h[x],g[y])*n for x,y,n in bins if n)/common,
              fp=sum(float(np.mean(no[x]))*n for x,y,n in bins if n)/common,
              tp=sum(float(np.mean(yes[y]))*n for x,y,n in bins if n)/common)
        a['close']=dict(n=int(close.sum()),human=single(h[close],cut),polish=single(g[close],cut),
             auc=auc(h[close],g[close]) if np.any(close) else None)
    return a
def develop(rows):
    c,cal=select(rows,'cal')
    dev,d=select(rows,'validation')
    assert len(c)>=100 and len(dev)>=40
    assert not set(v['paper'] for v in c)&set(v['paper'] for v in dev)
    cuts={m:thresholds([score(v,m) for v in c]) for m in METHODS}
    panel={b:{m:metrics(dev,cuts[m][b],m) for m in METHODS} for b in BUDGETS}
    def best(ms):
        def key(m):
            z=panel['p05'][m]
            return z['polish'][2],-z['human'][2],z['auc']
        return max(ms,key=key)
    return dict(cal=cal,validation=d,cuts=cuts,metrics=panel,
        existing=best(OFFLINE),external=best(EXTERNAL),chosen=best(CANDIDATES))

def lock(verify=True):
    z=dict(files={p.name:dh(p) for p in (COUNT,LEDGER,TIME,DEV,DATA)},
        code={k:dh(HERE/k) for k in ['timeline_eval.py','timeline_test.py','paper_intervals.py','field_eval.py']},
        plan=dict(minN=250,quantum=75,fp=.075,deltaFP=.02,gain=.05,seed=20261223,draws=10000,aucDraws=2000))
    save(LOCK,z,verify)
    print('Version test lock',dh(LOCK))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    data=develop(cached())
    save(DEV,data,a.check)
    print('Calibration',data['cal'],'Development',data['validation'])
    for k,m in data['metrics']['p05'].items():
        print(k,m['human'][0],m['polish'][0],round(m['auc'],4))
    print('Chosen',data['chosen'],data['existing'],data['external'])
    lock(a.check)
