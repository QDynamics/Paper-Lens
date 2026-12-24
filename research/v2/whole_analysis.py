"""§50. Keep paper pairs intact while comparing the archive, the first window and the entire entry."""
import argparse
from collections import Counter
import json
import numpy as np

from whole_input import HERE, GROUPS, ARMS, LOCAL, BUDGETS, load, sha, stream
from whole_replay import ALGORITHMS, RECEIPT, index, paired, summarize
from second_read import archived, ident, wilson, quick, thresholds

TABLE=HERE/"whole-analysis.json"
DRAWS=3000
SEED=202612240534
ARMS_ABBR=("ref","edit")

def change(a,b):
    """Paired binary outcomes. Use one multinomial draw per whole-pair bootstrap."""
    assert len(a)==len(b)>0
    c=Counter(zip(a,b,strict=True))
    n=len(a)
    lost,gain=c[True,False],c[False,True]
    draws=np.random.default_rng(SEED).multinomial(n,[lost/n,gain/n,(n-lost-gain)/n],size=DRAWS)
    ci=np.quantile((draws[:,1]-draws[:,0])/n,[.025,.975])
    assert sum(a)+gain-lost==sum(b)
    return dict(lost=lost,added=gain,both=c[True,True],neither=c[False,False],
                difference=[(gain-lost)/n,*ci.tolist()])

def decisions(pairs):
    assert pairs and all(type(b) is bool for pair in pairs for b in pair)
    a,b=zip(*pairs,strict=True)
    return dict(ref=wilson(sum(a),len(a)),edit=wilson(sum(b),len(b)),paired=change(a,b))

def compare(a,b):
    assert len(a)==len(b)
    return {name:change([v[i] for v in a],[v[i] for v in b]) for i,name in enumerate(ARMS_ABBR)}

def length_test(rows):
    # Shorter => more likely edited for this prespecified *diagnostic* only.
    # The scores are integer word counts. Histogram-based ranks include 0.5 per tie.
    n=len(rows)
    x,y=np.array([[a["tokens"],b["tokens"]] for a,b in rows],dtype=int).T
    length=max(x.max(),y.max())+1
    def rank(indices):
        left=np.bincount(x[indices],minlength=length)
        right=np.bincount(y[indices],minlength=length)
        return float(np.dot(left,2*np.cumsum(right)-right))/(2*n*n)
    v=rank(np.arange(n))
    assert abs(v-((x[:,None]>y).mean()+.5*(x[:,None]==y).mean()))<1e-12
    rng=np.random.default_rng(SEED)
    draws=[rank(rng.integers(0,n,n)) for _ in range(DRAWS)]
    return dict(auc=[v,*np.quantile(draws,[.025,.975]).tolist()],
                mean=[float(x.mean()),float(y.mean())],medians=[float(np.median(x)),float(np.median(y))],
                shorter=wilson(int((x>y).sum()),n))

def fixed_groups():
    out={}
    for name,role,total,rows,history in archived():
        if not name.startswith("idm-edit-"):
            continue
        section="abstract" if role=="abstract0" else "introduction"
        out[section]={a["paper"]:(a,b) for a,b in rows}
    return out

def populate(h,scores,native,old):
    # In each app version an entry may fail alone. A common panel requires all three
    # algorithms to assess the same windows. Never move the first window forward.
    out={k:[] for k in GROUPS}
    for i,d in enumerate(h):
        section=d["section"]
        d["old"]=old[section].get(d["paper"],(None,None))[ARMS.index(d["arm"])]
        d["score"]={"quick":d["quick"],**native[i]}
        d["clip"]={k:sum(x["clipped"] for x in scores[i][k]["rows"]) if scores[i][k] else 0 for k in LOCAL}
        d["lead"]={}
        usable=[]
        for k in ALGORITHMS:
            m=d["score"][k]
            idx=tuple(j for j,v in enumerate(m[0]["codes"]) if v is not None) if m else ()
            if m:
                assert idx==tuple(j for j,v in enumerate(m[1]["codes"]) if v is not None)
            if 0 in idx:
                d["lead"][k]=d["blocks"][0]["raw"] if k=="quick" else scores[i][k]["rows"][0]["margin"]
            usable.append(idx)
        d["usable"]=usable[0] if len(set(usable))==1 else None
        d["strict"]=bool(d["usable"] and d["usable"][0]==0 and d["blocks"][0]["kind"]==section)
        d["aligned"]=bool(d["usable"] and all(d["blocks"][j]["kind"]==section for j in d["usable"]))
        d["grouped"]=bool(section=="introduction" and d["aligned"] and
            all(m[p]["intro"]["above"] is not None for m in d["score"].values() for p in (0,1)))
    for a,b in zip(h[::2],h[1::2],strict=True):
        assert a["paper"]==b["paper"] and (a["old"] is None)==(b["old"] is None)
        out[a["section"]].append((a,b))
    return out

