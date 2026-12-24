"""Match production decisions independently, with optional reparse of every raw field."""
import argparse
import json
from pathlib import Path

from whole_input import HERE, ROOT, INDEX, BUDGETS, LOCAL, enc, load, retained, request, sha, stream
from whole_scores import verified, destination

RECEIPT = HERE/"whole-replay.json"
REF = load(ROOT/"lib/budgets.json")
GUARD = load(ROOT/"lib/physics-guard.json")
GROUP = load(ROOT/"lib/paper-reference.json")["introduction"]
ALGORITHMS = ("quick",*LOCAL)

def index():
    h=retained()
    d={k:verified(k,h) for k in LOCAL}
    return h,[{k:d[k][1][i] for k in LOCAL} for i in range(len(h))],{k:d[k][0] for k in LOCAL}

def bounds(ref,role,engine,p):
    base=REF[ref][engine][p]
    other=GUARD.get(role,{}).get(engine,{}).get(p,base)
    return max(base,other)

def expected(doc,engine,scores,p):
    measured=[]
    marks=[]
    unique=set()
    rows=iter(() if not scores else scores["rows"])
    for b in doc["blocks"]:
        value=None
        if b["eligible"]:
            z={"margin":b["raw"],"clipped":False} if engine=="quick" else next(rows)
            method=b["engine"] if engine=="quick" else engine
            if not z["clipped"] and b["ref"] and not b["unmatched"]:
                t=bounds(b["ref"],b["role"],method,p)
                value=int(z["margin"]>t)
                measured.append((b,value))
                for i in range(b["first"],b["first"]+b["n"]):
                    assert i not in unique
                    unique.add(i)
        marks.append(value)
    assert next(rows,None) is None
    hit=sum(v for _,v in measured)
    highlighted=sum(b["n"] for b,v in measured if v)
    d=dict(codes=marks,checked=len(unique),above=hit,alertWords=highlighted)
    if doc["section"]=="introduction":
        selected=[(b,v) for b,v in measured if b["kind"]=="introduction"]
        n=sum(b["n"] for b,_ in selected)
        pos=sum(b["n"] for b,v in selected if v)
        state="no-windows" if not n else "too-short" if n<150 or len(selected)<2 else "experimental"
        t=None
        if state=="experimental":
            ref=GROUP[engine+"-physics"][p]
            assert ref["calibration"]>=100
            t=ref["threshold"]
        d["intro"]=dict(state=state,n=n,count=len(selected),threshold=t,
                        above=None if t is None else pos/n>t,hit=sum(v for _,v in selected),highlighted=pos)
    return d

def paired(h,scores):
    output=[]
    for d,s in zip(h,scores,strict=True):
        r={}
        for k in ALGORITHMS:
            v=[expected(d,k,s.get(k),p) for p in BUDGETS]
            if k=="quick":
                assert v==d["quick"]
            elif d["count"]:
                r[k]=v
            else:
                assert not v[0]["checked"] and s[k] is None
                r[k]=None
        output.append(r)
    return output

def summarize(h,scores,prod):
    counts={}
    for k in ALGORITHMS:
        rs=[d["quick"] if k=="quick" else z[k] for d,z in zip(h,prod,strict=True)]
        rows=[r for r in rs if r]
        counts[k]=dict(inputs=len(rows),budgets={})
        for i,p in enumerate(BUDGETS):
            counts[k]["budgets"][p]=dict(
                evaluated=sum(v is not None for r in rows for v in r[i]["codes"]),
                above=sum(r[i]["above"] for r in rows),
                words=sum(r[i]["checked"] for r in rows),
                highlighted=sum(r[i]["alertWords"] for r in rows),
                introEligible=sum(r[i].get("intro",{}).get("above") is not None for r in rows))
    return dict(schema="paper-lens-whole-replay/1",fields=len(h),counts=counts,
                inputs=sha(INDEX.read_bytes()),files={f.relative_to(ROOT).as_posix():sha(f.read_bytes())
                for f in [HERE/"whole_replay.py",*[destination(k) for k in LOCAL]]},
                decisions=sha(b"".join(enc(r) for r in prod)))

def replay(cache=None,record=False):
    h,scores,_=index()
    if cache:
        actual=request(cache,scores=scores)
    else:
        actual=stream(dict(report=r,scores=s) for r,s in zip(h,scores,strict=True))
    native=[r["both"] for r in actual]
    independent=paired(h,scores)
    for i,(a,b) in enumerate(zip(native,independent,strict=True)):
        if a!=b:
            raise ValueError("Window decision mismatch at field "+str(i))
    record_data=summarize(h,scores,native)
    if record:
        if not cache:
            raise ValueError("Record from the original inputs first.")
        with RECEIPT.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(record_data,indent=2)+"\n")
    assert record_data==load(RECEIPT)
    print("Matched production decisions against the separate reference calculation.",len(h),record_data["decisions"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path)
    p.add_argument("--record",action="store_true")
    a=p.parse_args()
    if not __debug__ or a.record and (not a.cache or RECEIPT.exists()):
        p.error("Check with assertions enabled, and record once from the original archives.")
    replay(a.cache,a.record)
