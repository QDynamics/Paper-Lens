"""Run exactly the archived #1 JS on the normalized texts for §§50-51. Store no prose."""
import argparse
import gzip
import json
import math
from pathlib import Path
import subprocess

from intro_inputs import FILE, prepare, saved
from whole_input import HERE, INDEX, enc, load, retained, sha, spec
from replay import JS, COMMIT

LEDGER=HERE/"version-scans.jsonl.gz"
FOLDER=HERE/"baseline"

def header():
    pinned=load(FOLDER/"files.json")
    assert len(pinned)==6
    assert all(sha((FOLDER/"lib"/k).read_bytes())==v for k,v in pinned.items())
    deps=[FILE,INDEX,HERE/"version-plan.md",HERE/"version_scans.py",HERE/"replay.py",FOLDER/"files.json"]
    return dict(schema="paper-lens-past-section/1",commit=COMMIT,js=sha(JS.encode()),
                files={f.name:sha(f.read_bytes()) for f in deps})

def validate(r,d):
    assert len(r)==6 and r[0]==d["digest"]
    n,m,c,percent,rank=r[1:]
    assert type(n) is int and type(c) is int and 0<=m<=n and 0<=c<=n
    if n:
        assert c>0 and percent==100*m/n and math.isfinite(rank)
    else:
        assert (m,c,percent,rank)==(0,0,None,None)

def gather():
    hdr,*rows=map(json.loads,gzip.decompress(LEDGER.read_bytes()).splitlines())
    assert header()==hdr
    first=retained()
    later=saved()
    for d,r in zip(first+later,rows,strict=True):
        validate(r,d)
    assert len(rows)==22200
    return rows

def commands(cache):
    # Both helpers prepare the source fields used in the application, before masking.
    for ref,material in ((retained(),spec(cache)),(saved(),prepare(cache))):
        for d,q in zip(ref,material,strict=True):
            source=q["text"].removeprefix("\ufeff").replace("\r\n","\n").replace("\r","\n")
            assert all(d[key]==q["spec"][key] for key in ("paper","section","arm","domain","excluded"))
            assert sha(source.encode())==d["digest"]
            yield d,source

def execute(cache,record):
    meta=header()
    queries=list(commands(cache))
    print("Source matches for",len(queries),"texts.",flush=True)
    complete=[]
    for pos in range(0,len(queries),3000):
        chunk=queries[pos:pos+3000]
        data="".join(json.dumps(s,ensure_ascii=True)+"\n" for d,s in chunk).encode()
        result=subprocess.run(["node","-e",JS],cwd=FOLDER,input=data,stdout=subprocess.PIPE,check=True)
        for (d,_),row in zip(chunk,map(json.loads,result.stdout.splitlines()),strict=True):
            item=[d["digest"],*row]
            validate(item,d)
            complete.append(item)
        print("Archived detector reviewed",len(complete),"fields.",flush=True)
    if record:
        with LEDGER.open("xb") as f:
            f.write(gzip.compress(enc(meta)+b"".join(map(enc,complete)),mtime=0))
    assert complete==gather()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path)
    p.add_argument("--record",action="store_true")
    a=p.parse_args()
    if not __debug__ or a.record and (not a.cache or LEDGER.exists()):
        p.error("Enable assertions and retain the frozen ledger. Provide raw inputs for the first scan.")
    if a.cache:
        execute(a.cache,a.record)
    values=gather()
    print("Verified",len(values),"source fingerprints and stored baseline measurements.",
          "Unavailable",sum(not v[1] for v in values),sha(LEDGER.read_bytes()))
