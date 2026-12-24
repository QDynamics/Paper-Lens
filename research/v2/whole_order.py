"""Post hoc ranking check on the real section runs. No cutoffs leave this script."""
import argparse
from bisect import bisect_left
from collections import Counter
import csv
import io
import json
import subprocess

import numpy as np

from cutoff_audit import Scores, DENOM, counts, prefix
from cutoff_math import sweep
from whole_input import HERE, ROOT, BUDGETS, LOCAL, enc, load, sha
from whole_replay import ALGORITHMS, GUARD, REF, index, paired
from whole_analysis import DRAWS, TABLE, fixed_groups, populate, ident

TARGET = HERE / "whole-order.json"
SHEET = HERE / "whole-order.csv"
DOCUMENT = HERE / "WHOLE-ORDER.md"
PROGRAM = HERE / "whole-order.cjs"
SEED = 202612240559
METRICS = ("auc","roc05","roc01","mean05","mean01")
LABEL = {"quick":"快速", "desklib":"Desklib", "luca":"Lukkinen", "raw":"原分",
         "p05":"5% 窗口覆盖", "p01":"1% 窗口覆盖", "mean":"平均百分位", "upper":"最高四分之一"}
PANELS = {"introduction":"可作整节比较的引言","equal":"其中两版等窗数","abstract":"两版各一窗的摘要"}

def doc_value(d, s):
    result = {}
    assert d["strict"]
    if d["section"] == "abstract":
        assert d["usable"] == (0,) and d["blocks"][0]["role"] == "abstract0"
        return {k:dict(raw=d["lead"][k]) for k in ALGORITHMS}
    assert d["grouped"]
    for k in ALGORITHMS:
        rows = iter(s[k]["rows"]) if k in LOCAL else iter(())
        vals = []
        for j,b in enumerate(d["blocks"]):
            v = next(rows) if k in LOCAL and b["eligible"] else None
            if j not in d["usable"]:
                continue
            engine = k if k in LOCAL else b["engine"]
            m = b["raw"] if k == "quick" else v["margin"]
            assert not v or not v["clipped"]
            ref = GUARD.get(b["role"],{}).get(engine, REF[b["ref"]][engine])
            centile = min(100,bisect_left(ref["centiles"],m))
            vals.append((centile,b["n"]))
        assert next(rows,None) is None
        n = sum(w for _,w in vals)
        left = width = (n+3)//4
        total = 0
        for z,w in sorted(vals,reverse=True):
            total += z * min(left,w)
            left = max(0,left-w)
        assert left == 0
        r = result[k] = {p:t["alertWords"]/n for p,t in zip(BUDGETS,d["score"][k],strict=True)}
        assert all(t["checked"] == n for t in d["score"][k])
        r.update(mean=sum(z*w for z,w in vals)/n,upper=total/width)
    return result

def panels():
    h,s,_ = index()
    docs = populate(h,s,paired(h,s),fixed_groups())
    report = load(TABLE)["panels"]
    used, data = set(), {}
    for name,rows in docs.items():
        main = [r for r in rows if r[0]["old"] is not None and all(x["strict"] for x in r)]
        def ok(d):
            if name == "introduction":
                return d["grouped"]
            return d["usable"] == (0,) and d["blocks"][0]["role"] == "abstract0"
        chosen = [r for r in main if all(ok(d) for d in r)]
        for group in ("all","quant"):
            selected = [r for r in main if group=="all" or r[0]["domain"]=="quant-ph"]
            pairs = [r for r in chosen if group=="all" or r[0]["domain"]=="quant-ph"]
            ref = report[name+"-"+group]
            assert ident(sorted(r[0]["paper"] for r in selected)) == ref["pairedHash"]
            assert len(selected)==ref["matched"]
            if name == "introduction":
                assert len(pairs)==ref["p05"]["quick"]["aggregate"]["n"]
                eq = [r for r in pairs if len(r[0]["usable"]) == len(r[1]["usable"])]
                data["equal-"+group] = (len(pairs),eq)
            data[name+"-"+group] = (len(selected),pairs)
        used.update(id(d) for r in chosen for d in r)
    source = []
    expected = []
    for d,t in zip(h,s,strict=True):
        if id(d) not in used:
            continue
        source.append(enc(dict(section=d["section"],count=d["count"],blocks=d["blocks"],scores=t)))
        d["ordered"] = doc_value(d,t)
        expected.append(d["ordered"])
    assert len(expected)==len(used)
    run = subprocess.run(["node",str(PROGRAM)],input=b"".join(source),stdout=subprocess.PIPE,
                         cwd=ROOT,check=True)
    assert expected == [json.loads(r) for r in run.stdout.splitlines()]
    return data, dict(fields=len(expected), digest=sha(run.stdout))

