"""Separate old scores, input text, reference changes and numerical batch effects at the first window."""
import argparse
from collections import Counter
import json
import numpy as np

from whole_input import HERE, LOCAL, BUDGETS, load, sha
from whole_leads import describe, verified, MANIFEST, ledger
from whole_replay import index, paired, bounds
from whole_analysis import TABLE, populate, fixed_groups, LIMITS, change, ident

OUTPUT=HERE/"whole-switch.json"
STEPS=("archiveToSolo","cutoffOnly","changedInput","rebatch")
KINDS=("same","trailing","other","length")

def transition(items):
    assert len(items)>0
    decisions=[r["decisions"] for r in items]
    cols=list(zip(*decisions,strict=True))
    swings=[sum(a!=b for a,b in zip(v,v[1:])) for v in decisions]
    breadth=Counter(swings)
    bounded=dict(n=len(items),above=[sum(v) for v in cols],
                 pathCounts=[breadth[i] for i in range(5)],transitions={})
    for i,name in enumerate(STEPS):
        value=change(cols[i],cols[i+1])
        delta=[abs(r["values"][i+1]-r["values"][i]) for r in items]
        value.update(changedRaw=sum(v!=0 for v in delta),
                     medianDelta=float(np.median(delta)),maxDelta=max(delta),
                     changedCut=sum(r["limits"][i+1]!=r["limits"][i] for r in items))
        if name=="cutoffOnly":
            assert not value["changedRaw"]
        else:
            assert not value["changedCut"]
        bounded["transitions"][name]=value
    bounded["endpoints"]=change(cols[0],cols[-1])
    assert sum(t["added"]+t["lost"] for t in bounded["transitions"].values())==sum(swings)
    assert sum(swings[i]%2 for i in range(len(items)))==sum(bounded["endpoints"][s] for s in ("added","lost"))
    return bounded

def trial(d,tag,single,k,j):
    old=d["old"]
    r=d["blocks"][0]
    assert d["strict"] and r["hash"]==tag["new"] and tag["old"]==old["hash"]
    role=d["section"]+("0" if d["section"]=="abstract" else "120")
    s=single[k]
    a=old[k]
    z=d["lead"][k]
    before=s[tag["old"]]
    after=s[tag["new"]]
    if before["clipped"] or after["clipped"]:
        return None
    b=before["margin"]
    c=after["margin"]
    p=BUDGETS[j]
    oldCut=LIMITS[role,p][k]
    newCut=bounds(r["ref"],r["role"],k,p)
    values=[a,b,b,c,z]
    limits=[oldCut,oldCut,newCut,newCut,newCut]
    bits=tuple(v>t for v,t in zip(values,limits,strict=True))
    assert bits[-1]==d["score"][k][j]["codes"][0]
    if tag["change"]=="same":
        assert (b,oldCut)==(c,newCut)
    if tag["change"] in ("trailing","other"):
        assert newCut==oldCut
    return dict(values=values,decisions=bits,limits=limits,change=tag["change"])

def report():
    tags,keys=describe()
    solo={};details={}
    for k in LOCAL:
        h,solo[k]=verified(k,keys)
        details[k]=dict(elapsed=h["elapsed"],setup=h["setup"],
                        clipped=sum(v["clipped"] for v in solo[k].values()))
    base=load(TABLE)
    h,scores,_=index()
    native=paired(h,scores)
    by=populate(h,scores,native,fixed_groups())
    for item in tags:
        h[item["i"]]["contrast"]=item
    result=dict(schema="paper-lens-whole-switch/1", distinctInputs=len(keys),devices=details,
         paths={p.name:sha(p.read_bytes()) for p in [TABLE,MANIFEST,HERE/"whole_switch.py",*[ledger(k) for k in LOCAL]]},
         pairs=len(tags)//2, movement=dict(Counter(x["change"] for x in tags)),
         stages=["archived","soloOld","soloOldNewCutoff","soloNew","inSection"],panels={})
    for key,ref in base["panels"].items():
        section,target=key.split("-")
        main=[row for row in by[section] if (target=="all" or row[0]["domain"]=="quant-ph")
              and row[0]["old"] is not None and all(d["strict"] for d in row)]
        assert len(main)==ref["matched"] and ident(sorted(a["paper"] for a,b in main))==ref["pairedHash"]
        sub=[row for row in main if all(not solo[k][d["contrast"][v]]["clipped"]
             for d in row for k in LOCAL for v in ("old","new"))]
        panel=result["panels"][key]=dict(n=len(sub),skipped=len(main)-len(sub))
        for j,p in enumerate(BUDGETS):
            tests=panel[p]={}
            for k in LOCAL:
                test=tests[k]={}
                for i,arm in enumerate(("ref","edit")):
                    examples=[trial(row[i],row[i]["contrast"],solo,k,j) for row in sub]
                    assert all(examples)
                    arms=test[arm]={"total":transition(examples)}
                    if len(main)==len(sub):
                        assert arms["total"]["endpoints"]==ref[p][k]["fixedToFirst"][arm]
                    for kind in KINDS:
                        chosen=[v for v in examples if v["change"]==kind]
                        if chosen:
                            arms[kind]=transition(chosen)
                    assert sum(v["n"] for name,v in arms.items() if name!="total")==len(examples)
    return result

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    a=parser.parse_args()
    if not __debug__ or a.record and OUTPUT.exists():
        parser.error("Keep original results and assertions.")
    values=report()
    if a.record:
        with OUTPUT.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(values,indent=2,allow_nan=False)+"\n")
    assert values==load(OUTPUT)
    print("Verified the five consecutive readings.",values["distinctInputs"],"singleton inputs per engine.")
