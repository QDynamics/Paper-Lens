"""Build the fixed operating and ranking reports for the alternate introduction studies."""
import argparse
import csv
import io
import json

from intro_metrics import SCORES
from intro_review import SUMMARY, ASTRO, ALGORITHMS, HERE, BUDGETS, load, sha

GATE=HERE/"intro-decision.json"
DOC=HERE/"INTRO-TRANSFER.md"
RATES=HERE/"intro-rates.csv"
CURVES=HERE/"intro-curves.csv"
FLOW=HERE/"intro-coverage.csv"
METHODS={"quick":"快速","desklib":"Desklib","luca":"Lukkinen"}
ARMS={"original":"原稿","generated":"起草","reworded":"改写","mixed":"混合"}
FOCUS={"aig":"AIGTxt 三版","aig-equal":"其中等窗数","field/"+ASTRO:"其中天体物理",
       "idm":"IDMGSP 独立两组","pmc-early":"PMC 较早","pmc-later":"PMC 较晚"}
FLAGS=("any","fraction","mean","upper")

def gate(panels):
    # Check the experimental decision rule using integer counts.
    # This diagnostic never modifies a threshold or classifier.
    screens={}
    for key in ("aig","idm","pmc-early","pmc-later"):
        v=panels[key]["arms"]["original"]["methods"]["desklib"]["p05"]
        a,b=v["mean"]["above"][:2]
        screens[key]=dict(original=a,denominator=b,atMostFivePercent=a*20<=b)
    gains={}
    for key in ("reworded","mixed"):
        result=panels["aig"]["arms"][key]["methods"]["desklib"]["p05"]
        v=result["mean"]["vsCoverage"]["difference"]
        gains[key]=dict(point=v[0],low=v[1],high=v[2],positiveLowerBound=v[1]>0)
    clear=all(t["atMostFivePercent"] for t in screens.values()) and all(t["positiveLowerBound"] for t in gains.values())
    return dict(schema="paper-lens-intro-decision/1",heldThresholds=True,originalChecks=screens,
                variantGains=gains,conditionsMet=clear,changeDefault=False)

def fixed_csv(panels):
    f=io.StringIO()
    w=csv.writer(f,lineterminator="\n")
    w.writerow(["cohort","origin","paired","reference","engine","form","alerts","articles","rate","lo","hi",
               "added","removed","both","neither","delta_vs_coverage","delta_lo","delta_hi",
               "tokens","comparable","windows","hit_windows","hits_per_1000"])
    for key,group in panels.items():
        for arm,h in group["arms"].items():
            for k in ALGORITHMS:
                for p in BUDGETS:
                    tests=h["methods"][k][p]
                    assert set(tests)==set(FLAGS)
                    for name in FLAGS:
                        result=tests[name]
                        diff=result["vsCoverage"]
                        assert result["above"][1]==h["n"]
                        assert diff["both"]+diff["lost"]==tests["fraction"]["above"][0]
                        assert diff["both"]+diff["added"]==result["above"][0]
                        assert sum(diff[m] for m in ("both","lost","added","neither"))==h["n"]
                        w.writerow([key,arm,int(group["paired"]),p,k,name,*result["above"],diff["added"],
                            diff["lost"],diff["both"],diff["neither"],*diff["difference"],
                            h["words"],h["checked"],h["windows"],tests["any"]["alerts"],tests["any"]["perK"]])
    return f.getvalue()

def curves_csv(panels,values):
    f=io.StringIO()
    w=csv.writer(f,lineterminator="\n")
    w.writerow(["cohort","variant","paired","originals","variants","engine","form","comparison",
                "metric","result","lo","hi"])
    for key,t in values["views"].items():
        base=panels[key]
        for name,group in t.items():
            assert group["paired"]==base["paired"]
            assert group["referenceIDs"]==base["arms"]["original"]["paperIDs"]
            assert group["variantIDs"]==base["arms"][name]["paperIDs"]
            for method,description in group["methods"].items():
                engine,form=method.split("-") if method!="length" else ("length","negativeWords")
                for contrast in ("values","vsCoverage"):
                    for metric,interval in description.get(contrast,{}).items():
                        assert len(interval)==3 and interval[1]<=interval[2]
                        w.writerow([key,name,int(group["paired"]),group["nRef"],group["nAlt"],engine,form,
                                    contrast,metric,*interval])
    return f.getvalue()