def edge(x,y,den):
    # Independent ROC steps. Record the original counts at either side, never the cutoff.
    ref,alt = Counter(x),Counter(y)
    nx = ny = area = 0
    for z in sorted(set(ref)|set(alt), reverse=True):
        dx,dy = ref[z],alt[z]
        if den*(nx+dx) > len(x):
            part = (len(x)-den*nx)/(den*dx)
            hit = ny+part*dy
            area += (ny+hit)*part*dx/2
            return dict(lessThanOne=len(x)<den,strict=[nx,ny],inclusive=[nx+dx,ny+dy],
                        tied=[dx,dy],fraction=part,roc=hit/len(y),mean=area*den/(len(x)*len(y)))
        area += (2*ny+dy)*dx/2
        nx += dx
        ny += dy
    raise AssertionError("ROC point was not reached")

def batch(engine,w):
    # Distribution of ranks within the resampled originals. Ties receive half credit.
    hp = prefix(w,engine.horder)
    a = np.sum(w[:,engine.aorder]*(hp[:,engine.lo]+hp[:,engine.hi]),axis=1)/(2*len(engine.h)**2)
    r,_ = engine.evaluate(np.zeros((len(w),len(DENOM))),w,w)
    return np.column_stack((a,r[:,:,2],r[:,:,3]))

def examples():
    for n in [9,20,100,150]:
        for x,y in [(np.zeros(n),np.zeros(n)),(np.zeros(n),np.ones(n)),
                    (np.ones(n),np.zeros(n)),(np.arange(n)%11,np.arange(n)%7),
                    (2*np.arange(n),2*np.arange(n)+1)]:
            w = np.vstack([np.ones(n,dtype=int),counts(np.random.default_rng(n),n,4)])
            for b,row in zip(w,batch(Scores(x,y),w),strict=True):
                h,a = np.repeat(x,b),np.repeat(y,b)
                val = [(h[:,None]<a).mean()+.5*(h[:,None]==a).mean()]
                for i,den in enumerate(DENOM):
                    point = edge(h,a,den)
                    np.testing.assert_allclose([point["roc"],point["mean"]],sweep(h.tolist(),a.tolist(),den),
                                               rtol=0,atol=1e-12)
                    np.testing.assert_allclose([row[1+i],row[3+i]],[point["roc"],point["mean"]],rtol=0,atol=1e-12)
                assert abs(val[0]-row[0])<1e-12

def metrics(m):
    values = np.vstack((m[0],np.quantile(m[1:],[.025,.975],axis=0)))
    assert np.isfinite(values).all()
    return dict(zip(METRICS,np.round(values.T,9).tolist(),strict=True))

def comparisons(name,base,rows):
    n = len(rows)
    methods, extra = {}, {}
    for k in ALGORITHMS:
        for form in rows[0][0]["ordered"][k]:
            label = k+"-"+form
            x,y = np.array([[d["ordered"][k][form] for d in r] for r in rows]).T
            engine = methods[label] = Scores(x,y)
            assert np.isfinite([x,y]).all()
            direct = (x[:,None]<y).mean() + .5*(x[:,None]==y).mean()
            points = [edge(x,y,den) for den in DENOM]
            np.testing.assert_allclose(batch(engine,np.ones((1,n),int))[0],
                [direct,*[p["roc"] for p in points],*[p["mean"] for p in points]],rtol=0,atol=1e-12)
            extra[label] = dict(points=dict(zip(BUDGETS,points,strict=True)),
                                distinct=[len(set(x)),len(set(y))],zero=[int((x==0).sum()),int((y==0).sum())])
    ids = [r[0]["paper"] for r in rows]
    assert len(set(ids))==n
    seed = SEED + int(sha((name+ident(ids)).encode())[:10],16)
    rng = np.random.default_rng(seed)
    curves = {k:[] for k in methods}
    for start in range(0,DRAWS+1,48):
        size = min(48,DRAWS+1-start)
        w = counts(rng,n,size-int(start==0))
        if start==0:
            w = np.vstack([np.ones(n,dtype=int),w])
        for key,engine in methods.items():
            curves[key].append(batch(engine,w))
    curves = {k:np.concatenate(a) for k,a in curves.items()}
    out = dict(n=n,fromPairs=base,skipped=base-n,panelsHash=ident(sorted(ids)),seed=seed,scores={})
    for key,value in curves.items():
        k,form = key.split("-")
        obj = out["scores"][key] = dict(**extra[key],values=metrics(value),
                                          vsQuick=metrics(value-curves["quick-"+form]))
        if form != "raw":
            obj["vsP05"] = metrics(value-curves[k+"-p05"])
    return out


