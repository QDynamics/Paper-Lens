"""Cross-check the overlapping §50/51 panels and write the same-text version comparison."""
import argparse
import csv
import io

from intro_metrics import SCORES
from intro_review import ASTRO
from whole_input import BUDGETS, HERE, load
from whole_order import TARGET
from version_results import OUT, ALGORITHMS

ORDER=HERE/"version-order.csv"
ACTUAL=HERE/"version-rates.csv"
REPORT=HERE/"VERSION-SECTIONS.md"
TITLES={"cc-introduction-all":"CC 引言","cc-equal-all":"其中等窗数",
        "cc-introduction-quant":"CC 量子引言","cc-equal-quant":"其中量子等窗数",
        "cc-abstract-all":"CC 摘要","cc-abstract-quant":"CC 量子摘要",
        "aig":"AIGTxt","aig-equal":"AIGTxt 等窗数","field/"+ASTRO:"天体物理",
        "idm":"IDMGSP 独立组","pmc-early":"较早 PMC","pmc-later":"较晚 PMC"}
SIDES={"original":"原稿","reworded":"改写","mixed":"混合","generated":"独立起草"}

def confirm(values):
    # Repeated statistics use distinct bootstrap streams. Compare point estimates,
    # sample sizes and tie boundaries, not estimated confidence limits.
    prior=load(TARGET)["panels"]
    fresh=load(SCORES)["views"]
    assert set(values["panels"])==set(TITLES)
    seen=0
    for name,group in values["panels"].items():
        if not group["comparisons"]:
            assert name.startswith("pmc-") and len(group["arms"])==1
        for arm,r in group["comparisons"].items():
            a,b=group["arms"]["original"],group["arms"][arm]
            assert r["nRef"]==a["n"] and r["nAlt"]==b["n"]
            if a["n"]<a["offered"] or b["n"]<b["offered"]:
                continue
            if name.startswith("cc-"):
                p=prior[name[3:]]
                assert p["n"]==a["n"]==b["n"]
                measured=p["scores"]
            else:
                p=fresh[name][arm]
                assert p["referenceIDs"]==a["paperIDs"] and p["variantIDs"]==b["paperIDs"]
                measured=p["methods"]
            for k,v in r["methods"].items():
                if k in ("legacy","rank"):
                    continue
                assert v["points"]==measured[k]["points"]
                for metric,x in v["observed"].items():
                    assert x[0]==measured[k]["values"][metric][0]
                seen+=1
    return seen

def actual_csv(data):
    dest=io.StringIO()
    w=csv.writer(dest,lineterminator="\n")
    w.writerow(["group","side","beforeLegacy","common","oldAssessedWords","newCheckedWords","newTotalWords",
              "sameWordCount","newerFewer","absWordChange","method","budget","alerts","n","rate","lo","hi",
              "added","removed","both","neither","delta","deltaLo","deltaHi"])
    for key,v in data["panels"].items():
        for arm,t in v["arms"].items():
            one=[key,arm,t["offered"],t["n"],t["oldTokens"],t["newTokens"],t["available"],t["same"],
                 t["newerFewer"],t["totalAbsWordChange"]]
            w.writerow([*one,"legacy","coverage_ge_50",*t["old"],*([""]*7)])
            for k in ALGORITHMS:
                for p in BUDGETS:
                    r=t["checks"][k][p]
                    d=r["change"]
                    assert d["both"]+d["added"]==r["rate"][0]
                    assert d["both"]+d["lost"]==t["old"][0]
                    assert sum(d[s] for s in ("added","lost","both","neither"))==t["n"]
                    w.writerow([*one,k,p,*r["rate"],d["added"],d["lost"],d["both"],d["neither"],*d["difference"]])
    return dest.getvalue()

def order_csv(data):
    dest=io.StringIO()
    w=csv.writer(dest,lineterminator="\n")
    w.writerow(["group","variant","nOriginal","nVariant","paired","method","contrast","metric","value","low","high"])
    for key,v in data["panels"].items():
        for side,r in v["comparisons"].items():
            for m,d in r["methods"].items():
                for contrast in ("observed","minusOldCoverage","minusOldRank"):
                    for metric,x in d[contrast].items():
                        w.writerow([key,side,r["nRef"],r["nAlt"],int(v["paired"]),m,contrast,metric,*x])
    return dest.getvalue()

def ci(x):
    return f"{x[0]*100:+.1f} [{x[1]*100:+.1f}, {x[2]*100:+.1f}]"

