"""§51. Repeat the application calls for non-CC passages. Offline validation is the default."""
import argparse
import gzip
import json
from pathlib import Path
from intro_inputs import FILE, HERE, saved, request
from whole_input import LOCAL, enc, sha
from whole_scores import run, verified

def file(k):
    assert k in LOCAL
    return HERE/f"intro-{k}.jsonl.gz"

def manifest(k):
    return dict(schema="paper-lens-intro-classifier/1",name=k,
                files={f.name:sha(f.read_bytes()) for f in [HERE/"intro_scores.py",FILE]})

def read(k,h):
    meta,body=gzip.decompress(file(k).read_bytes()).split(b"\n",1)
    assert json.loads(meta)==manifest(k)
    return verified(k,h,body)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run",choices=LOCAL+("both",))
    p.add_argument("--cache",type=Path)
    p.add_argument("--record",action="store_true")
    a=p.parse_args()
    names=LOCAL if not a.run or a.run=="both" else (a.run,)
    if not __debug__ or a.run and not a.cache or a.record and (not a.run or any(file(k).exists() for k in names)):
        p.error("Use assertions. Recheck original inputs before inference. Keep all existing score records.")
    requests=request(a.cache) if a.cache else None
    h=saved()
    for k in names:
        if a.run:
            print("Requesting local classification for",k,len(requests),"fields.",flush=True)
            body=run(k,requests)
            desc,rows=verified(k,h,body)
            if a.record:
                with file(k).open("xb") as f:
                    f.write(gzip.compress(enc(manifest(k))+body,mtime=0))
                assert (desc,rows)==read(k,h)
            else:
                _,prior=read(k,h)
                changed=sum(r["rows"]!=t["rows"] for r,t in zip(rows,prior,strict=True) if r is not None)
                print(k,changed,"fields with different readings.")
        meta,scores=read(k,h)
        print(k,len(h),"fields.",sum(len(v["rows"]) for v in scores if v),"positions.",
              sum(x["clipped"] for v in scores if v for x in v["rows"]),"clipped.",
              round(meta["scoreSeconds"],2),"seconds.",flush=True)

if __name__=="__main__":
    main()