def scope_csv(flow):
    f=io.StringIO()
    w=csv.writer(f,lineterminator="\n")
    states=("missing","refused","other-format","empty","differentWindows","noOpening","differentRole","noGroupThreshold","ok")
    sources=("duplicate","priorArchive","priorPaper","prior","calibration")
    w.writerow(["source","received","overlapExclusions","assessable","includedBeforePairing","tokens","requests",
                "windows","desklibClips","lucaClips",*states,*sources])
    for key,r in flow.items():
        assert set(r["reasons"])<=set(states)
        assert sum(r["reasons"].values())==r["offered"] and r["comparable"]==r["reasons"]["ok"]
        w.writerow([key,r["offered"],r["excluded"],r["comparable"],r["usable"],r["words"],r["requests"],r["windows"],
                   r["clipped"]["desklib"],r["clipped"]["luca"],
                   *[r["reasons"].get(s,0) for s in states],*[r["overlap"][s] for s in sources]])
    return f.getvalue()

def ci(v):
    x,a,b=v
    return f"{x*100:.1f} [{a*100:.1f}, {b*100:.1f}]"

def report(summary,curves,decision):
    h=summary["panels"]
    entries=curves["views"]
    n=sum(v["offered"] for v in summary["flow"].values())
    windows=sum(v["windows"] for v in summary["flow"].values())
    v="达到本次预定必要条件，仍需独立验证。" if decision["conditionsMet"] else "本次未达到替换条件。"
    body=["# 用引言均值复查不同来源的正文","",
        "[主报告](REPORT.md) · [实验方案](PROTOCOL.md) · [固定设置](intro-rates.csv) · [可评估性](intro-coverage.csv) · [排序](intro-curves.csv) · [复算](REPRODUCE.md)","",
        "**结论。** "+v+"整节提示继续看覆盖线，均值保留为对全部可比词的描述。下列判定均先用第 5 节固定的 162 篇引言所给参考，"
        "不拿本次测试论文定线。完整的原稿控制与改稿增益检查在[决策记录](intro-decision.json)。","",
        "## 哪些条件决定能否替换","",
        "按预先记录的 Desklib、Physics、5% 档，比均值与覆盖。AIGTxt 只看三版共同组，IDMGSP 两组按独立论文计算。"
        "较早和较晚的 PMC 论文分别只用于检查原稿提示。提示少于或等于 5% 是必要条件。判断用整数计数，区间用于描述不确定性。","",
        "| 原稿组 | 整节覆盖 | 均值 | 均值提示率 % [95%] | 有无超过 5% |",
        "|---|---:|---:|---:|---:|"]
    def test(key,arm,method="desklib",budget="p05"):
        return h[key]["arms"][arm]["methods"][method][budget]
    def ratio(d):
        return f"{d[0]} / {d[1]}"
    for key,row in decision["originalChecks"].items():
        t=test(key,"original")
        b=t["mean"]["above"]
        body.append("|"+"|".join([FOCUS[key],ratio(t["fraction"]["above"]),ratio(b),ci(b[2:]),
                                    "未超" if row["atMostFivePercent"] else "超出"])+"|")
    body.extend(["","同一组 AIGTxt 论文的改写与混合两类都要求配对检出差的 95% 下界大于零。区间未对多项比较作校正。","",
        "| 版本 | 覆盖 | 均值 | 新增 | 消失 | 检出差，百分点 [95%] | 下界大于零 |",
        "|---|---:|---:|---:|---:|---:|---:|"])
    for arm,row in decision["variantGains"].items():
        t=test("aig",arm)
        d=t["mean"]["vsCoverage"]
        body.append("|"+"|".join([ARMS[arm],ratio(t["fraction"]["above"]),ratio(t["mean"]["above"]),
            str(d["added"]),str(d["lost"]),ci(d["difference"]),"是" if row["positiveLowerBound"] else "否"])+"|")
    body.extend(["","## 原始分母与可比范围","",
        f"对 {n:,} 份字段重新运行分窗，每款本地组件检查 {windows:,} 个位置。"
        "AIGTxt 每组三版来自同一原稿，材料有背景及相关工作，作为引言输入的压力测试。"
        "IDMGSP 的原稿与起草稿来自两个互不重合的论文组。历史 PMC 文章按全文解析取第一个有正文的引言小节，再单独送入。"
        "未找到引言不计为低风险。可比稿件中仍可能漏掉正文。","",
        "| 来源和版本 | 来稿 | 排重指向 | 三法可评估 | 排重后可评估 | 实际分窗 | 截断 D / L |",
        "|---|---:|---:|---:|---:|---:|---:|"])
    for name,t in summary["flow"].items():
        body.append(f"|{name}|{t['offered']}|{t['excluded']}|{t['comparable']}|{t['usable']}|{t['windows']}|"
                    f"{t['clipped']['desklib']} / {t['clipped']['luca']}|")
    body.extend(["","可评估要求三个算法检查相同的窗，首窗可用，所有可比位置属于引言，至少两个窗口和 150 个词。"
        "上表的排重与不可评估原因可以重合。以下按各表的版本交集取分母。完整记录含单独改写、单独混合、未排重和各领域。"
        "以排重后的 AIGTxt 三版共同组为主。等窗数不能保证内容比例一致。","",
        "| 组别 | 原稿 | 改写 | 混合 | 独立起草 |","|---|---:|---:|---:|---:|"])
    for key in ("aig-unclean","aig","aig-only-reworded","aig-only-mixed","aig-equal","field/"+ASTRO,
                "idm-unclean","idm","pmc-early-unclean","pmc-early","pmc-later-unclean","pmc-later"):
        group=h[key]["arms"]
        body.append("|"+FOCUS.get(key,key)+"|"+"|".join(str(group[k]["n"]) if k in group else "—"
            for k in ("original","reworded","mixed","generated"))+"|")


    for p,title in zip(BUDGETS,("5%","1%"),strict=True):
        body.extend(["","## 固定参考，"+title+" 档","",
            "按每行自己的可评估份数计。四列分别是任一窗被提示、整节高亮覆盖、平均百分位和最高四分之一百分位。"
            "后两列只用于研究比较。最后一列按 1,000 个可比词计提示窗次数，不能与按篇提示率相加。","",
            "| 材料 | 版本 | 方法 | 份数 | 任一 | 覆盖 | 均值 | 上四分之一 | 每千词 |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|"])
        for key,title in FOCUS.items():
            for k in ALGORITHMS:
                for arm,panel in h[key]["arms"].items():
                    t=test(key,arm,k,p)
                    body.append("|"+"|".join([title,ARMS[arm],METHODS[k],str(panel["n"]),
                        *[str(t[m]["above"][0]) for m in FLAGS],f"{t['any']['perK']:.3f}"])+"|")
    body.extend(["","## 领域差异","",
        "AIGTxt 三版共同组，Desklib 原 5% 参考。每格为覆盖和均值发出提示的篇数。原资料中大小写不同的两种材料科学标签单列。","",
        "| 原始领域 | 组数 | 原稿 | 改写 | 混合 |","|---|---:|---:|---:|---:|"])
    for key,group in h.items():
        if key.startswith("field/"):
            cells=[key[6:],str(group["arms"]["original"]["n"])]
            for arm in ("original","reworded","mixed"):
                t=test(key,arm)
                cells.append(f"{t['fraction']['above'][0]} / {t['mean']['above'][0]}")
            body.append("|"+"|".join(cells)+"|")
    body.extend(["","## 相同实测原稿提示率下回看","",
        "下表取 Desklib。AUC 并列计半。把低误报区域的横坐标定在原稿读数中最高 5%，"
        "线性插值并列台阶。5% 窗口覆盖产生的排序和整节均值排序在同一组论文上比较。"
        "AIGTxt 以论文整组抽样，IDMGSP 独立重抽两类。区间只含样本波动。固定档位下实际可达的检出率见上表。","",
        "| 材料 | 版本 | 负词数 AUC | 覆盖 AUC | 均值 AUC | 覆盖检出 % | 均值检出 % | 差，百分点 [95%] |",
        "|---|---|---:|---:|---:|---:|---:|---:|"])
    for key in ("aig","aig-equal","field/"+ASTRO,"aig-only-reworded","aig-only-mixed","idm"):
        for arm,c in entries[key].items():
            a=c["methods"]
            x=a["desklib-p05"]["values"]
            y=a["desklib-mean"]["values"]
            dif=a["desklib-mean"]["vsCoverage"]["roc05"]
            body.append("|"+"|".join([FOCUS.get(key,key),ARMS[arm],f"{a['length']['values']['auc'][0]:.3f}",
                    f"{x['auc'][0]:.3f}",f"{y['auc'][0]:.3f}",f"{100*x['roc05'][0]:.1f}",
                    f"{100*y['roc05'][0]:.1f}",ci(dif)])+"|")
    body.extend(["","## 复核范围和限制","",
        "存档数据已经用于过往片段和年代对照。本次固定判据后重新按应用解析、逐份组批、清空稿件间的文本缓存。"
        "原稿提示率是对相应负对照的经验结果，缺乏完整修改链时不能确认真实误报。"
        "IDMGSP 的两组论文没有标题配对，差异还可能来自题目、篇幅或来源。"
        "AIGTxt 只提供版本类别，本表不能检验混合段内的准确边界。各表有重复出现的论文，严禁跨表加总。","",
        "| 组件 | 运行 | 启动秒 | 计分秒 |","|---|---|---:|---:|"])
    for k,v in summary["devices"].items():
        body.append(f"|{METHODS[k]}|{v['device']} {v['precision']}|{v['setup']:.2f}|{v['seconds']:.2f}|")
    body.extend(["",
        f"计分时间为各次本地请求的和。每个真实字段只使用一个窗口计划。两个预算复用同一原始分，避免把预算数乘入样本数。"
        f"共有 {summary['common']:,} 份字段通过三法相同可比位置和整节条件，逐份比较生产代码与独立计算。"
        "有完整原文重放和无正文离线复核两条路径。[分母、判定和运行指纹](intro-summary.json)保留全部三法的各项数据。","",
        "固定表中 delta_vs_coverage 为当前方法减同档覆盖的配对差。比较表中 values 表示该行估计，vsCoverage 表示相对同一算法以 5% 单窗覆盖排序的差。"
        "roc05 和 roc01 为固定横坐标的检出率，mean05 和 mean01 为分别从零到该处的平均检出率。CSV 使用比例，差值可以为负。"
        "完整交界并列、3,000 次重抽的种子、论文组摘要值见[排序记录](intro-order.json)。所有组合均保持物理参考，未从测试材料拟合系数。",""])
    return "\n".join(body)

def output():
    summary=load(SUMMARY)
    curves=load(SCORES)
    assert curves["files"][SUMMARY.name]==sha(SUMMARY.read_bytes())
    assert curves["replicates"]==3000
    decision=gate(summary["panels"])
    decision["sources"]={f.name:sha(f.read_bytes()) for f in [SUMMARY,SCORES,HERE/"intro_tables.py"]}
    return {DOC:report(summary,curves,decision),GATE:json.dumps(decision,indent=2,allow_nan=False)+"\n",
            RATES:fixed_csv(summary["panels"]),CURVES:curves_csv(summary["panels"],curves),
            FLOW:scope_csv(summary["flow"])}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    a=p.parse_args()
    if not __debug__ or a.record and any(f.exists() for f in (DOC,GATE,RATES,CURVES,FLOW)):
        p.error("Use assertions and leave existing results intact.")
    for file,text in output().items():
        if a.record:
            with file.open("xb") as f:
                f.write(text.encode())
        assert text.encode()==file.read_bytes()
        print("Checked",file.name,len(text.splitlines()),"lines.")
