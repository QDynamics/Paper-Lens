"""§50. Run the installed score-only tools one document at a time. Default is offline replay."""
import argparse
import gzip
import json
import math
from pathlib import Path
import sys
import time
from whole_input import HERE, ROOT, LOCAL, INDEX, enc, load, retained, request, sha

OFFSETS = {"desklib":[0],"luca":[9.6875,9.25,9.544375000000002]}
DEVICE = HERE/"length-runtime.json"

def destination(name):
    return HERE/f"whole-{name}.jsonl.gz"

def environment(name):
    v=load(DEVICE)["records"][name]
    return {k:v[k] for k in ("component","device","precision","torch","revision")}

def plan(name):
    keys=[INDEX,HERE/"whole_scores.py",HERE/"whole_input.py",DEVICE,ROOT/"scripts/classifiers.json",
          ROOT/"scripts/classify.py",ROOT/"scripts/fetch_classifiers.py",ROOT/"lib/adapters.js"]
    adapter=next(x for x in load(ROOT/"scripts/classifiers.json") if x["name"]==name)
    env=environment(name)
    assert adapter["sha"]==env["revision"] and name==env["component"]
    return dict(schema="paper-lens-whole-scores/1",config=env,files={
        p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in keys})

def run(name,source):
    sys.path.insert(0,str(ROOT/"scripts"))
    from classify import Session
    runner=Session(name)
    cfg=plan(name)
    det=runner.det
    assert cfg["config"]==dict(component=name,device=det.device,precision=det.precision,
                               revision=det.revision,torch=det.torch.__version__)
    header=dict(**cfg,setup=runner.setup)
    buffer=[]
    total=count=0
    before=time.perf_counter()
    for i,item in enumerate(source):
        r=item["report"]
        texts=item["texts"]
        result=None
        if texts:
            runner.cache.clear()
            start=time.perf_counter()
            result=runner.check(texts)
            total+=time.perf_counter()-start
            assert result["fingerprint"]==r["fingerprint"]
            assert result["evaluated"]==len(set(texts))
            count+=len(texts)
        buffer.append(enc(dict(index=i,score=result)))
        if (i+1)%500==0:
            print(name,"fields",i+1,"windows",count,"score seconds",round(total,2),flush=True)
    header.update(scoreSeconds=total,loopSeconds=time.perf_counter()-before)
    return enc(header)+b"".join(buffer)

def verified(name,entries,data=None):
    if data is None:
        data=gzip.decompress(destination(name).read_bytes())
    h,*lines=map(json.loads,data.splitlines())
    cfg=plan(name)
    assert {k:h[k] for k in cfg}==cfg
    assert h["setup"]>0 and 0<h["scoreSeconds"]<=h["loopSeconds"]<math.inf
    out=[]
    for i,(x,r) in enumerate(zip(lines,entries,strict=True)):
        assert x["index"]==i
        v=x["score"]
        out.append(v)
        if not r["count"]:
            assert v is None
            continue
        assert v["schema"]=="paper-lens-scores/2" and v["engine"]==name
        assert v["fingerprint"]==r["fingerprint"] and len(v["rows"])==r["count"]
        assert v["setup"]==h["setup"] and 0<=v["seconds"]<math.inf
        assert all(v[k]==cfg["config"][k] for k in ("device","precision","revision"))
        keys=[b["hash"] for b in r["blocks"] if b["eligible"]]
        assert v["evaluated"]==len(set(keys))
        seen={}
        for k,y in zip(keys,v["rows"],strict=True):
            assert seen.setdefault(k,y)==y and set(y)=={"raw","margin","clipped"}
            assert type(y["clipped"]) is bool and all(math.isfinite(z) for z in y["raw"])
            assert abs(y["margin"]-max(a-b for a,b in zip(y["raw"],OFFSETS[name],strict=True)))<1e-8
    return h,out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path,help="Rebuild actual requests from the local public data.")
    p.add_argument("--engine",choices=LOCAL)
    p.add_argument("--run",action="store_true",help="Explicitly run the selected installed classifier.")
    p.add_argument("--record",action="store_true",help="Write a new score file. Refuse to overwrite.")
    a=p.parse_args()
    if not __debug__ or a.run and (not a.cache or not a.engine) or a.record and not a.run:
        p.error("Use assertions, and specify cache and engine for new inference.")
    if a.record and destination(a.engine).exists():
        p.error("Keep the original readings. Omit --record to compare a new run with them.")
    entries=retained()
    source=request(a.cache) if a.cache else None
    for name in ([a.engine] if a.engine else LOCAL):
        if a.run:
            data=run(name,source)
            header,results=verified(name,entries,data)
            if a.record:
                with destination(name).open("xb") as f:
                    f.write(gzip.compress(data,mtime=0))
            elif not destination(name).is_file():
                print(name,"dry run without prior data",len(results))
                continue
            _,old=verified(name,entries)
            print(name,"fields with different values",
                  sum(a["rows"]!=b["rows"] for a,b in zip(old,results,strict=True) if a is not None))
        h,items=verified(name,entries)
        print("Verified",name,len(items),"sections,",sum(len(x["rows"]) for x in items if x),"windows,",
              sum(b["clipped"] for x in items if x for b in x["rows"]),"clipped,",round(h["scoreSeconds"],2),"s")
