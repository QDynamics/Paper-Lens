"""Recover the full pre-length denominators from the frozen transfer archives. No calls to a model."""
from collections import defaultdict
from pathlib import Path
import argparse
import gzip
import json
from second_read import HERE, OUT, TAGS, ident, load
from transfer import idm, aig

DEST = HERE / "second-scope.json"

def initial(directory):
    log = {}
    docs = {}
    for r in idm(directory,log):
        if r["origin"] != "reworded":
            continue
        key = (r["domain"],r["part"])
        assert docs.setdefault(r["paper"],key) == key
    records = {}
    for r in aig(directory,log):
        assert records.setdefault(r["paper"],r["domain"]) == r["domain"]
    inputs = load(OUT / "transfer-input.json")
    assert log == {k:inputs[k] for k in ("idm","aig")}
    assert len(docs)==4000 and len(records)==inputs["aig"]["groups"]
    return docs, records

def scope(directory):
    docs,records = initial(directory)
    by = defaultdict(dict)
    represented = set()
    with gzip.open(OUT / "transfer-scores.jsonl.gz","rt",encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            src,k = r["set"],r["paper"]
            if src == "idm" and r["origin"] in ("original","reworded"):
                assert docs[k] == (r["domain"], r["part"])
                assert r["edit"] == (r["section"] in r["part"])
                represented.add(k)
            elif src == "aig":
                assert records[k] == r["domain"]
            else:
                continue
            arm = by[src,r["section"]+str(r["size"]),r["origin"]]
            assert k not in arm
            arm[k] = r
    counts = {}
    for name in TAGS:
        if name.startswith("matched-"):
            continue
        src,kind,role = name.split("-")
        if src=="idm":
            section = "abstract" if role=="abstract0" else "introduction"
            first = {k for k,(domain,part) in docs.items() if section in part
                     and (kind!="quant" or domain=="quant-ph")}
            arms = ("original","reworded")
        else:
            first = set(records)
            arms = ("original","reworded","mixed")
        sets = [by[src,role,label] for label in arms]
        length = first.intersection(*sets)
        clean = {k for k in length if all(arm[k]["clean"] for arm in sets)}
        eligible = {k for k in clean if all(arm[k]["complete"] for arm in sets)}
        assert len(eligible)==load(OUT/"transfer.json")["screened"][name]["h"]
        counts[name] = dict(initial=len(first),lengthExcluded=len(first-length),
                   duplicateOrOverlapExcluded=len(length-clean),clippedExcluded=len(clean-eligible),
                   paired=len(eligible),initialIDs=ident(sorted(first)),pairedIDs=ident(sorted(eligible)))
    return dict(sourceIDM=len(docs), withAnySavedExcerpt=len(represented),
        missingAllExcerptsByDomain={d:sum(docs[k][0]==d for k in docs.keys()-represented)
                                  for d in ("quant-ph","other")},
        order=["required lengths","duplicate or overlap","clipped"],panels=counts)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache",type=Path)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    if not __debug__:
        parser.error("Disable optimization to run the checks.")
    data=scope(args.cache)
    if args.record:
        with DEST.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(data,indent=2)+"\n")
    assert load(DEST)==data
    print("Recovered archived denominators from both sources.",data["withAnySavedExcerpt"],"of",
          data["sourceIDM"],"IDMGSP pairs retained at least one saved excerpt.")
