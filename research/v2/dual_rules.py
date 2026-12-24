"""Fixed upper-tail ranks, operating points and admission policy. No article features."""
from bisect import bisect_left
from collections import Counter,defaultdict
import numpy as np
from field_eval import BUDGETS,thresholds
from measure import rate
from paper_intervals import SEED,REPS,interval
METHODS=['desklib','luca','contrast','cross','both','deskWord','lucaWord','three']
SINGLE=METHODS[:2]
CORE=METHODS[:4]
PRIMARY='both'
APPROACHES=['local','guard']
PAIRS=dict(both=['desklib','luca'],deskWord=['desklib','cross'],lucaWord=['luca','cross'],
           three=['desklib','luca','cross'])
def readings(s):
    return {m:s[m]['margin'] if m in SINGLE else s[m] for m in CORE}
def empirical(pool):
    return {m:sorted(readings(x)[m] for x in pool) for m in ('desklib','luca','cross')}
def top_tail(array,x):
    return len(array)+1-bisect_left(array,x)
def apply(v,ref):
    ranks={m:top_tail(arr,v[m]) for m,arr in ref.items()}
    result=dict(v)
    for name,pair in PAIRS.items():
        n=-1
        for m in pair:n*=ranks[m]
        result[name]=n
    return result

def calibrate(originals,early):
    assert len(originals)>0 and len(early)>0
    out={}
    for m in METHODS:
        a,b=[thresholds([r[m] for r in z]) for z in [originals,early]]
        if any(t is None for t in [*a.values(),*b.values()]):raise ValueError('Fewer than 99 calibration inputs')
        strict={k:max(a[k],b[k]) for k in BUDGETS}
        out[m]=dict(local=a,early=b,guard=strict)
    return out

def decision_rates(x,limits):
    return {name:{b:rate(int(np.sum(x>cut)),len(x)) for b,cut in section.items()}
            for name,section in limits.items() if name in APPROACHES}
def freq(v,b='p05',m=PRIMARY,arm='ctrl'):
    return v['methods'][m][arm]['guard'][b][2]
def gain(v,b='p05',arm='tp'):
    return {m:freq(v,b,PRIMARY,arm)-freq(v,b,m,arm) for m in SINGLE}
def delta(both,other):
    z=np.asarray(both,dtype=int)-np.asarray(other,dtype=int)
    assert np.min(z)>=-1 and np.max(z)<=1
    p=[np.mean(z==i) for i in [-1,0,1]]
    a=np.random.default_rng(SEED).multinomial(len(z),p,REPS)
    draws=(a[:,2]-a[:,0])/len(z)
    return dict(value=float(np.mean(z)),won=int((z>0).sum()),lost=int((z<0).sum()),
                ci=interval(draws),ci975=interval(draws,(.0125,.9875)))
def qualifies(summary):
    x=summary['raw'];p=x['paired'];all_h=x['original'];clue=x['cue']
    costs={m:freq(p,m=m) for m in SINGLE}
    gates={
      'calibration':min(x['n'],x['early'])>=300,'paired':p['n']>=250,
      'budget5':max(freq(p),freq(all_h))<=.07,'budget1':max(freq(p,'p01'),freq(all_h,'p01'))<=.03,
      'cost':freq(p)<=max(costs.values())+.010000000000001,
      'cue':clue['n']>=80,'cueGain':clue['n']>0 and min(gain(clue).values())>=0}
    for m in SINGLE:
        gates[m+'Gain']=gain(p)[m]>=.03
        gates[m+'CI']=p['change'][m]['tp']['guard']['p05']['ci975'][0]>0
        gates[m+'AUC']=p['methods'][PRIMARY]['auc']['value']>p['methods'][m]['auc']['value']
        gates[m+'Spaced']=gain(summary['spaced']['paired'])[m]>0
    for tag,control in summary['transfer']['controls'].items():
        if tag in ['expert','early']:continue
        gates[tag]=control['n']<100 or freq(control)<=.08
    paragraph=summary['transfer']['paragraphs']['original']
    gates['paragraphs']=paragraph['n']<30 or freq(paragraph)<=.10
    return dict(conditions=gates,enabled=all(gates.values()))
