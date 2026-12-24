"""Build an offline, author-facing display of the paired scope checks in §§49 and 50."""
from pathlib import Path
from hashlib import sha256
import argparse
import base64
import json
import math

ROOT=Path(__file__).resolve().parents[1]
STUDY=ROOT/"research"/"v2"
VIEW=ROOT/"docs"/"Sections.html"
PANELS=("introduction-quant","introduction-all","abstract-quant","abstract-all")
METHODS=("quick","desklib","luca")
TRANSITIONS=[
    ("firstToAny","first","any"),
    ("anyToSection","any","section"),
    ("fixedToFirst","fixed","first")
]

def read(name):
    return json.loads((STUDY/name).read_bytes())

def agreement(rows,n):
    if len(rows)!=8 or sum(rows)!=n or not all(isinstance(q,int) and q>=0 for q in rows):
        raise ValueError("Invalid decision table.")
    return [rows[i]+rows[i+4] for i in (3,2,1,0)]

def rates(row,n):
    a,b,c,d,e=row
    if b!=n or not 0<=a<=b or not math.isclose(c,a/b) or not (0<=d<=c+1e-14 and c-1e-14<=e<=1):
        raise ValueError("Invalid denominators or interval.")
    return [a,d,e]

def panel(data,op):
    transition,a,b=op
    second="group" if b=="section" else b
    view={}
    for k in METHODS:
        r=data[k]["aggregate"] if b=="section" else data[k]
        n=r[a]["ref"][1]
        if view.setdefault("n",n)!=n:
            raise ValueError("Different sample sizes.")
        for arm in ("ref","edit"):
            move=r[transition][arm]
            left=rates(r[a][arm],n)
            right=rates(r[b][arm],n)
            change=move["added"]-move["lost"]
            if left[0]+change!=right[0] or abs(move["difference"][0]-change/n)>1e-12:
                raise ValueError("Unmatched changes.")
            counts=data["triple"][arm][second]
            bit={"quick":4,"desklib":2,"luca":1}[k]
            if sum(v for i,v in enumerate(counts) if i&bit)!=right[0]:
                raise ValueError("Different marginal count.")
            view.setdefault(k,{})[arm]=dict(a=left,b=right,added=move["added"],lost=move["lost"],
                                          delta=move["difference"])
            view.setdefault("joint",{})[arm]=agreement(counts,n)
    return view

def experiment():
    source=read("whole-analysis.json")
    other=read("second-read.json")["experiments"]
    result={}
    for p in ("p05","p01"):
        experiments=result[p]={}
        for key in PANELS:
            v=source["panels"][key]
            item=experiments[key]=dict(offered=v["scope"]["n"],archive=v["archive"]["n"],main=v["matched"])
            for option in TRANSITIONS:
                if key.startswith("abstract") and option[0]=="anyToSection":
                    continue
                group=panel(v[p],option)
                if not 0<group["n"]<=v["matched"]<=v["archive"]["n"]<=v["scope"]["n"]:
                    raise ValueError("Invalid common panel.")
                item[option[0]]=group
        contrasts=experiments["notes"]={}
        for tag in ("introduction120","abstract0","figure120"):
            x=other["matched-"+tag]
            if x["compared"]!=40:
                raise ValueError("The summary assumes the locked 40 paired drafts.")
            contrasts[tag]=[agreement(x[p][a]["cells"],40) for a in ("reference","variant")]
    return result

def assemble():
    def asset(s):
        return (ROOT/"ui"/("scope."+s)).read_text(encoding="utf8").strip()
    html=asset("html")
    js=asset("js").replace("/*SCOPE*/null",json.dumps(experiment(),separators=(",",":"),allow_nan=False))
    if "/*SCOPE*/" in js or "introduction-quant" not in js or "</script" in js:
        raise ValueError("Unexpected embedded script.")
    for key,raw in (("SCRIPT",js),("STYLE",asset("css"))):
        value=base64.b64encode(sha256(raw.encode()).digest()).decode()
        html=html.replace("@"+key+"@",raw).replace("@"+key+"HASH@",value)
    if "@"+"SCRIPT" in html or "@"+"STYLE" in html:
        raise ValueError("Unresolved content.")
    return (html+"\n").encode()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    page=assemble()
    if not args.check:
        VIEW.write_bytes(page)
    if VIEW.read_bytes()!=page:
        raise ValueError("Regenerate docs/Sections.html.")
    print("Verified",VIEW.name,len(page),sha256(page).hexdigest())