def section_flow(pairs):
    n=len(pairs)
    out=dict(n=n,byArm={})
    for i,arm in enumerate(ARMS_ABBR):
        rows=[a[i] for a in pairs]
        r=out["byArm"][arm]={}
        r["noRequest"]=sum(not v["count"] for v in rows)
        r["clipWindows"]={k:sum(v["clip"][k] for v in rows) for k in LOCAL}
        r["clipPapers"]={k:sum(v["clip"][k]>0 for v in rows) for k in LOCAL}
        r["available"]={k:sum(bool(v["score"][k] and v["score"][k][0]["checked"]) for v in rows)
                        for k in ALGORITHMS}
        r["first"]=dict(Counter("empty" if not v["blocks"] else
            "different windows" if v["usable"] is None else
            "no comparable first" if 0 not in v["usable"] else
            "different role" if not v["strict"] else "compared" for v in rows))
        assert sum(r["first"].values())==n
    out["pairedAll"]=sum(all(d["usable"] for d in x) for x in pairs)
    out["pairedLead"]=sum(all(d["strict"] for d in x) for x in pairs)
    out["pairedGroup"]=sum(all(d["grouped"] for d in x) for x in pairs)
    return out

def anchor(doc,engine,p):
    role=doc["section"]+("0" if doc["section"]=="abstract" else "120")
    k=quick(role) if engine=="quick" else engine
    r=doc["old"]
    return bool(r[k]>LIMITS[role,p][k])

def local(doc,k,j):
    assert doc["usable"]
    return doc["score"][k][j]

def arm_counts(entries,k,j):
    r=[local(x,k,j) for x in entries]
    words=sum(x["tokens"] for x in entries)
    valid=sum(v["checked"] for v in r)
    touched=sum(v["above"] for v in r)
    count=sum(len(d["usable"]) for d in entries)
    assert valid==sum(sum(v["blocks"][a]["n"] for a in v["usable"]) for v in entries)
    return dict(words=words,comparable=valid,share=valid/words,windows=count,
                positive=touched,highlightWords=sum(v["alertWords"] for v in r),
                perK=1000*touched/valid)

LIMITS={(role,p):thresholds(role,p) for role in ("abstract0","introduction120") for p in BUDGETS}

def simple(pairs):
    if not pairs:
        return {"n":0}
    out=dict(n=len(pairs))
    for k in ALGORITHMS:
        out[k]={}
        for j,p in enumerate(BUDGETS):
            values=[tuple(local(d,k,j)["above"]>0 for d in row) for row in pairs]
            out[k][p]=decisions(values)
    return out

def lead_detail(entries,k,j):
    # Keep equal byte strings, changed text, and changed length separately.
    role=entries[0]["section"]
    name=("rank" if role=="abstract" else "contrast") if k=="quick" else k
    classes={}
    for d in entries:
        h,b=d["old"],d["blocks"][0]
        eq=h["hash"]==b["hash"]
        category="sameInput" if eq else ("differentLength" if h["n"]!=b["n"] else "sameLengthDifferentText")
        classes.setdefault(category,[]).append(d)
        if eq:
            assert h["n"]==b["n"]
    out={}
    for kind,items in classes.items():
        delta=[abs(d["old"][name]-d["lead"][k]) for d in items]
        old=[anchor(d,k,BUDGETS[j]) for d in items]
        now=[bool(local(d,k,j)["codes"][0]) for d in items]
        x=dict(change(old,now),n=len(items),changedScores=sum(v!=0 for v in delta),
               maxAbsScoreDelta=max(delta),medianAbsScoreDelta=float(np.median(delta)))
        if kind=="sameInput":
            assert all(d["blocks"][0]["role"]==role+("0" if role=="abstract" else "120") for d in items)
        out[kind]=x
    return out

