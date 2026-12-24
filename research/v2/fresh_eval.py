"""Symmetric local comparison. Each position is scored once against the other two."""
import argparse,hashlib,json,math
from collections import Counter,defaultdict
from itertools import permutations
import numpy as np
from fresh_score import HERE,BASE,FRAME,PART,LEDGER,TIME,read,validate,sha,save,dh,records,cached
from fresh_clean import RECORD,FILTER,RATINGS
from fresh_direction import SPEC,pins
from fresh_input import ROOT,PANEL
from measure import rate,auc
from field_eval import thresholds
from paper_intervals import GroupIndex,interval
DEVELOP=BASE/'development.json'
FROZEN=BASE/'lock.json'
REPORT=BASE/'comparison.json'
ARMS=['desklib','luca','cross','contrast']
CANDIDATES=[k+'-'+str(j) for k in ('raw','lexical','grammar') for j in (0,1,2)]
METHODS=ARMS+CANDIDATES
MODES=('raw','tidy')
BUDGETS=('p05','p01')
def reconcile():
    rows,ledger=cached()
    doc=read(RECORD)
    assert doc['definition']==dh(FILTER) and doc['final']==dh(RATINGS) and doc['history']==dh(SPEC)
    assert doc['script']==dh(HERE/'fresh-filter.cjs') and read(SPEC)['source']==pins()
    for z,x in zip(ledger,records(RATINGS),strict=True):
        assert z['id']==x['id'] and z['hash']==x['hash']
        assert all(math.isfinite(x[k]) for k in ('lexical','grammar','raw'))
        z.update(x)
    return rows,ledger
def reason(r,data):
    for p in r['paragraphs']:
        if p.get('skip'):return p['skip']
        if any(data[p[k]][m]['clipped'] for k in MODES for m in ('luca','desklib')):return 'clipped'
    return 'ok'
def eligible(rows,ledger,group,screen=True):
    a=[r for r in rows if r['group']==group and (r['included'] or not screen)]
    good=[];by=defaultdict(list);first=defaultdict(list);reasons=Counter()
    for r in a:
        first[r['article']].append(r)
        why=reason(r,ledger);reasons[why]+=1
        if why=='ok':
            good.append(r)
            by[r['article']].append(r)
    def one(groups):
        return [min(v,key=lambda z:sha('triple-primary:'+z['pair'])) for k,v in sorted(groups.items())]
    selected=one(by)
    unconditioned=one(first)
    natural=[r for r in unconditioned if reason(r,ledger)=='ok']
    info=dict(papers=len(first),groups=len(a),valid=len(selected),totalValid=len(good),reason=reasons,
        natural=len(natural),identical=sum(r['same'] for r in a),identicalSelected=sum(r['same'] for r in selected),
        sample=sha(''.join(r['pair'] for r in selected)))
    assert len(set(v['article'] for v in selected))==len(selected) and len(good)==reasons['ok']
    return selected,good,natural,info
def values(data,m):
    k=m.split('-')[0]
    def item(x):
        if k in ('luca','desklib'):return data[x][k]['margin']
        return data[x][k]
    return item
def contrast(z,m):
    # Exactly two floating-point operands are summed. Commutation makes
    # the local estimate invariant even at a tie when positions change.
    if m in ARMS:return z
    strength=float(m.split('-')[1])*.5
    return z-strength*.5*(z[:,[1,2,0]]+z[:,[2,0,1]])
def scores(rows,ledger,k,m,verify=False):
    item=values(ledger,m)
    z=np.array([[item(v[k]) for v in r['paragraphs']] for r in rows],dtype=float)
    def compare(distribution):
        out=contrast(distribution,m)
        if verify:
            for order in permutations(range(3)):
                assert np.array_equal(out[:,order],contrast(distribution[:,order],m))
        return out
    return compare(z[:,[0,1,3]]),compare(z[:,[0,2,3]])
