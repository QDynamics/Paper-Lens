"""Compute the frozen same-paper test. No threshold is optimized on the outcome."""
import argparse,math
from collections import defaultdict,Counter
import numpy as np
from dual_score import cached,read,save,dh,BASE,LEDGER,INVENTORY
from dual_rules import (METHODS,CORE,APPROACHES,PRIMARY,SINGLE,BUDGETS,apply,decision_rates,
                        empirical,readings,calibrate,delta,qualifies)
from paper_intervals import GroupIndex
from measure import rate,auc
from matched import fingerprint
FORMS=['raw','spaced']
CONFIG=BASE/'calibration.json'
RESULT=BASE/'analysis.json'
HISTORY=['early','later','strict','physics1','physics2','optics','devices','expert']
def prepare(rows,scores):
    groups=defaultdict(list)
    counts=defaultdict(Counter)
    for row in rows:
        g=row['group'];s=counts[g]
        s['total']+=1
        if not row['eligible']:s['unmatched']+=1
        if row.get('overlap'):s['overlap']+=1
        if 'spaced' not in row:s['words']+=1;continue
        if any(scores[row[q]][k]['clipped'] for q in FORMS for k in SINGLE):
            s['clipped']+=1;continue
        row['changed']=row['raw']!=row['spaced']
        s['ready']+=1
        if row['eligible'] and not row.get('overlap'):s['included']+=1
        groups[g].append(row)
    assert len(groups['archive'])==1373
    return groups,{k:dict(v) for k,v in counts.items()}
def matched(rows):return [r for r in rows if r['eligible'] and not r.get('overlap')]
def draw(rows,sub=False):
    pool={}
    for r in rows:
        if r['origin']=='mixed' or sub and not r['cue']:continue
        k=(r['paper'],r['origin'])
        if k not in pool or pool[k]['order']>r['order']:pool[k]=r
    return pool
def sample(rows,cues=False):
    pool=draw(rows,cues)
    a={k:v for (k,arm),v in pool.items() if arm=='original'}
    b={k:v for (k,arm),v in pool.items() if arm=='paraphrase'}
    ids=sorted(set(a)&set(b))
    return list(a.values()),list(b.values()),[a[k] for k in ids],[b[k] for k in ids]
def reference(groups,scores):
    controls=sample(matched(groups['cal']))[0]
    early=matched(groups['early'])
    pretrained=groups['archive']
    assert not ({x['paper'] for x in controls+pretrained}&{x['paper'] for x in groups['test']})
    assert len(controls)==len({v['paper'] for v in controls}) and len(early)==len({v['paper'] for v in early})
    def series(z):return dict(n=len(z),identity=fingerprint([v['id'] for v in z]))
    result=dict(source=dh(INVENTORY),scores=dh(LEDGER),archive=series(pretrained),original=series(controls),early=series(early))
    for form in FORMS:
        ref=empirical([scores[v[form]] for v in pretrained])
        x,y=[[apply(readings(scores[v[form]]),ref) for v in a] for a in (controls,early)]
        limits=calibrate(x,y)
        result[form]=dict(reference=ref,cuts=limits)
    return result
def values(rows):
    return {m:np.asarray([r['value'][m] for r in rows]) for m in METHODS}
def summary(a,b,limits,paired=False):
    metric={'ctrl':a,'tp':b}
    n=len(a) if a else len(b)
    out=dict(n=n,methods={},change={},originals=len(a),variants=len(b),
             changed=[sum(r['changed'] for r in x) for x in (a,b)],
             papers=len({r['paper'] for r in a+b}),identity=fingerprint([r['id'] for r in a+b]))
    if paired:
        assert a and len(b)==len(a)==out['papers']
        assert all(x['paper']==y['paper'] for x,y in zip(a,b,strict=True))
        bootstrap=GroupIndex([v['paper'] for v in a])
    raw={k:values(x) for k,x in metric.items() if x}
    for m in METHODS:
        methods=out['methods'][m]={k:decision_rates(z[m],limits[m]) for k,z in raw.items()}
        if paired:
            methods['auc']=bootstrap.compare([v['paper'] for v in a],raw['ctrl'][m],raw['tp'][m])
        for k in raw:
            y=methods[k]['guard']
            methods[k+'PerK']={q:t[2]*1000/120 for q,t in y.items()}
    if paired:
        for m in SINGLE:
            dif=out['change'][m]={}
            for k,val in raw.items():
                dif[k]={z:{q:delta(val[PRIMARY]>limits[PRIMARY][z][q],val[m]>limits[m][z][q])
                          for q in BUDGETS} for z in APPROACHES}
    return out
