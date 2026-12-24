"""§51. Verify section decisions and readouts before a change of domain."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from intro_inputs import FILE, HERE, SETS, ARMS, prepare, saved
from intro_scores import file, read
from whole_input import ROOT, BUDGETS, LOCAL, enc, load, sha, stream
from whole_analysis import ident, change, wilson
from whole_replay import ALGORITHMS, paired
from whole_order import PROGRAM, doc_value
from whole_fixed import review

SUMMARY=HERE/"intro-summary.json"
SPACE=("early","later")
ASTRO="Astrophysics and Astronomy"
LABELS=("original","generated")

def checked_reports(h,s,cache=None):
    if cache:
        raw=prepare(cache)
        query=(dict(**row,scores=source) for row,source in zip(raw,s,strict=True))
    else:
        query=(dict(report=d,scores=v) for d,v in zip(h,s,strict=True))
    actual=stream(query)
    if cache:
        assert [r["report"] for r in actual]==h
    v=[r["both"] for r in actual]
    assert v==paired(h,s)
    return v

def eligible(d,s,native):
    # Expose every skip reason. Require identical checkable positions for all components.
    flags={"quick":d["quick"],**native}
    d["score"]=flags
    d["clipped"]={k:sum(v["clipped"] for v in s[k]["rows"]) if s[k] else 0 for k in LOCAL}
    if d["align"]["status"] not in ("direct","located"):
        return d["align"]["status"]
    if not d["count"]:
        return "empty"
    fields=set()
    for k in ALGORITHMS:
        a,b=flags[k]
        pos=lambda x:tuple(j for j,v in enumerate(x["codes"]) if v is not None)
        assert pos(a)==pos(b)
        fields.add(pos(a))
    if len(fields)!=1:
        return "differentWindows"
    d["usable"]=u=next(iter(fields))
    if not u or u[0]!=0:
        return "noOpening"
    if not all(d["blocks"][j]["kind"]=="introduction" for j in u):
        return "differentRole"
    assert all(r["checked"]==flags["quick"][0]["checked"] for v in flags.values() for r in v)
    if not all(r["intro"]["above"] is not None for v in flags.values() for r in v):
        return "noGroupThreshold"
    d["strict"]=d["grouped"]=True
    d["ordered"]=doc_value(d,s)
    return "ok"

def rebuild(cache=None):
    h=saved()
    values={k:read(k,h) for k in LOCAL}
    scores=[{k:values[k][1][i] for k in LOCAL} for i in range(len(h))]
    native=checked_reports(h,scores,cache)
    requests,expected=[],[]
    for d,s,r in zip(h,scores,native,strict=True):
        d["status"]=eligible(d,s,r)
        if d["status"]=="ok":
            requests.append(enc(dict(section=d["section"],count=d["count"],blocks=d["blocks"],scores=s)))
            expected.append(d["ordered"])
    js=subprocess.run(["node",str(PROGRAM)],input=b"".join(requests),stdout=subprocess.PIPE,cwd=ROOT,check=True)
    assert [json.loads(line) for line in js.stdout.splitlines()]==expected
    info=dict(applicationDigest=sha(b"".join(map(enc,native))),groupDigest=sha(js.stdout),common=len(expected),
              devices={k:dict(**v[0]["config"],setup=v[0]["setup"],seconds=v[0]["scoreSeconds"]) for k,v in values.items()})
    return h,info

def group_shapes(h):
    triples=[d for d in h if d["dataset"]=="aig"]
    triple=list(zip(triples[::3],triples[1::3],triples[2::3],strict=True))
    control={name:[d for d in h if d["dataset"]=="pmc" and d["domain"]==name] for name in SPACE}
    independent={a:[d for d in h if d["dataset"]=="idm" and d["arm"]==a] for a in LABELS}
    assert len(triple)==3607 and all(tuple(d["arm"] for d in ts)==ARMS for ts in triple)
    return triple,control,independent

def select(h):
    triple,control,independent=group_shapes(h)
    groups={}
    def ok(d,all=False):
        return d["status"]=="ok" and (all or not d["excluded"])
    def add(name,items,paired=False):
        assert len(items)>0 and all(items.values())
        ids=[tuple(d["paper"] for d in v) for v in items.values()]
        assert all(len(set(s))==len(s) for s in ids)
        if paired:
            assert len(set(ids))==1
        elif len(ids)>1:
            assert len(set.union(*(set(t) for t in ids)))==sum(map(len,ids))
        assert name not in groups
        groups[name]=dict(paired=paired,items=items)
    def together(rows,arms=ARMS,unscreened=False):
        chosen=[r for r in rows if all(ok(r[ARMS.index(arm)],unscreened) for arm in arms)]
        return {arm:[v[ARMS.index(arm)] for v in chosen] for arm in arms}
    add("aig-unclean",together(triple,unscreened=True),True)
    main=[r for r in triple if all(ok(d) for d in r)]
    add("aig",together(main),True)
    add("aig-equal",together([r for r in main if len({len(d["usable"]) for d in r})==1]),True)
    for arm in ARMS[1:]:
        add("aig-only-"+arm,together(triple,("original",arm)),True)
    for domain in sorted({r[0]["domain"] for r in triple}):
        add("field/"+domain,together([r for r in main if r[0]["domain"]==domain]),True)
    assert len([k for k in groups if k.startswith("field/")])==11
    assert sum(len(r["items"]["original"]) for k,r in groups.items() if k.startswith("field/"))==len(main)
    for tag,data in control.items():
        for suffix in ("","-unclean"):
            add("pmc-"+tag+suffix,{"original":[r for r in data if ok(r,bool(suffix))]})
    for suffix in ("","-unclean"):
        add("idm"+suffix,{k:[r for r in col if ok(r,bool(suffix))] for k,col in independent.items()})
    return groups

def availability(h):
    out={}
    for d in h:
        key=d["dataset"]+"-"+(d["domain"] if d["dataset"]=="pmc" else d["arm"])
        g=out.setdefault(key,dict(offered=0,excluded=0,comparable=0,usable=0,reasons=Counter(),
               overlap=Counter(),requests=0,windows=0,words=0,clipped=Counter()))
        g["offered"]+=1
        g["excluded"]+=d["excluded"]
        g["reasons"][d["status"]]+=1
        g["comparable"]+=d["status"]=="ok"
        g["usable"]+=d["status"]=="ok" and not d["excluded"]
        g["clipped"].update(d["clipped"])
        g["overlap"].update({k:int(d[k]) for k in ("duplicate","priorArchive","priorPaper","prior","calibration")})
        g["words"]+=d["tokens"]
        g["windows"]+=d["count"]
        g["requests"]+=bool(d["count"])
    assert sum(t["offered"] for t in out.values())==sum(SETS.values())
    return out

def describe(docs):
    methods=review(docs)
    total=sum(d["tokens"] for d in docs)
    checked=sum(d["score"]["quick"][0]["checked"] for d in docs)
    windows=sum(len(d["usable"]) for d in docs)
    for k in ALGORITHMS:
        for j,p in enumerate(BUDGETS):
            hits=[d["score"][k][j]["above"] for d in docs]
            m=methods[k][p]
            assert m["fraction"]["above"][0]<=sum(x>0 for x in hits)
            baseline=[d["score"][k][j]["intro"]["above"] for d in docs]
            assert sum(baseline)==m["fraction"]["above"][0]
            present=[v>0 for v in hits]
            m["any"]=dict(above=wilson(sum(present),len(docs)),vsCoverage=change(baseline,present),
                          alerts=sum(hits),perK=1000*sum(hits)/checked)
    return dict(n=len(docs),paperIDs=ident([r["paper"] for r in docs]),words=total,checked=checked,
                windows=windows,methods=methods)

def summarize(h,details):
    names=[FILE,HERE/"intro_review.py",HERE/"intro_scores.py",HERE/"whole_replay.py",HERE/"whole_order.py",
           HERE/"whole_fixed.py",PROGRAM,HERE/"results"/"paper-summary.json",*[file(k) for k in LOCAL]]
    groups=select(h)
    a=dict(schema="paper-lens-intro-review/1",files={f.name:sha(f.read_bytes()) for f in names},
           **details,flow=availability(h),panels={})
    for name,s in groups.items():
        a["panels"][name]=dict(paired=s["paired"],arms={k:describe(v) for k,v in s["items"].items()})
    return a


def guarded(cache=None,record=False):
    data,meta=rebuild(cache)
    value=summarize(data,meta)
    if record:
        if not cache:
            raise ValueError("First run requires original files and a full parse.")
        with SUMMARY.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(value,allow_nan=False,indent=2)+"\n")
    if value!=load(SUMMARY):
        raise ValueError("Source readings differ from retained results.")
    return data,value

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path)
    parser.add_argument("--record",action="store_true")
    a=parser.parse_args()
    if not __debug__ or a.record and (SUMMARY.exists() or not a.cache):
        parser.error("Keep assertions, original files for the first replay and all prior results.")
    h,v=guarded(a.cache,a.record)
    print("Verified",len(h),"fields,",v["common"],"comparable sections.",sha(SUMMARY.read_bytes()))
