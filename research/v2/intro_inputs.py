"""§51. Inspect whole research passages from three alternate settings. No inference."""
from collections import Counter
import argparse
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryFile

from whole_input import HERE, ROOT, OUT, INDEX as OLD, enc, funcs, ident_texts, load, sha, stream, retained

FILE=HERE/"intro-inputs.jsonl.gz"
PREP=HERE/"intro-prep.cjs"
SETS={"aig":10821,"idm":2000,"pmc":1379}
ARMS=("original","reworded","mixed")

def descriptor():
    files=[PREP,HERE/"intro_inputs.py",HERE/"papers.py",HERE/"physics.py",OLD,OUT/"paper-views.jsonl.gz",
           OUT/"temporal-index.csv",OUT/"physics-index.csv",OUT/"strict-index.csv"]
    return dict(schema="paper-lens-intro-data/1",methods={**funcs(),**{
        f.relative_to(ROOT).as_posix():sha(f.read_bytes()) for f in files}})

def candidate(cache):
    from strict_eval import table
    from transfer import reference, aig, idm
    from papers import papers
    for r in reference(cache):
        yield r
    cal=list(r for r in papers(cache,True,"verified") if r["part"]=="physics1")
    assert len(cal)==216
    for r in cal:
        yield dict(set="calibration",text=r["text"])
    info=load(OUT/"transfer-input.json")
    skip={tuple(x) for x in info["groupsExcluded"]}
    dropped=set()
    with gzip.open(OUT/"paper-views.jsonl.gz","rb") as f:
        for row in map(json.loads,f):
            if any(row["overlap"].values()):
                dropped.add(row["paper"])
    log={}
    for data in [aig(cache,log),idm(cache,log)]:
        for r in data:
            k,arm,p=r["set"],r["origin"],r["paper"]
            if r["section"]!="introduction":
                continue
            if k=="idm" and (r["edit"] or arm not in ("original","generated")):
                continue
            meta=dict(paper=p,arm=arm,dataset=k,domain=r["domain"],duplicate=r.get("duplicate",False),
                      priorArchive=(k,p) in skip,priorPaper=p in dropped)
            yield dict(meta=meta,text=r["text"])
    assert all(log[k]==info[k] for k in ("aig","idm"))
    series=table("temporal-index.csv")
    earlier=table("physics-index.csv")+table("strict-index.csv")
    for name in ["paper","doi"]:
        def keys(rows):return [r[name].strip().lower() for r in rows if r[name].strip()]
        assert len(keys(series))==len(set(keys(series))) and not set(keys(series)).intersection(keys(earlier))
    for r in papers(cache,True,"temporal",include_early=True):
        yield dict(meta=dict(paper=r["paper"],dataset="pmc",arm="original",domain=r["part"],
                   duplicate=False,priorArchive=False,priorPaper=False),text=r["text"])

def prepare(cache):
    with TemporaryFile() as source,TemporaryFile() as dest:
        for r in candidate(cache):
            source.write((json.dumps(r,ensure_ascii=True,separators=(",",":"))+"\n").encode("ascii"))
        source.seek(0)
        subprocess.run(["node","--max-old-space-size=5120",str(PREP)],cwd=ROOT,check=True,stdin=source,stdout=dest)
        dest.seek(0)
        material=[json.loads(line) for line in dest]
    assert Counter(q["meta"]["dataset"] for q in material)==SETS
    excluded={r["meta"]["paper"] for r in material if any(r["meta"][k] for k in
              ["duplicate","prior","calibration","priorArchive","priorPaper"])}
    query=[]
    for q in material:
        v=q["meta"]
        query.append(dict(spec=dict(**v,excluded=v["paper"] in excluded,section="introduction"),text=q["text"]))
    return query

def validate(h):
    assert Counter(r["dataset"] for r in h)==SETS
    assert all(r["section"]=="introduction" for r in h)
    for dataset in SETS:
        docs=[d for d in h if d["dataset"]==dataset]
        counts=Counter(d["paper"] for d in docs)
        if dataset=="idm":
            previous={r["paper"] for r in retained() if r["section"]=="introduction"}
            assert not previous.intersection(counts)
            assert Counter(d["arm"] for d in docs)=={"original":1000,"generated":1000}
        if dataset=="pmc":
            assert Counter(d["domain"] for d in docs)=={"early":913,"later":466}
        if dataset=="aig":
            for i in range(0,len(docs),3):
                group=docs[i:i+3]
                assert tuple(r["arm"] for r in group)==ARMS
                assert len({(d["paper"],d["domain"],d["excluded"]) for d in group})==1
        assert set(counts.values())==({3} if dataset=="aig" else {1})
    omitted={r["paper"] for r in h if any(r[k] for k in
             ["duplicate","prior","calibration","priorArchive","priorPaper"])}
    assert len({r["paper"] for r in h})==6986
    for d in h:
        assert d["excluded"]==(d["paper"] in omitted)
        assert d["count"]==sum(b["eligible"] for b in d["blocks"])
        assert len(d["fingerprint"])==len(d["digest"])==64
        a=d["align"]
        if a["status"]=="located":
            assert d["tokens"]==a["words"]
        elif a["status"]!="direct":
            assert not d["tokens"] and not d["count"]
        for j,b in enumerate(d["blocks"]):
            assert b["id"]==j and b["first"]+b["n"]<=d["tokens"]
            assert 0<=b["start"]<b["end"]<=d["characters"]
    return h

def saved():
    head,*rows=map(json.loads,gzip.decompress(FILE.read_bytes()).splitlines())
    assert head==descriptor()
    return validate(rows)

def request(cache,record=False):
    query=prepare(cache)
    results=stream(query)
    docs=validate([r["report"] for r in results])
    for d,r,q in zip(docs,results,query,strict=True):
        assert all(d[k]==v for k,v in q["spec"].items())
        assert d["digest"]==sha(q["text"].encode())
        assert d["fingerprint"]==ident_texts(r["texts"])
        assert [b["hash"] for b in d["blocks"] if b["eligible"]]==[sha(t.encode()) for t in r["texts"]]
    if record:
        with FILE.open("xb") as f:
            f.write(gzip.compress(enc(descriptor())+b"".join(map(enc,docs)),mtime=0))
    assert docs==saved()
    return results

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path)
    parser.add_argument("--record",action="store_true")
    a=parser.parse_args()
    if not __debug__ or a.record and (not a.cache or FILE.exists()):
        parser.error("Require assertions, original data and no prior output for recording.")
    if a.cache:
        request(a.cache,a.record)
    h=saved()
    for k in SETS:
        group=[r for r in h if r["dataset"]==k]
        print(k,len(group),Counter(r["align"]["status"] for r in group),
              sum(x["count"] for x in group),"inputs.",len({d["paper"] for d in group if d["excluded"]}),"excluded groups.")
