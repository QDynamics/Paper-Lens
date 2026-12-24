"""Same operating region for complete alternate passages. Independent samples stay independent."""
import argparse
import json

import numpy as np

from cutoff_audit import Scores, counts, DENOM, prefix
from whole_input import BUDGETS, HERE, load, sha
from whole_order import edge, metrics
from whole_analysis import DRAWS, ident
from intro_review import SUMMARY, ALGORITHMS, guarded, select

SCORES=HERE/"intro-order.json"
COLUMNS=(*BUDGETS,"mean","upper")
SEED=202612240614

def evaluate(spec,reference,alternative):
    n,m=len(spec.h),len(spec.a)
    assert reference.shape[1]==n and alternative.shape[1]==m and len(reference)==len(alternative)
    h=prefix(reference,spec.horder)
    auc=np.sum(alternative[:,spec.aorder]*(h[:,spec.lo]+h[:,spec.hi]),axis=1)/(2*n*m)
    z,_=spec.evaluate(np.zeros((len(reference),2)),reference,alternative)
    return np.column_stack([auc,z[:,:,2],z[:,:,3]])

def base_check(values,changes):
    h,a=np.array(values,dtype=float),np.array(changes,dtype=float)
    assert h.size and a.size and np.isfinite(h).all() and np.isfinite(a).all()
    spec=Scores(h,a)
    q=[edge(h,a,den) for den in DENOM]
    z=evaluate(spec,np.ones((1,len(h)),int),np.ones((1,len(a)),int))[0]
    naive=(h[:,None]<a).mean()+.5*(h[:,None]==a).mean()
    np.testing.assert_allclose(z,[naive,*[r["roc"] for r in q],*[r["mean"] for r in q]],atol=1e-12,rtol=0)
    return spec,dict(points=dict(zip(BUDGETS,q,strict=True)),distinct=[len(set(h)),len(set(a))],
                     zeros=[int((h==0).sum()),int((a==0).sum())])

def resample(n,rng,start,size):
    draws=counts(rng,n,size-int(start==0))
    if start==0:
        draws=np.vstack([np.ones((1,n),int),draws])
    return draws

def compare(name,ref,alt,paired,reps=DRAWS,chunk=48):
    a,b=([v["paper"] for v in rows] for rows in (ref,alt))
    assert len(set(a))==len(a) and len(set(b))==len(b)
    if paired:
        assert a==b
    else:
        assert not set(a).intersection(b)
    seed=SEED+int(sha((name+"|"+ident(a)+"|"+ident(b)).encode())[:10],16)
    engines,detail={},{}
    for k in ALGORITHMS:
        for c in COLUMNS:
            key=k+"-"+c
            engines[key],detail[key]=base_check(*([r["ordered"][k][c] for r in rows] for rows in (ref,alt)))
    engines["length"],detail["length"]=base_check(*([-r["tokens"] for r in rows] for rows in (ref,alt)))
    draws={m:[] for m in engines}
    left,right=[np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(2)]
    for start in range(0,reps+1,chunk):
        size=min(chunk,reps+1-start)
        wr=resample(len(a),left,start,size)
        wa=wr if paired else resample(len(b),right,start,size)
        for key,spec in engines.items():
            draws[key].append(evaluate(spec,wr,wa))
    together={k:np.vstack(v) for k,v in draws.items()}
    for k,values in together.items():
        assert values.shape==(reps+1,5)
        detail[k]["values"]=metrics(values)
        if k!="length":
            baseline=together[k.split("-")[0]+"-p05"]
            detail[k]["vsCoverage"]=metrics(values-baseline)
    return dict(nRef=len(a),nAlt=len(b),paired=paired,seed=seed,referenceIDs=ident(a),variantIDs=ident(b),methods=detail)

def results():
    h,report=guarded()
    output=dict(schema="paper-lens-intro-comparison/1",replicates=DRAWS,
                files={p.name:sha(p.read_bytes()) for p in
                       [SUMMARY,HERE/"cutoff_audit.py",HERE/"whole_order.py",HERE/"intro_metrics.py"]},views={})
    for name,group in select(h).items():
        target=output["views"][name]={}
        ref=group["items"]["original"]
        for arm,rows in group["items"].items():
            if arm=="original":
                continue
            q=target[arm]=compare(name,ref,rows,group["paired"])
            source=report["panels"][name]["arms"]
            assert q["referenceIDs"]==source["original"]["paperIDs"] and q["variantIDs"]==source[arm]["paperIDs"]
            for k in ALGORITHMS:
                for p in BUDGETS:
                    z=q["methods"][k+"-"+p]["zeros"]
                    for i,t in enumerate(("original",arm)):
                        row=source[t]
                        assert z[i]==row["n"]-row["methods"][k][p]["any"]["above"][0]
            print(name,arm,q["nRef"],q["nAlt"],"paired" if group["paired"] else "independent",flush=True)
        if not target:
            assert name.startswith("pmc-")
            del output["views"][name]
    return output

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    a=p.parse_args()
    if not __debug__ or a.record and SCORES.exists():
        p.error("Keep prior results and use assertions.")
    outcome=results()
    if a.record:
        with SCORES.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(outcome,indent=2,allow_nan=False)+"\n")
    assert outcome==load(SCORES)
    print("Verified retrospective curves for",len(outcome["views"]),"groups.",sha(SCORES.read_bytes()))
