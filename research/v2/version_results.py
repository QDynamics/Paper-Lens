"""Version contrast with paired method resampling and explicit reference denominators."""
import argparse
import itertools
import json

import numpy as np

from intro_inputs import saved
from intro_metrics import base_check, evaluate, resample
from intro_review import guarded, select, SUMMARY, ASTRO
from version_scans import LEDGER, COMMIT, gather
from whole_analysis import DRAWS, change, ident, wilson
from whole_input import HERE, BUDGETS, retained, load, sha
from whole_order import metrics, panels as prior, TARGET
from whole_replay import ALGORITHMS

OUT=HERE/"version-results.json"
SEED=202612240623
FOCUS=("aig","aig-equal","field/"+ASTRO,"idm","pmc-early","pmc-later")

def old_values():
    data=gather()
    lookup={}
    coverage={}
    for d,row in zip(itertools.chain(retained(),saved()),data,strict=True):
        key=d.get("dataset","cc")+"-"+d["section"]+"-"+d["arm"]
        values=coverage.setdefault(key,dict(offered=0,empty=0,oldMeasured=0,oldTokens=0,
            tokens=0,newComparable=0,oneOrMore=0,sameCount=0))
        n=row[1]
        values["offered"]+=1
        values["empty"]+=not d["characters"]
        values["oldMeasured"]+=n>0
        values["oldTokens"]+=n
        values["tokens"]+=d["tokens"]
        values["newComparable"]+=d["quick"][0]["checked"]
        values["oneOrMore"]+=bool(d["quick"][0]["checked"])
        values["sameCount"]+=bool(n and n==d["quick"][0]["checked"])
        assert lookup.setdefault(row[0],row[1:])==row[1:]
    return lookup,coverage

def panels(previous=False):
    orig,info=prior()
    assert info==load(TARGET)["production"]
    for key,(_,pairs) in orig.items():
        yield "cc-"+key,dict(paired=True,items={"original":[p[0] for p in pairs],"reworded":[p[1] for p in pairs]})
    if previous:
        return
    h,_=guarded()
    by=select(h)
    for key in FOCUS:
        yield key,by[key]

def align(group,lookup):
    arms=group["items"]
    if group["paired"]:
        paired=list(zip(*arms.values(),strict=True))
        assert all(len({d["paper"] for d in p})==1 for p in paired)
        pos=[j for j,pair in enumerate(paired) if all(lookup[d["digest"]][0] for d in pair)]
        items={k:[v[i] for i in pos] for k,v in arms.items()}
    else:
        items={k:[r for r in v if lookup[r["digest"]][0]] for k,v in arms.items()}
    for v in items.values():
        assert v
        for d in v:
            d["oldScan"]=lookup[d["digest"]]
    return items

def operational(d,k,j):
    sample=d["score"][k][j]
    if d["section"]=="abstract":
        assert d["usable"]==(0,) and sample["codes"][0] is not None
        return bool(sample["codes"][0])
    assert type(sample["intro"]["above"]) is bool
    return sample["intro"]["above"]

def actual(v,eligible):
    n=len(v)
    assert len(set(d["paper"] for d in v))==n
    w=[d["oldScan"][0] for d in v]
    r=[d["score"]["quick"][0]["checked"] for d in v]
    assert all(all(s[0]["checked"]==m for s in d["score"].values()) for m,d in zip(r,v,strict=True))
    old=[d["oldScan"][3]>=50 for d in v]
    info=dict(n=n,offered=eligible,old=wilson(sum(old),n),paperIDs=ident([d["paper"] for d in v]),
              oldTokens=sum(w),newTokens=sum(r),available=sum(d["tokens"] for d in v),
              same=sum(a==b for a,b in zip(w,r)),newerFewer=sum(a>b for a,b in zip(w,r)),
              totalAbsWordChange=sum(abs(x-y) for x,y in zip(w,r)),checks={})
    for k in ALGORITHMS:
        results=info["checks"][k]={}
        for j,p in enumerate(BUDGETS):
            values=[operational(d,k,j) for d in v]
            results[p]=dict(rate=wilson(sum(values),n),change=change(old,values))
    return info

def inputs(d):
    out=dict(legacy=d["oldScan"][3],rank=d["oldScan"][4])
    for key in ALGORITHMS:
        for kind,score in d["ordered"][key].items():
            if kind!="upper":
                out[key+"-"+kind]=score
    return out

def compare(name,ref,alt,paired,draws=DRAWS,batch=48):
    # One version of one document carries weight across all methods within a draw.
    ids=[d["paper"] for d in ref]
    vs=[d["paper"] for d in alt]
    if paired:
        assert ids==vs
    else:
        assert set(ids).isdisjoint(vs)
    x,y=([inputs(d) for d in rows] for rows in (ref,alt))
    engines,out={},{}
    for form in x[0]:
        engines[form],out[form]=base_check([d[form] for d in x],[d[form] for d in y])
    seed=SEED+int(sha((name+"|"+ident(ids)+"|"+ident(vs)).encode())[:10],16)
    rng1,rng2=[np.random.default_rng(g) for g in np.random.SeedSequence(seed).spawn(2)]
    samples={m:[] for m in engines}
    for start in range(0,draws+1,batch):
        size=min(batch,draws+1-start)
        a=resample(len(x),rng1,start,size)
        b=a if paired else resample(len(y),rng2,start,size)
        for k,engine in engines.items():
            samples[k].append(evaluate(engine,a,b))
    curves={k:np.vstack(v) for k,v in samples.items()}
    for k,v in curves.items():
        out[k]["observed"]=metrics(v)
        out[k]["minusOldCoverage"]=metrics(v-curves["legacy"])
        out[k]["minusOldRank"]=metrics(v-curves["rank"])
    return dict(seed=seed,paired=paired,nRef=len(ref),nAlt=len(alt),methods=out)

def panel(key,group,lookup):
    rows=align(group,lookup)
    out=dict(paired=group["paired"],section=rows["original"][0]["section"],arms={},comparisons={})
    for arm,v in rows.items():
        out["arms"][arm]=actual(v,len(group["items"][arm]))
        if arm!="original":
            out["comparisons"][arm]=compare(key,rows["original"],v,group["paired"])
    return out

def calculate(early=False):
    ledger,coverage=old_values()
    files=[LEDGER,TARGET,HERE/"version_results.py",HERE/"intro_metrics.py",HERE/"version_scans.py"]
    if not early:
        files.append(SUMMARY)
    out=dict(schema="paper-lens-section-versions/1",commit=COMMIT,replicates=DRAWS,
             inputs={f.name:sha(f.read_bytes()) for f in files},flow=coverage,panels={})
    for name,group in panels(early):
        r=out["panels"][name]=panel(name,group,ledger)
        print("Verified",name,[(k,d["n"]) for k,d in r["arms"].items()],flush=True)
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    p.add_argument("--cc-only",action="store_true",help="Run the CC checks only, without creating the final record.")
    a=p.parse_args()
    if not __debug__ or a.record and (a.cc_only or OUT.exists()):
        p.error("Use assertions, the complete panel, and preserve existing results.")
    result=calculate(a.cc_only)
    if a.record:
        with OUT.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(result,indent=2,allow_nan=False)+"\n")
    if not a.cc_only:
        assert result==load(OUT)
        print("Verified complete comparisons.",len(result["panels"]),sha(OUT.read_bytes()))
