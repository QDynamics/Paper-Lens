"""Transfer only the already archived physics1 introduction thresholds. No parameter selection."""
import argparse
import csv
import gzip
import io
import json

from paper_eval import tally
from whole_analysis import TABLE, change, ident, wilson
from whole_input import ROOT, OUT, HERE, BUDGETS, sha, load
from whole_replay import ALGORITHMS, GROUP
from whole_order import TARGET as PRIOR, panels, LABEL

HISTORICAL = OUT/"paper-summary.json"
VIEWS = OUT/"paper-views.jsonl.gz"
SCORES = OUT/"paper-scores.jsonl.gz"
TARGET = HERE/"whole-fixed.json"
SHEET = HERE/"whole-fixed.csv"
DOCUMENT = HERE/"WHOLE-FIXED.md"
CONFIG = load(HISTORICAL)["cutoffs"]["introduction"]
OLD = load(HISTORICAL)["screened"]["introduction"]
FORMS = ("fraction","mean","upper")
FAMILY = ("physics1","physics2","strict")
ROLES = {"fraction":"覆盖","mean":"均值","upper":"上四分之一"}

def lines(path):
    with gzip.open(path,"rb") as source:
        for line in source:
            yield json.loads(line)

def historical():
    views = list(lines(VIEWS))
    veto = {d["paper"] for d in views if any(d["overlap"].values())}
    idm = {d["paper"] for d in views if d["part"]=="idm" and d["origin"]=="reworded" and
           "introduction" in d["edited"]}
    assert len(idm)==3000
    original = {d["paper"]:d for d in views if d["part"] in FAMILY and d["paper"] not in veto}
    assert len(original)==sum(OLD["coverage"][v+"-original"]["clean"] for v in FAMILY)
    assert idm.isdisjoint(original)
    for d in original.values():
        assert d["origin"]=="original"
        d["records"]=[]
    for w in lines(SCORES):
        if w["paper"] in original and w["kind"]=="introduction" and w["complete"]:
            d=original[w["paper"]]
            assert d["part"]==w["part"] and w["origin"]=="original"
            d["records"].append(w)
    bypart={k:[] for k in FAMILY}
    for d in original.values():
        raw=d["records"]
        n=sum(b["n"] for b in raw)
        if len(raw)<2 or n<150:
            continue
        values={}
        for method in ALGORITHMS:
            stat=tally(raw,method,"physics")
            values[method]={**{p:stat[p]["fraction"] for p in BUDGETS}, "mean":stat["mean"],"upper":stat["upper"]}
        bypart[d["part"]].append(dict(paper=d["paper"],ordered=values,n=n))
    for part,v in bypart.items():
        assert len(v)==OLD["coverage"][part+"-original"]["eligible"]
    c=bypart["physics1"]
    assert len(c)==CONFIG["n"]
    for method in ALGORITHMS:
        tag=method+"-physics"
        for p,den in zip(BUDGETS,[20,100],strict=True):
            t=CONFIG["estimates"][tag][p]
            group=GROUP[tag][p]
            assert group["threshold"]==t["fraction"] and group["calibration"]==len(c)
            for form in FORMS:
                raw=sorted((d["ordered"][method][p if form=="fraction" else form] for d in c),reverse=True)
                assert raw[len(c)//den]==t[form]
    return bypart,idm,veto

def review(docs):
    output = {}
    for k in ALGORITHMS:
        tests = output[k]={}
        for j,p in enumerate(BUDGETS):
            scores=tests[p]={}
            t=CONFIG["estimates"][k+"-physics"][p]
            for form in FORMS:
                v=[d["ordered"][k][p if form=="fraction" else form] > t[form] for d in docs]
                if form=="fraction":
                    baseline=v
                    if "score" in docs[0]:
                        assert v==[d["score"][k][j]["intro"]["above"] for d in docs]
                scores[form]=dict(above=wilson(sum(v),len(v)),vsCoverage=change(baseline,v))
    return output

def run():
    state,idm,veto=historical()
    data,detail=panels()
    order=load(PRIOR)
    assert detail==order["production"]
    answer = dict(schema="paper-lens-whole-fixed/1",calibration=CONFIG["n"],
        inputs={f.name:sha(f.read_bytes()) for f in [PRIOR,VIEWS,SCORES,HISTORICAL,TABLE,HERE/"paper_eval.py",
             HERE/"whole_fixed.py",ROOT/"lib/paper-reference.json"]},comparisons={})
    for name,ds in state.items():
        for low,top in [(0,None),(0,360),(360,720),(720,None)]:
            if low==0 and top is None:
                rows=ds
                key=name
            else:
                rows=[d for d in ds if d["n"]>=low and (top is None or d["n"]<top)]
                key=name+"-"+str(low)
            if not rows:
                continue
            test=review(rows)
            rec=dict(n=len(rows),ids=ident(sorted(d["paper"] for d in rows)),original=test)
            if name!="physics1":
                archived=OLD["sample"][key]
                assert archived["n"]==len(rows)
                for k in ALGORITHMS:
                    for p in BUDGETS:
                        for form in FORMS:
                            original=archived["methods"][k+"-physics"][p][form]
                            assert test[k][p][form]["above"][:2]==original[:2]
            answer["comparisons"][key]=rec
    for name,(_,pairs) in data.items():
        if name.startswith("abstract-"):
            continue
        selected=[r for r in pairs if r[0]["paper"] not in veto]
        assert all(r[0]["paper"] in idm for r in pairs)
        assert ident(sorted(r[0]["paper"] for r in pairs))==order["panels"][name]["panelsHash"]
        for tag,rows in [(name,pairs),(name+"-screened",selected)]:
            orig,alt=zip(*rows,strict=True)
            rec=dict(n=len(rows),removed=len(pairs)-len(rows),flaggedInMain=len(pairs)-len(selected),
                     ids=ident(sorted(d["paper"] for d in orig)),original=review(orig),reworded=review(alt))
            answer["comparisons"][tag]=rec
            if tag==name and name.startswith("introduction-"):
                anchor=load(TABLE)["panels"][tag]
                for k in ALGORITHMS:
                    for p in BUDGETS:
                        group=anchor[p][k]["aggregate"]["section"]
                        for a,b in [("ref","original"),("edit","reworded")]:
                            assert group[a]==rec[b][k][p]["fraction"]["above"]
    return answer


def outputs(data):
    table=io.StringIO()
    w=csv.writer(table,lineterminator="\n")
    w.writerow(["panel","side","method","reference","readout","alerts","size","rate","low","high",
                "added","lost","both","neither","difference","diff_low","diff_high"])
    for name,panel in data["comparisons"].items():
        for arm in ["original","reworded"]:
            for k,method in panel.get(arm,{}).items():
                for p,refs in method.items():
                    for form,test in refs.items():
                        d=test["vsCoverage"]
                        w.writerow([name,arm,k,p,form,*test["above"],d["added"],d["lost"],
                                   d["both"],d["neither"],*d["difference"]])
    doc=["# 用既有参考线检查整节引言","",
       "第 50 节补充。把 [第 5 节](results/paper-summary.json)在 physics1 原稿上定好的三种引言参考线直接用于两个历史原稿组和这次单独送入的引言。全部采用 Physics 的同一算法、同一预算和严格大于。"
       "覆盖在交付软件中产生整节提示，均值及上四分之一仅作复核。各方法的阈值完全沿用当时计算结果。与[相同原稿提示率的回看](WHOLE-ORDER.md)不同，此处的原稿提示率由固定线实际决定。","",
       "physics1 为原有的 162 篇校准引言。physics2、strict 按第 5 节排重后计。三组都需要至少 150 个可比词且有两窗。"
       "这些原稿先按整篇解析，IDMGSP 的原稿和 CC 稿则只送入引言。计数单位是论文。历史原稿缺少逐词来源，原稿收到提示是误报的代理量。","",
       "## 重合与样本选择","",
       "第 49 至 50 节使用原固定片段的配对约束。这里保留原集合，再检查第 5 节对三节拼接稿所做的连续 18 词重合筛查。"
       "只要任一版本与原拟合材料或早期校准文章发生重合，就在另列的筛查结果中整篇排除。该规则可能涉及引言以外的内容。"
       "编号在各自语料内按篇核对。PMC 和 arXiv 的编号体系不同，不足以证明它们来自不同工作。重复句筛查也不保证找出不同改写版本。","",
       "| 组别 | 原配对 | 另排除 | 剩余 |","|---|---:|---:|---:|"]
    groups=data["comparisons"]
    names={"physics1":"物理校准","physics2":"第二组物理原稿","strict":"历史量子主题原稿",
           "introduction-all":"全部引言","equal-all":"等窗数","introduction-quant":"量子子组","equal-quant":"量子等窗数"}
    for key in list(names)[3:]:
        tag=key+"-screened"
        row=groups[tag]
        doc.append(f"|{names[key]}|{groups[key]['n']}|{row['removed']}|{row['n']}|")
    for p,title in zip(BUDGETS,["5%","1%"],strict=True):
        doc.extend(["","## 原 "+title+" 档","",
            "每格为实际提示的原稿篇数，若有对应版本，再列改稿篇数。最后两列为均值相对覆盖的差，按同一版本配对抽样，单位为百分点。","",
            "| 组别 | 对数或篇数 | 方法 | 覆盖 | 均值 | 上四分之一 | 原稿差 [95%] | 改稿差 [95%] |",
            "|---|---:|---|---:|---:|---:|---:|---:|"])
        for name,title in names.items():
            for tag in [name,name+"-screened"]:
                if tag not in groups or tag!=name and not groups[tag]["removed"]:
                    continue
                row=groups[tag]
                for k in ALGORITHMS:
                    arms=[row[arm][k][p] for arm in ["original","reworded"] if arm in row]
                    numbers=[" / ".join(str(arm[f]["above"][0]) for arm in arms) for f in FORMS]
                    diffs=[f"{100*a:+.1f} [{100*b:+.1f}, {100*c:+.1f}]" for arm in arms
                           for a,b,c in [arm["mean"]["vsCoverage"]["difference"]]]
                    if len(diffs)==1:
                        diffs.append("—")
                    doc.append("|"+"|".join([title+("（再筛）" if tag!=name else ""),str(row["n"]),
                                LABEL[k],*numbers,*diffs])+"|")
    doc.extend(["","## 如何读表","",
         "每项的 95% Wilson 区间、配对增减和差值区间见[明细表](whole-fixed.csv)，"
         "论文指纹和原始计数见[记录](whole-fixed.json)。历史组的 -0、-360、-720 分别对应少于 360、360 至 719、至少 720 个可比词。"
         "差值使用第 50 节的配对重抽，3,000 次。离散计数相同可能同时有新增和消失。没有重新抽校准组或校正重复比较。","",
         "覆盖是超过单窗阈值的可比词占比。均值是每个窗口参考百分位按有效词数加权的平均数，上四分之一只取该排名最高的四分之一词数（向上取整）。"
         "同一幅度的排序改善可能伴随不同的原稿报警代价。这里沿用的参照曾经用于开发，不能用作新的前瞻证据。",""])
    return {TARGET:json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",
            SHEET:table.getvalue(),DOCUMENT:"\n".join(doc)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    a=p.parse_args()
    if not __debug__ or a.record and any(f.exists() for f in (TARGET,SHEET,DOCUMENT)):
        p.error("Use assertions and preserve existing measurements.")
    for path,text in outputs(run()).items():
        if a.record:
            with path.open("xb") as destination:
                destination.write(text.encode())
        assert path.read_bytes()==text.encode()
    print("Checked the existing introduction reference on historic and pasted reports.",sha(TARGET.read_bytes()))