def readings(rows,ledger,mode,m,cut,verify=False):
    h,g=scores(rows,ledger,mode,m,verify)
    n=np.array([[v['n'] for v in r['paragraphs']] for r in rows],dtype=int)
    orig=n[:,[0,1,3]]
    mix=n[:,[0,2,3]]
    p=h>cut;q=g>cut
    tie=(g==g.max(axis=1,keepdims=True))
    return dict(fp=p.any(axis=1),alert=q.any(axis=1),hit=q[:,1],spill=q[:,[0,2]].any(axis=1),
         pureHit=p[:,1],old=p.sum(axis=1),other=q[:,[0,2]].sum(axis=1),
         top=tie[:,1]/tie.sum(axis=1),maxH=h.max(axis=1),maxG=g.max(axis=1),rawH=h[:,1],rawG=g[:,1],
         tp=mix[:,1]*q[:,1],total=mix[:,1],highlight=(mix*q).sum(axis=1),original=orig.sum(axis=1),
         extra=(orig*p).sum(axis=1),preserved=mix[:,0]+mix[:,2])
def summary(d):
    z={k:int(v.sum()) for k,v in d.items() if k not in ('top','maxH','maxG','rawH','rawG')}
    n=len(d['hit']);k=z['highlight']
    return dict(n=n,counts=z,fpr=rate(z['fp'],n),window=rate(z['old'],3*n),target=rate(z['hit'],n),
         passage=rate(z['alert'],n),spill=rate(z['spill'],n),
         point=rate(z['pureHit'],n),precision=z['tp']/k if k else None,recall=z['tp']/z['total'],
         f1=2*z['tp']/(z['total']+k),perK=1000*z['extra']/z['original'],
         neighborsPerK=1000*(k-z['tp'])/z['preserved'],top=float(d['top'].mean()),
         pooledPrecision=z['tp']/(k+z['extra']) if k+z['extra'] else None,
         auc=auc(d['rawH'],d['rawG']),documentAUC=auc(d['maxH'],d['maxG']))
def compare_set(rows,ledger,cuts,mode,budget,methods,verify=False):
    return {m:summary(readings(rows,ledger,mode,m,cuts[mode][m][budget],verify)) for m in methods}
def develop(rows,ledger):
    cal,_,_,ci=eligible(rows,ledger,'cal')
    dev,_,_,di=eligible(rows,ledger,'validation')
    assert len(cal)>=200 and len(dev)>=180 and not {v['article'] for v in cal}&{v['article'] for v in dev}
    cuts={};panels={}
    for mode in MODES:
        cuts[mode]={}
        for m in METHODS:
            # The original alone supplies the threshold. Replacements are
            # used for eligibility but never for comparison cutoffs.
            item=values(ledger,m)
            z=np.array([[item(v[mode]) for v in (r['paragraphs'][0],r['paragraphs'][1],r['paragraphs'][3])] for r in cal])
            h=contrast(z,m).max(axis=1)
            cuts[mode][m]=thresholds(h)
        panels[mode]={b:compare_set(dev,ledger,cuts,mode,b,METHODS,b=='p05') for b in BUDGETS}
    def best(methods):
        def key(m):
            v=panels['raw']['p05'][m]
            return (v['target'][2],-v['fpr'][2],v['f1'])
        return max(methods,key=key)
    return dict(calibration=ci,development=di,thresholds=cuts,panels=panels,
                strongest=best(ARMS),candidate=best(CANDIDATES))
def identity():
    return dict(data={x.name:dh(x) for x in (PANEL,FRAME,LEDGER,TIME,RECORD,SPEC,FILTER,DEVELOP)},
            scripts={p:dh(HERE/p) for p in ['fresh_eval.py','fresh_score.py','fresh_clean.py','fresh_compare.py','fresh-filter.cjs']},
            gate=dict(size=180,maxFalse=.075,allowance=.02,gain=.05),seed=20261223,draws=10000)
def lock(verify=True):
    save(FROZEN,identity(),verify)
    print(dh(FROZEN))
def show(dev):
    print('Reference',dev['calibration'],'Development',dev['development'])
    for m,r in dev['panels']['raw']['p05'].items():
        print(m,'fp',r['fpr'][0],'target',r['target'][0],'f1',round(r['f1'],4),'auc',round(r['auc'],4),
              'tidy',dev['panels']['tidy']['p05'][m]['target'][0])
    print('Reference',dev['strongest'],'candidate',dev['candidate'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    dev=develop(*reconcile())
    save(DEVELOP,dev,a.check)
    show(dev);lock(a.check)
