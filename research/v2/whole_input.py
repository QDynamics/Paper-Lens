"""§50. Recreate a paste of individual raw sections. Persist no source or model inputs."""
import argparse
from hashlib import sha256
from pathlib import Path
import gzip
import json
import math
import subprocess
import sys

from second_read import HERE, ROOT, OUT, BUDGETS, LOCAL, ident, load

PROGRAM = HERE/"whole-input.cjs"
INDEX = HERE/"whole-input.jsonl.gz"
SCHEMA = "paper-lens-whole/1"
GROUPS = ("introduction","abstract")
ARMS = ("original","reworded")

def sha(data):
    return sha256(data).hexdigest()

def enc(row):
    return (json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n").encode()

def funcs():
    paths = [HERE/"transfer.py", HERE/"whole_input.py", PROGRAM, HERE/"second-scope.json",
             HERE/"second_read.py", OUT/"transfer-input.json", OUT/"transfer-scores.jsonl.gz",
             *sorted((ROOT/"lib").rglob("*.json")), *sorted((ROOT/"lib").rglob("*.js"))]
    return {s.relative_to(ROOT).as_posix():sha(s.read_bytes()) for s in paths}

def stream(query):
    # ensure_ascii prevents embedded line-separator characters splitting a source field.
    raw=b"".join((json.dumps(q,ensure_ascii=True,separators=(",",":"))+"\n").encode("ascii") for q in query)
    proc=subprocess.run(["node",str(PROGRAM)],input=raw,stdout=subprocess.PIPE,cwd=ROOT,check=True)
    return [json.loads(line) for line in proc.stdout.splitlines()]

def spec(directory):
    from transfer import idm
    groups={}
    log={}
    for r in idm(directory,log):
        if not r["edit"] or r["section"] not in GROUPS or r["origin"] not in ARMS:
            continue
        k=(r["section"],r["paper"])
        group=groups.setdefault(k,{})
        assert r["origin"] not in group
        group[r["origin"]]=r
    lib=load(OUT/"transfer-input.json")
    assert log["idm"]==lib["idm"]
    excluded={b for a,b in lib["groupsExcluded"] if a=="idm"}
    for section in GROUPS:
        for role,k in sorted(groups):
            if role!=section:
                continue
            rows=groups[role,k]
            assert set(rows)==set(ARMS) and len({r["domain"] for r in rows.values()})==1
            for arm in ARMS:
                r=rows[arm]
                yield dict(spec=dict(paper=k,section=section,domain=r["domain"],arm=arm,
                               excluded=k in excluded,originalDigest=sha(r["text"].encode())), text=r["text"])

def encoded(rows):
    yield enc(dict(schema=SCHEMA,files=funcs()))
    for r in rows:
        yield enc(r)

def check(reports):
    groups=load(HERE/"second-scope.json")["panels"]
    excluded={b for a,b in load(OUT/"transfer-input.json")["groupsExcluded"] if a=="idm"}
    assert len(reports)==8000
    for section in GROUPS:
        for quant in (True,False):
            key="idm-"+("quant" if quant else "edit")+"-"+section+("0" if section=="abstract" else "120")
            ids=[]
            for a,b in zip(reports[::2],reports[1::2],strict=True):
                assert (a["arm"],b["arm"])==ARMS
                assert all(a[k]==b[k] for k in ("paper","section","excluded","domain"))
                assert a["excluded"]==(a["paper"] in excluded)
                if a["section"]==section and (not quant or a["domain"]=="quant-ph"):
                    ids.append(a["paper"])
            assert len(set(ids))==len(ids)==groups[key]["initial"] and ident(sorted(ids))==groups[key]["initialIDs"]
    for r in reports:
        assert all(len(r[k])==64 for k in ("originalDigest","digest","fingerprint"))
        assert r["count"]==sum(b["eligible"] for b in r["blocks"])
        assert r["domain"] in ("quant-ph","other") and r["section"] in GROUPS
        pos=last=0
        for i,b in enumerate(r["blocks"]):
            assert 0<=last<=b["start"]<b["end"]<=r["characters"]
            assert b["id"]==i and pos<=b["first"]<b["first"]+b["n"]<=r["tokens"]
            pos=b["first"]+b["n"]
            last=b["end"]
            assert len(b["hash"])==64 and (math.isfinite(b["raw"]) if b["eligible"] else b["raw"] is None)
        for measure in r["quick"]:
            assert len(measure["codes"])==len(r["blocks"])
            assert measure["checked"]<=r["tokens"] and measure["above"]==measure["codes"].count(1)
    return reports

def retained():
    header,*reports=map(json.loads,gzip.decompress(INDEX.read_bytes()).splitlines())
    assert header==dict(schema=SCHEMA,files=funcs())
    return check(reports)

def request(cache,scores=None,record=False):
    inputs=list(spec(cache))
    assert len(inputs)==8000
    if scores is not None:
        for q,v in zip(inputs,scores,strict=True):
            q["scores"]=v
    out=stream(inputs)
    reports=check([x["report"] for x in out])
    for r,q,x in zip(reports,inputs,out,strict=True):
        assert all(r[k]==v for k,v in q["spec"].items())
        text=q["text"].removeprefix("\ufeff").replace("\r\n","\n").replace("\r","\n")
        assert sha(text.encode())==r["digest"] and len(text.encode("utf-16-le"))==r["characters"]*2
        if scores is None:
            assert ident_texts(x["texts"])==r["fingerprint"]
            assert [b["hash"] for b in r["blocks"] if b["eligible"]]==[sha(s.encode()) for s in x["texts"]]
    if record:
        with INDEX.open("xb") as f:
            f.write(gzip.compress(b"".join(encoded(reports)),mtime=0))
    assert retained()==reports
    return out

def ident_texts(texts):
    return sha(json.dumps(texts,ensure_ascii=False,separators=(",",":")).encode())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path)
    p.add_argument("--record",action="store_true")
    args=p.parse_args()
    if not __debug__ or args.record and (not args.cache or INDEX.exists()):
        p.error("Use assertions. Supply the archive and a fresh output for initial recording.")
    if args.cache:
        request(args.cache,record=args.record)
    v=retained()
    print("Checked",len(v),"source fields and",sum(r["count"] for r in v),"local inputs.",
          "Empty requests",sum(not r["count"] for r in v),sha(INDEX.read_bytes()))