def markdown(data,verified):
    p=data["panels"]
    offered=sum(t["offered"] for t in data["flow"].values())
    ready=sum(t["oldMeasured"] for t in data["flow"].values())
    body=["# 相同的完整章节，1.1 与 2.0 怎样比较","",
       "[方案](version-plan.md) · [原稿与变体的提示](version-rates.csv) · [排序及差值](version-order.csv) · "
       "[每项统计](version-results.json) · [命令](REPRODUCE.md)","",
       f"共核对 {offered:,} 份规范化原始输入的 SHA-256，使用[原版文件](baseline/files.json)逐份复算。"
       f"其中 {offered-ready:,} 份在旧版没有读数，包括未从论文定位出的空输入。"
       "这是输入次数，同一篇论文可有多版。CC 引言和 CC 摘要也有论文交集。"
       "下表均沿用第 50、51 节的门槛，再要求旧版同一输入可评估。"
       "IDMGSP 独立起草两组不配对，PMC 组只有原稿。","",
       "## 按各自设置，实际有多少提示","",
       "1.1 沿用历史分析的高亮覆盖至少 50% 判据。2.0 是 Physics 5% 档，摘要只取合适的单窗，引言检查整节覆盖。"
       "快速随应用一起使用。Desklib 和 Lukkinen 须另外安装。两代操作点的目标不同，比较同一误报水平见后表。"
       "各行的‘原可用’为加入 1.1 前该组已符合 2.0 比较条件的篇数。","",
       "| 材料 | 版本 | 原可用 | 共同分母 | 1.1 | 2.0 快速 | Desklib | Lukkinen | 同词数篇数 |",
       "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for key,label in TITLES.items():
        for side,r in p[key]["arms"].items():
            body.append("|"+"|".join([label,SIDES[side],str(r["offered"]),str(r["n"]),str(r["old"][0]),
                  *[str(r["checks"][k]["p05"]["rate"][0]) for k in ALGORITHMS],str(r["same"])])+"|")
    body.extend(["",
       "同词数指 1.1 计分的词数等于 2.0 此处可比的词数，仍可能分窗或遮蔽不同。"
       "合计词数、两档选择、同一稿件从一版转向另一版时的增减和 95% 区间都在[明细](version-rates.csv)。"
       "1.1 采用历史分析线。2.0 对引言的整节提示与一篇论文里至少一次高亮是两种事件。","",
       "## 只看排序能力","",
       "旧覆盖为 1.1 高亮比例，旧连续值为利用相同片段恢复的按词加权索引。后者作为对照，可以分辨旧读数连续化带来多少改善。"
       "以下给出 AUC。2.0 摘要取直接分数，引言的‘快速覆盖’取 5% 档标记覆盖。最后三列的引言用平均窗口百分位。"
       "均值只作排序，程序中的整节提示仍按覆盖。","",
       "| 材料 | 版本 | 旧覆盖 | 旧连续值 | 快速覆盖 | 快速连续值 | Desklib | Lukkinen |",
       "|---|---|---:|---:|---:|---:|---:|---:|"])
    def contrasts():
        for key,label in TITLES.items():
            for arm,r in p[key]["comparisons"].items():
                suffix="-mean" if p[key]["section"]=="introduction" else "-raw"
                yield label,arm,r["methods"],suffix
    for name,side,m,end in contrasts():
        forms=["legacy","rank","quick-p05",*[k+end for k in ALGORITHMS]]
        cells=[f"{m[k]['observed']['auc'][0]:.3f}" if k in m else "—" for k in forms]
        body.append("|"+"|".join([name,SIDES[side],*cells])+"|")

    body.extend(["","## 如果对原稿提示的比例相同","",
       "按同组经验 ROC 固定原稿提示率 5%，读改稿或独立起草的检出率。并列台阶线性插值。最后两列是 2.0 快速连续值分别减去两种旧读数，单位均为百分点。"
       "小样本、同分稿很多的情况下，不能指望实际设一个严格阈值就能复现插值的结果。","",
       "| 材料 | 对照 | 旧覆盖 % | 旧连续 % | 快速连续 % | 较旧覆盖差 [95%] | 较旧连续差 [95%] |",
       "|---|---|---:|---:|---:|---:|---:|"])
    for name,side,m,end in contrasts():
        method=m["quick"+end]
        cells=[f"{m[k]['observed']['roc05'][0]*100:.1f}" for k in ["legacy","rank","quick"+end]]
        body.append("|"+"|".join([name,SIDES[side],*cells,ci(method["minusOldCoverage"]["roc05"]),
                                         ci(method["minusOldRank"]["roc05"])])+"|")
    body.extend(["","## 哪些稿件实际进入了统计","",
        "以下从输入开始计数。‘2.0 至少一窗’指快速检查有可比位置。这个条件比进入上述整节对照宽松。"
        "两段长度相等并不保证它们包含相同单词。原版不分部位，2.0 调用的角色和可评估条件由前两节决定。","",
        "| 原材料 | 份数 | 空输入 | 1.1 有分 | 2.0 至少一窗 | 1.1 计分词 | 2.0 可比词 | 2.0 总词 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"])
    for raw,v in data["flow"].items():
        body.append("|"+"|".join([raw,*[str(v[k]) for k in ("offered","empty","oldMeasured","oneOrMore",
                                                            "oldTokens","newComparable","tokens")]])+"|")
    body.extend(["",
        f"在旧版没有进一步减少成对分母的组中，核对了 {verified} 份组合的 2.0 读数，"
        "与前两节已有记录的五项点估计和交界并列计数相符。独立随机种子下的重抽区间允许差异。"
        "从同一输入恢复的每个版本，均以同一组抽样权重计算差。CC 和 AIGTxt 按文稿配对，IDMGSP 独立两组各自重抽。"
        "全部按 3,000 次百分位重抽，固定原参照，未估计重新定线和多次选择的不确定性。","",
        "CSV 中 legacy 与 rank 为两项旧读数，raw 为单窗摘要，p05、p01 为两档高亮覆盖，mean 为引言均值。"
        "roc05、roc01 表示在相应同误报率处的检出，mean05、mean01 为从零到该处检出率的平均值。每项都有原值与相对两项旧读数的差值，"
        "以比例为单位。除了各自固有设置的实测次数，本报告中的排序、并列拆分和标准化结果都只适用于回顾性分析。",""])
    return "\n".join(body)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    a=p.parse_args()
    if not __debug__ or a.record and any(f.exists() for f in (REPORT,ORDER,ACTUAL)):
        p.error("Keep previous results and assertions.")
    d=load(OUT)
    seen=confirm(d)
    for f,v in [(REPORT,markdown(d,seen)),(ORDER,order_csv(d)),(ACTUAL,actual_csv(d))]:
        if a.record:
            with f.open("xb") as stream:
                stream.write(v.encode())
        assert f.read_bytes()==v.encode()
        print(f.name,len(v.splitlines()),"lines checked.")