def precision(rows,limits):
    # Exclude labels 1 and 3 from *both* counts in the 0-vs-2 contrast.
    subset=[r for r in rows if r['mix'][1]==r['mix'][3]==0]
    def compute(items):
        if not items:return dict(windows=0)
        m=np.array([r['mix'] for r in items])
        all_h=int(m[:,0].sum());all_g=int(m[:,2].sum())
        out=dict(windows=len(items),papers=len({r['paper'] for r in items}),labels=m.sum(axis=0).tolist(),methods={})
        for k,v in values(items).items():
            stats=out['methods'][k]={}
            for b in BUDGETS:
                flags=v>limits[k]['guard'][b]
                fp,one,tp,three=map(int,m[flags].sum(axis=0))
                stats[b]=dict(original=fp,other=[one,three],rewrite=tp,windows=int(flags.sum()),
                    precision=tp/(tp+fp) if tp+fp else None,recall=tp/all_g if all_g else None,
                    f1=2*tp/(all_g+tp+fp) if all_g else None,spill=fp/all_h if all_h else None)
        return out
    return dict(comparable=compute(subset),boundary=compute([x for x in subset if x['mix'][0] and x['mix'][2]]),
                other=compute([x for x in rows if x['mix'][1] or x['mix'][3]]))
def fresh(groups,limits):
    clean=matched(groups['test'])
    h,g,a,b=sample(clean)
    ch,cg,ca,cb=sample(clean,True)
    panel=summary(a,b,limits,True)
    n=sample(matched(groups['cal']))[0]
    early=matched(groups['early'])
    all_raw=sample(groups['test'])
    return dict(n=len(n),early=len(early),calibration=summary(n,[],limits),guard=summary(early,[],limits),
                original=summary(h,[],limits),paraphrase=summary([],g,limits),paired=panel,
                cueOriginal=summary(ch,[],limits),cueVariants=summary([],cg,limits),cue=summary(ca,cb,limits,bool(ca)),
                unscreened=summary(all_raw[2],all_raw[3],limits,True),tokens=precision(clean,limits))
def transfer(groups,limits):
    old={};unmatched={};full={}
    for tag in HISTORY:
        rows=groups[tag]
        old[tag]=summary(matched(rows),[],limits)
        unmatched[tag]=summary([r for r in rows if not r['eligible']],[],limits)
        full[tag]=summary(rows,[],limits)
    blocks=groups['paragraphs']
    included=matched(blocks)
    def study(z):
        data={}
        for k in ['original','direct_rewrite','notes']:
            pool=[r for r in z if r['origin']==k]
            cell=summary(pool,[],limits) if k=='original' else summary([],pool,limits)
            cell['paragraphs']=len({r['document'] for r in pool})
            cell['parents']=len({r['parent'] for r in pool})
            data[k]=cell
        return data
    return dict(controls=old,unmatched=unmatched,all=full,paragraphs=study(included),
                otherParagraphs=study([r for r in blocks if not r['eligible']]))
def analyze(checking):
    rows,scores=cached()
    groups,counts=prepare(rows,scores)
    config=reference(groups,scores)
    save(CONFIG,config,checking)
    out=dict(config=dh(CONFIG),counts=counts)
    for form in FORMS:
        limits=config[form]['cuts']
        for pool in groups.values():
            for r in pool:r['value']=apply(readings(scores[r[form]]),config[form]['reference'])
        out[form]=fresh(groups,limits)
        if form=='raw':out['transfer']=transfer(groups,limits)
        print(form,out[form]['paired']['n'],out[form]['cue']['n'],flush=True)
    out['decision']=qualifies(out)
    save(RESULT,out,checking)
    print(out['decision'],dh(RESULT))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    analyze(p.parse_args().check)