def common(pairs,k,j):
    assert pairs
    section=pairs[0][0]["section"]
    old=[];first=[];anywhere=[]
    for row in pairs:
        old.append(tuple(anchor(d,k,BUDGETS[j]) for d in row))
        first.append(tuple(bool(local(d,k,j)["codes"][0]) for d in row))
        anywhere.append(tuple(bool(local(d,k,j)["above"]) for d in row))
    out=dict(fixed=decisions(old),first=decisions(first),any=decisions(anywhere),
             fixedToFirst=compare(old,first),firstToAny=compare(first,anywhere),
             fixedToAny=compare(old,anywhere))
    for i,arm in enumerate(ARMS_ABBR):
        entries=[x[i] for x in pairs]
        out[arm]=dict(counts=arm_counts(entries,k,j),lead=lead_detail(entries,k,j))
        assert out["firstToAny"][arm]["lost"]==0
        delta=out["fixedToFirst"][arm]
        for label in ("lost","added","both","neither"):
            assert sum(x[label] for x in out[arm]["lead"].values())==delta[label]
    if section=="introduction":
        sub=[r for r in pairs if all(d["grouped"] for d in r)]
        if sub:
            t={local(d,k,j)["intro"]["threshold"] for r in sub for d in r}
            assert len(t)==1
            flag=[tuple(bool(local(d,k,j)["intro"]["hit"]) for d in r) for r in sub]
            group=[tuple(local(d,k,j)["intro"]["above"] for d in r) for r in sub]
            out["aggregate"]=dict(n=len(sub),threshold=t.pop(),any=decisions(flag),section=decisions(group),
                                 anyToSection=compare(flag,group))
        # Demanding ordered positions also excludes a non-analysed caption between valid windows.
        def same_prefix(r):
            m=min(len(d["usable"]) for d in r)
            return all(d["aligned"] for d in r) and r[0]["usable"][:m]==r[1]["usable"][:m]
        aligned=[r for r in pairs if same_prefix(r)]
        if aligned:
            masks=[tuple(bool(local(d,k,j)["above"]) for d in r) for r in aligned]
            prefix=[]
            for r in aligned:
                m=min(len(d["usable"]) for d in r)
                prefix.append(tuple(any(local(d,k,j)["codes"][ix] for ix in d["usable"][:m]) for d in r))
            out["matchedWidth"]=dict(n=len(aligned),any=decisions(masks),
                                    prefix=decisions(prefix),anyToPrefix=compare(masks,prefix))
            for relation,sign in (("same",0),("moreInOriginal",1),("moreInEdit",-1)):
                vals=[v for v,(a,b) in zip(masks,aligned,strict=True)
                      if (len(a["usable"])>len(b["usable"]))-(len(a["usable"])<len(b["usable"]))==sign]
                out["matchedWidth"][relation]=decisions(vals) if vals else None
    return out

def triple(pairs,j):
    out={}
    for i,arm in enumerate(ARMS_ABBR):
        out[arm]={}
        for name in ("fixed","first","any","group"):
            sample=[r for r in pairs if name!="group" or all(d["grouped"] for d in r)]
            if not sample:
                continue
            cells=[0]*8
            for row in sample:
                d=row[i]
                mask=0
                for bit,k in zip((4,2,1),ALGORITHMS,strict=True):
                    z=local(d,k,j)
                    if name=="fixed":
                        on=anchor(d,k,BUDGETS[j])
                    elif name=="first":
                        on=z["codes"][0]
                    elif name=="any":
                        on=z["above"]>0
                    else:
                        on=z["intro"]["above"]
                    mask+=bit if on else 0
                cells[mask]+=1
            out[arm][name]=cells
    return out

def describe(cohort):
    old=[r for r in cohort if r[0]["old"] is not None]
    extra=[r for r in cohort if r[0]["old"] is None and not r[0]["excluded"]]
    outside=[r for r in cohort if r[0]["excluded"]]
    assert len(old)+len(extra)+len(outside)==len(cohort)
    main=[r for r in old if all(d["strict"] for d in r)]
    assert main
    out=dict(scope=section_flow(cohort),archive=section_flow(old),matched=len(main),
             pairedHash=ident(sorted(a["paper"] for a,b in main)),length=length_test(main))
    for subset,name in [(cohort,"all"),(old,"frozen"),(extra,"outsideLengths"),(outside,"overlap"),
                        ([r for r in cohort if not r[0]["excluded"]],"clean")]:
        comparable=[r for r in subset if all(d["usable"] for d in r)]
        out[name]=dict(offered=len(subset),available=simple(comparable))
    for j,p in enumerate(BUDGETS):
        out[p]={k:common(main,k,j) for k in ALGORITHMS}
        out[p]["triple"]=triple(main,j)
        for arm in ARMS_ABBR:
            for stage in ("fixed","first","any","group"):
                if stage not in out[p]["triple"][arm]:
                    continue
                hist=out[p]["triple"][arm][stage]
                for bit,k in zip((4,2,1),ALGORITHMS,strict=True):
                    v=out[p][k]
                    ref=v["aggregate"]["section"] if stage=="group" else v[stage]
                    assert sum(hist[x] for x in range(8) if x&bit)==ref[arm][0]
    return out,dict((r[0]["paper"],r) for r in main)

