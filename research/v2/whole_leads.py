"""§50. Hold batching fixed when looking at changed opening text. No mutation of archived inputs."""
import argparse
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import sys
import time

from whole_input import HERE, INDEX, ROOT, OUT, ARMS, LOCAL, enc, load, request, retained, sha
from whole_scores import environment, plan, OFFSETS
from whole_analysis import fixed_groups

MANIFEST=HERE/"whole-leads.jsonl.gz"
PUNCTUATION=".!?,”’\"')]"

def ledger(k):
    return HERE/f"whole-solo-{k}.jsonl.gz"

def sources():
    paths=[HERE/"whole_leads.py",INDEX,OUT/"transfer-scores.jsonl.gz",
           HERE/"transfer.cjs",ROOT/"lib/signals.js"]
    return {p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in paths}

def target(rows):
    old=fixed_groups()
    for i,d in enumerate(rows):
        pair=old[d["section"]].get(d["paper"])
        if pair:
            r=pair[ARMS.index(d["arm"])]
            assert r["paper"]==d["paper"] and r["origin"]==d["arm"]
            first=d["blocks"][0] if d["blocks"] else None
            linked=first is not None and first["eligible"] and first["kind"]==d["section"] and all(
                   m["codes"][0] is not None for m in d["quick"])
            yield i,r,first if linked else None

def category(a,b,old,new):
    if not new:
        return "unavailable"
    if a==b:
        assert old["n"]==new["n"]
        return "same"
    if old["n"]!=new["n"]:
        return "length"
    if a.rstrip(PUNCTUATION)==b.rstrip(PUNCTUATION):
        return "trailing"
    return "other"

def extract(cache):
    entries=request(cache)
    rows=[item["report"] for item in entries]
    material={}
    with (cache/"transfer"/"windows.jsonl").open("rb") as f:
        for line in f:
            x=json.loads(line)
            if x["set"]!="idm" or x["size"] not in (0,120) or not x["edit"] or x["origin"] not in ARMS:
                continue
            if x["section"] not in ("abstract","introduction"):
                continue
            assert x["id"] not in material
            material[x["id"]]=x["text"]
    cases=[]
    corpus={}
    for i,r,first in target(rows):
        a=material[r["id"]]
        b=entries[i]["texts"][0] if first else None
        assert sha(a.encode())==r["hash"]
        if first:
            assert sha(b.encode())==first["hash"]
        cases.append(dict(i=i,old=r["hash"],new=first["hash"] if first else None,
                          change=category(a,b,r,first)))
        for snippet in [a,b]:
            if snippet:
                key=sha(snippet.encode())
                assert corpus.setdefault(key,snippet)==snippet
    return cases,corpus

def describe():
    header,*rows=map(json.loads,gzip.decompress(MANIFEST.read_bytes()).splitlines())
    assert header==dict(schema="paper-lens-source-contrast/1",files=sources())
    order={}
    for item,(i,r,first) in zip(rows,target(retained()),strict=True):
        assert item["i"]==i and item["old"]==r["hash"]
        assert set(item)=={"i","old","new","change"}
        assert item["new"]==(first["hash"] if first else None)
        if not first:
            assert item["change"]=="unavailable"
        elif r["hash"]==first["hash"]:
            assert item["change"]=="same"
        elif r["n"]!=first["n"]:
            assert item["change"]=="length"
        else:
            assert item["change"] in ("trailing","other")
        for key in (item["old"],item["new"]):
            if key:
                order[key]=True
    assert len(rows)==7160
    return rows,list(order)

def prepare(cache,record=False):
    cases,texts=extract(cache)
    if record:
        values=[dict(schema="paper-lens-source-contrast/1",files=sources()),*cases]
        with MANIFEST.open("xb") as f:
            f.write(gzip.compress(b"".join(map(enc,values)),mtime=0))
    existing,keys=describe()
    assert existing==cases and keys==list(texts)
    return texts

def expected(k):
    return dict(schema="paper-lens-singleton/1",method=plan(k),inputs=sha(MANIFEST.read_bytes()),
                files=sources())

def measure(k,texts):
    sys.path.insert(0,str(ROOT/"scripts"))
    from classify import Session, fingerprint
    session=Session(k)
    det=session.det
    assert environment(k)==dict(component=k,device=det.device,revision=det.revision,
                                   precision=det.precision,torch=det.torch.__version__)
    payload=[]
    start=time.perf_counter()
    for i,(key,value) in enumerate(texts.items(),1):
        session.cache.clear()
        result=session.check([value])
        assert result["evaluated"]==1 and result["fingerprint"]==fingerprint([value])
        row,=result["rows"]
        payload.append(enc(dict(hash=key,**row)))
        if i%1000==0:
            print(k,"single requests",i,round(time.perf_counter()-start,2),"s",flush=True)
    return enc(dict(**expected(k),elapsed=time.perf_counter()-start,setup=session.setup))+b"".join(payload)

def verified(k,keys,data=None):
    if data is None:
        data=gzip.decompress(ledger(k).read_bytes())
    head,*rows=map(json.loads,data.splitlines())
    spec=expected(k)
    assert {name:head[name] for name in spec}==spec
    assert 0<head["elapsed"]<math.inf and head["setup"]>0
    scores={}
    for key,r in zip(keys,rows,strict=True):
        assert set(r)=={"hash","margin","raw","clipped"} and r["hash"]==key
        assert type(r["clipped"]) is bool and all(math.isfinite(v) for v in r["raw"])
        assert abs(max(a-b for a,b in zip(r["raw"],OFFSETS[k],strict=True))-r["margin"])<1e-8
        scores[key]=r
    assert len(scores)==len(keys)
    return head,scores

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path)
    parser.add_argument("--run",choices=LOCAL)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    if not __debug__ or (args.run or args.record) and not args.cache:
        parser.error("Require original inputs for initial recording and for local inference.")
    if args.record and (ledger(args.run) if args.run else MANIFEST).exists():
        parser.error("Keep the recorded files. An unrecorded trial can compare new values.")
    texts=prepare(args.cache,args.record and not args.run) if args.cache else None
    meta,keys=describe()
    print("Verified linked inputs.",dict(Counter(r["change"] for r in meta)),len(keys),flush=True)
    if args.run:
        k=args.run
        data=measure(k,texts)
        _,new=verified(k,keys,data)
        if args.record:
            with ledger(k).open("xb") as f:
                f.write(gzip.compress(data,mtime=0))
        if ledger(k).exists():
            _,ref=verified(k,keys)
            print("Numerical changes vs stored",k,sum(new[key]!=ref[key] for key in keys))
    elif not args.record:
        for k in LOCAL:
            _,s=verified(k,keys)
            print(k,len(s),"scores. Clipped",sum(r["clipped"] for r in s.values()))

if __name__=="__main__":
    main()