def render(data):
    buf = io.StringIO()
    writer = csv.writer(buf,lineterminator="\n")
    writer.writerow(["panel","fromPairs","pairs","component","form","contrast","metric","value","low","high"])
    doc = ["# 同样多的原稿收到提示时，哪些改稿排在前面？","",
       "第 50 节事后分析。只使用整节实验的固定分数。产品实际提示数见 [整节结果](WHOLE.md)。这里改变的是比较时的读数和横坐标，产品阈值保持原样。","",
       "每行比较相同论文的原稿与 IDMGSP 的 CC 版本。AUC 并列计一半。两列检出率在实测原稿提示率恰好为 5% 或 1% 时读取，对并列台阶作线性插值。方括号为按论文配对抽样 3,000 次的 95% 百分位区间。读数在测试集上回看，只描述这一批论文。","",
       "覆盖按超过相应窗口参照的可比词数除以可比总词数。‘5% 窗口覆盖’表示窗口取 5% 参照，整节实测原稿提示率仍看列名。平均和最高四分之一按可比词数加权，使用每窗在既有参照的百分位。单窗摘要用直接读数。","",
       "最右列为 5% 横坐标所在台阶的原稿数，分别是越过此台阶之前和之后。两个端点相距很大时，插值依赖并列拆分，不存在给出中间这一结果的单一严格阈值。整数恰在台阶端点时取其上部，包括该点上所有无需增加原稿提示的增益。","",
       "详细的配对差、从 0 到 5% 或 1% 的平均检出率见 [逐项表](whole-order.csv)。交界两侧原稿与改稿数、零分数量和论文指纹见 [读数记录](whole-order.json)。[复算脚本](whole_order.py) 核对应用与独立计算的每项输入。",""]
    def fmt(v,percent=False):
        if percent:
            return f"{100*v[0]:.1f}% [{100*v[1]:.1f}, {100*v[2]:.1f}]"
        return f"{v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]"
    for name,t in data["panels"].items():
        panel,scope = name.split("-")
        doc.extend(["## "+("全部学科" if scope=="all" else "量子物理子集")+" · "+PANELS[panel],"",
            f"从 {t['fromPairs']:,} 对中保留 {t['n']:,} 对，过滤 {t['skipped']:,} 对。"+
            ("1% 水平不足一份原稿，区间对极少数样本敏感。" if t["n"]<100 else ""),"",
            "|引擎|排序读数|AUC|检出 @ 5%|检出 @ 1%|5% 台阶|",
            "|---|---|---:|---:|---:|---:|"])
        for key,item in t["scores"].items():
            k,form = key.split("-")
            point = item["points"]["p05"]
            m = item["values"]
            doc.append("|"+"|".join([LABEL[k],LABEL[form],fmt(m["auc"]),fmt(m["roc05"],True),
                       fmt(m["roc01"],True),f"{point['strict'][0]} → {point['inclusive'][0]}"])+"|")
            for contrast in ("values","vsQuick","vsP05"):
                for metric,v in item.get(contrast,{}).items():
                    writer.writerow([name,t["fromPairs"],t["n"],k,form,contrast,metric,*v])
        doc.append("")
    doc.extend(["## 适用范围","",
       "等窗组是整节组的子集，仍可能有词数、题材、句法和改写强度差异。单窗摘要与引言来自重叠的论文。不能跨表加总，也不能将检出理解为学术诚信结论。"
       "区间未含重新校准、迁移误差或多次比较校正。基于本次结果改变排序或阈值需要新的独立检验。","",
       "CSV 的 values 是原读数。vsQuick 是减去同种汇总的快速读数。vsP05 是减去同一引擎在原 5% 窗口预算下的覆盖读数。"
       "roc05、roc01 指对应横坐标上的检出率，mean05、mean01 是相应低误报区间内的平均检出率。各列均以 0 到 1 的量纲给出，差可以为负。",""])
    return {TARGET:json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",SHEET:buf.getvalue(),
            DOCUMENT:"\n".join(doc)}

def run():
    examples()
    sections,check = panels()
    names = [TABLE,HERE/"whole_analysis.py",PROGRAM,HERE/"whole_order.py",HERE/"cutoff_audit.py",
             HERE/"cutoff_math.py"]
    data = dict(schema="paper-lens-whole-order/1",inputs={f.name:sha(f.read_bytes()) for f in names},
                pairedDraws=DRAWS,production=check,panels={})
    for scope in ("all","quant"):
        for section in PANELS:
            name = section+"-"+scope
            data["panels"][name] = comparisons(name,*sections[name])
    return render(data)

if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    if not __debug__ or args.record and any(f.exists() for f in [TARGET,SHEET,DOCUMENT]):
        parser.error("Enable assertions and retain prior results.")
    for target,body in run().items():
        if args.record:
            with target.open("x",encoding="utf8",newline="\n") as f:
                f.write(body)
        assert target.read_bytes()==body.encode()
    print("Checked paired ranking, bootstrap draws, ROC ties and application summaries.",sha(TARGET.read_bytes()))