def intersection(main):
    abstracts=main["abstract"]
    intros=main["introduction"]
    common=sorted(set(abstracts)&set(intros))
    out={}
    for method in ("any","section"):
        ids=[i for i in common if method=="any" or all(d["grouped"] for d in intros[i])]
        if not ids:
            out[method]={"n":0}
            continue
        r=out[method]=dict(n=len(ids),fingerprint=ident(ids))
        for j,p in enumerate(BUDGETS):
            comparisons=r[p]={}
            for k in ALGORITHMS:
                a=[tuple(bool(local(d,k,j)["above"]) for d in abstracts[i]) for i in ids]
                b=[tuple(bool(local(d,k,j)["above"]) if method=="any"
                         else local(d,k,j)["intro"]["above"] for d in intros[i]) for i in ids]
                union=[tuple(t or u for t,u in zip(aa,bb,strict=True)) for aa,bb in zip(a,b,strict=True)]
                joint=[tuple(t and u for t,u in zip(aa,bb,strict=True)) for aa,bb in zip(a,b,strict=True)]
                comparisons[k]=dict(abstract=decisions(a),introduction=decisions(b),either=decisions(union),
                    both=decisions(joint),incrementAfterAbstract=compare(a,union))
    return out

def compute():
    h,scores,devices=index()
    # Retain the byte order of the application's JSON for its existing receipt.
    # Separately compare the Python reconstruction by field and value.
    native=[row["both"] for row in stream(
        dict(report=d,scores=s) for d,s in zip(h,scores,strict=True))]
    assert native==paired(h,scores)
    assert summarize(h,scores,native)==load(RECEIPT)
    old=fixed_groups()
    by=populate(h,scores,native,old)
    assert len(set(x["paper"] for x in h))==3000
    result=dict(schema="paper-lens-whole-analysis/1",draws=DRAWS,seed=SEED,
        methods={x.name:sha(x.read_bytes()) for x in [RECEIPT,HERE/"whole_analysis.py",HERE/"second-read.json"]},
        devices={k:dict(setup=v["setup"],seconds=v["scoreSeconds"],**v["config"]) for k,v in devices.items()},
        windows=sum(r["count"] for r in h), empty=sum(not r["count"] for r in h), fields=len(h),
        papers=len(set(r["paper"] for r in h)),panels={},intersection={})
    earlier=load(HERE/"second-read.json")["experiments"]
    for name in ["all","quant"]:
        main={}
        for section,rows in by.items():
            k=section+"-"+name
            subset=[r for r in rows if name=="all" or r[0]["domain"]=="quant-ph"]
            info,main[section]=describe(subset)
            prior=earlier["idm-"+("edit" if name=="all" else name)+"-"+section+("0" if section=="abstract" else "120")]
            assert len(subset)==prior["available"] and info["archive"]["n"]==prior["compared"]
            for i,arm in enumerate(ARMS_ABBR):
                # Recover the full §49 distribution before excluding unavailable new inputs.
                inp=[r[i] for r in subset if r[i]["old"] is not None]
                for p in BUDGETS:
                    hist=Counter(sum(t for t,algo in zip((4,2,1),ALGORITHMS,strict=True)
                                     if anchor(d,algo,p)) for d in inp)
                    assert [hist[x] for x in range(8)]==prior[p]["reference" if i==0 else "variant"]["cells"]
            result["panels"][k]=info
        result["intersection"][name]=intersection(main)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    args=p.parse_args()
    if not __debug__ or args.record and TABLE.exists():
        p.error("Keep existing results and use assertions.")
    result=compute()
    if args.record:
        with TABLE.open("x",encoding="utf8",newline="\n") as f:
            f.write(json.dumps(result,allow_nan=False,indent=2)+"\n")
    if result!=load(TABLE):
        raise ValueError("Different paired results.")
    print("Verified raw-section analysis on",result["fields"],"fields.",sha(TABLE.read_bytes()))

if __name__=="__main__":
    main()
