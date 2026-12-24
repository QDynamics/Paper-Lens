"""Even sparse groups and unusable counterparts stay in the output."""
import argparse
from pathlib import Path
from collections import Counter
import numpy as np
from brief_scores import PLAN,SCORES,COST,METHODS,read,dh,BASE,save,cached
from brief_input import TASKS
from trace_eval import weighted_auc,R,BUDGETS
from measure import rate,auc
REF=BASE/'limits.json'
RESULT=BASE/'comparison.json'
SEED=20261224
def select(rows,group,part,tag):
    return [(v['paper'],v['views'][tag]) for v in rows if v['group']==group and v['part']==part
            and tag in v['views'] and v['views'][tag]['reason']=='ok']
def limits(v):
    out={'n':len(v)}
    for k in METHODS:
        vals=sorted([r['score'][k] for _,r in v],reverse=True)
        out[k]={}
        for p,d in BUDGETS.items():
            j=(len(v)+1)//d
            assert j>0
            out[k][p]=vals[j-1]
            out[k][p+'Alerts']=sum(x>vals[j-1] for x in vals)
    return out
def calibration(rows,check):
    pool=select(rows,'physics','cal','original')+select(rows,'cs','cal','original')
    trace=select(rows,'trace','cal','human')
    assert len({v[0] for v in pool+trace})==len(pool)+len(trace)
    save(REF,dict(source=dh(PLAN),data=dh(SCORES),code=dh(Path(__file__)),timing=dh(COST),
                  pooled=limits(pool),trace=limits(trace),nPhysics=len(select(rows,'physics','cal','original'))),check)
    print('Calibration',len(pool),len(trace),dh(REF),flush=True)
def counts(values,key,t):
    n=len(values);a=sum(r['score'][key]>t for _,r in values)
    return rate(a,n)
def reference_results(h,refs):
    words=sum(z['n'] for _,z in h)
    out={}
    for source,ref in refs.items():
        out[source]={}
        for m in METHODS:
            out[source][m]={}
            for p in BUDGETS:
                a=counts(h,m,ref[m][p])
                out[source][m][p]={'alerts':a,'perK':1000*a[0]/words if words else None}
    return dict(n=len(h),words=words,rates=out)
def weights(h,g):
    keys=sorted(set(i for i,_ in h+g));n=len(keys)
    order={v:i for i,v in enumerate(keys)}
    gen=np.random.default_rng(SEED)
    mult=np.array([np.bincount(gen.integers(n,size=n),minlength=n) for _ in range(R)],dtype=float)
    return tuple(mult[:,[order[x] for x,_ in z]] for z in [h,g])
def compare(h,g,refs,paired):
    if paired:assert [i for i,_ in h]==[i for i,_ in g]
    base=reference_results(h,refs)
    obj=dict(controls=base,positive=len(g),positiveWords=sum(x['n'] for _,x in g),
             identical=sum(bool(x.get('same')) for _,x in g),auc={},positiveAlerts={})
    if not g:return obj
    for s,r in refs.items():
        obj['positiveAlerts'][s]={m:{p:counts(g,m,r[m][p]) for p in BUDGETS} for m in METHODS}
    c=refs['pooled']
    lv=[int(v['score']['luca']>c['luca']['p05'])-int(v['score']['desklib']>c['desklib']['p05']) for _,v in g]
    d=np.array(lv)
    delta=np.random.default_rng(SEED).choice(d,size=(R,len(g))).mean(axis=1)
    obj['pairedGain']=dict(n=len(d),value=float(d.mean()),plus=lv.count(1),minus=lv.count(-1),
                  interval=np.quantile(delta,[.025,.975]).tolist(),adjusted=np.quantile(delta,[.025/3,1-.025/3]).tolist())
    if not h:return obj
    if min(len(h),len(g))>=15:u,v=weights(h,g)
    for k in METHODS:
        left,right=[np.array([y['score'][k] for _,y in z]) for z in [h,g]]
        obj['auc'][k]=weighted_auc(left,right,u,v) if min(len(h),len(g))>=15 else [auc(left,right),None,None]
    return obj
def test_group(rows,group,refs,part='test'):
    human='human' if group=='trace' else 'original'
    panel=[r for r in rows if r['group']==group and r['part']==part]
    h=select(panel,group,part,human)
    sizes=Counter()
    for v in panel:
        for name,r in v['views'].items():
            sizes[name+'/'+r['reason']]+=1
    result=dict(start=len(panel),unitCounts=dict(sizes),papers=len({r['paper'] for r in panel}),
         controls=reference_results(h,refs),outcomes={})
    if group=='trace':
        result['overlapLong']=len({r['paper'] for r in panel if r['related']})
        for label in ['mixed','ai']:
            g=select(panel,group,part,label)
            result['outcomes'][label]=compare(h,g,refs,False)
            types=sorted({r['condition'] for r in panel if label in r['views']})
            for c in types:
                z=select([r for r in panel if r['condition']==c],group,part,label)
                assert len({i for i,_ in z})==len(z)
                result['outcomes'][label+'/'+c]=dict(n=len(z),pooledAt5={m:counts(z,m,refs['pooled'][m]['p05']) for m in METHODS})
    else:
        hmap=dict(h)
        for task in TASKS:
            g=select(panel,group,part,task)
            aligned=[(i,r) for i,r in g if i in hmap]
            narrow=[(i,r) for i,r in aligned if abs(r['n']-hmap[i]['n'])<=5]
            for name,v in [(task,aligned),(task+'-5',narrow)]:
                result['outcomes'][name]=compare([(i,hmap[i]) for i,_ in v],v,refs,True)
    return result
def ready(values,g):
    x=values[g];v=x['outcomes']['mixed' if g=='trace' else 'polish']
    q=x['controls']['rates']['pooled']
    a=q['luca']['p05']['alerts'];b=q['desklib']['p05']['alerts']
    ok=dict(original=x['controls']['n']>=100,positive=v['positive']>=80,
            false=bool(a and a[2]<=.075),increase=bool(a and b and a[2]-b[2]<=.02),
            benefit=bool(v.get('pairedGain') and v['pairedGain']['adjusted'][0]>0))
    return dict(conditions=ok,passed=all(ok.values()))
def test(rows,check):
    r=read(REF)
    assert r['source']==dh(PLAN) and r['data']==dh(SCORES) and r['code']==dh(Path(__file__))
    refs={k:r[k] for k in ('pooled','trace')}
    groups={k:test_group(rows,k,refs) for k in ['physics','cs','quantum','trace']}
    admission={g:ready(groups,g) for g in groups}
    accepted=all(admission[g]['passed'] for g in ('physics','cs','trace'))
    save(RESULT,dict(thresholds=dh(REF),resamples=R,seed=SEED,results=groups,admission=admission,passed=accepted,
              eligibleQuantum=accepted and admission['quantum']['passed'],validation=test_group(rows,'trace',refs,'valid')),check)
    print('Test originals',{k:v['controls']['n'] for k,v in groups.items()},'admit',accepted,dh(RESULT))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['cal','test'])
    p.add_argument('--check',action='store_true');a=p.parse_args()
    (calibration if a.mode=='cal' else test)(cached()[0],a.check)
