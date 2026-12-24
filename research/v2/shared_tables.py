"""Cross-check the archived paired grids and export counts and rank differences."""
import argparse
import csv
import io
import json
from cutoff_inputs import HERE, read
from cutoff_tables import title
from second_read import TAGS
from shared_eval import REPORT, decide
from shared_math import NAMES, RANK, METRICS

ARTICLE = HERE/"SHARED-BUDGET.md"
RATES = HERE/"shared-rates.csv"
ORDER = HERE/"shared-order.csv"


def label(k):
    return TAGS[k] if k in TAGS else title(k)


def check(data):
    keys = data["groups"]
    assert len(keys) == 23 and data["bootstrap"] == 3000
    assert data["criteria"] == decide(keys)
    assert not any(g["necessaryConditions"] for g in data["criteria"].values())
    for k,r in keys.items():
        n = r["originals"]
        assert r["variants"] == n and r["calibrationHashesSharedWithTest"] == 0
        for p,den in [("p05",20),("p01",100)]:
            d = r["results"][p]
            a = d["counts"]
            expected = all(x+1>=2*den for x in r["calibration"])
            assert list(a) == list(NAMES if expected else NAMES[:-1])
            assert (d["thresholds"]["shared"] is not None) == expected
            for arm in ("reference","variant"):
                for _,z in a.items():
                    assert round(z[arm]["count"]/n,9)==z[arm]["estimate"]
                def channels(name):
                    grid = d["pairedGrids"][name]
                    if arm=="reference":
                        return list(map(sum,grid))
                    return list(map(sum,zip(*grid,strict=True)))
                neither,l,d_only,both = channels("published")
                assert neither+l+d_only+both==n
                assert l+both==a["publishedL"][arm]["count"]
                assert d_only+both==a["publishedD"][arm]["count"]
                assert n-neither==a["publishedEither"][arm]["count"]
                if not expected:
                    assert "shared" not in d["pairedGrids"]
                    continue
                f = a["shared"]
                assert n-channels("shared")[0] == f[arm]["count"]
                assert f["delta"]["publishedEither"][arm]["gain"]==0
                for m in NAMES[:-1]:
                    delta = f["delta"][m][arm]
                    assert delta["gain"]+delta["loss"]+delta["neither"]+delta["both"]==n
                    assert delta["gain"]+delta["both"]==f[arm]["count"]
                    assert delta["loss"]+delta["both"]==a[m][arm]["count"]
                    assert delta["estimate"]==round((delta["gain"]-delta["loss"])/n,9)
        for m in ("rawD","rawL"):
            for metric in METRICS:
                t = r["ranking"]
                assert abs(t["minTail"][metric][0]-t[m][metric][0]-t["delta"][m][metric][0])<2e-9
    z = keys["idm-quant-introduction120"]["results"]["p05"]["counts"]
    assert [[z[m][a]["count"] for a in ("reference","variant")] for m in NAMES] == [
        [3,96],[12,35],[13,106],[3,96],[8,30],[7,82]]


def columns(x):
    return [x["estimate"],*x["sameCut"],*x["recalibrated"]]


def tabulate(groups):
    rates = io.StringIO(newline="")
    ranks = io.StringIO(newline="")
    rt = csv.writer(rates,lineterminator="\n")
    rk = csv.writer(ranks,lineterminator="\n")
    suffix = "estimate fixed_lo fixed_hi refit_lo refit_hi".split()
    rt.writerow(["group","study","pairs","calibration_sizes","budget","rule","arm","state","count",*suffix,
                 "shared_gain","shared_loss","shared_both","shared_neither",*["shared_minus_"+v for v in suffix]])
    rk.writerow(["group","study","pairs","score","metric","estimate","low","high",
                 "minTail_minus_score","low_delta","high_delta"])
    for k,r in groups.items():
        n = r["originals"]
        tags = [k,r["study"],n]
        for budget, settings in r["results"].items():
            size = "+".join(map(str,r["calibration"]))
            table = settings["counts"]
            for m in NAMES:
                for arm in ("reference","variant"):
                    row = [*tags,size,budget,m,arm]
                    if m not in table:
                        rt.writerow([*row,"insufficient",*([None]*15)])
                        continue
                    x = table[m][arm]
                    cmp = [None]*9
                    if m != "shared" and "shared" in table:
                        d = table["shared"]["delta"][m][arm]
                        cmp = [d["gain"],d["loss"],d["both"],d["neither"],*columns(d)]
                    rt.writerow([*row,"available",x["count"],*columns(x),*cmp])
        for m in RANK:
            for metric in METRICS:
                delta = None if m=="minTail" else r["ranking"]["delta"][m][metric]
                rk.writerow([*tags,m,metric,*r["ranking"][m][metric],*(delta or [None]*3)])
    out = []
    for stream, size in [(rates,552),(ranks,207)]:
        data = stream.getvalue()
        records = list(csv.reader(io.StringIO(data)))
        assert len(records)==1+size and all(len(row)==len(records[0]) for row in records)
        out.append(data)
    return out


def percent(x):
    return f"{x*100:.1f}"


def show(x):
    return f"{100*x[0]:+.1f} [{x[1]*100:+.1f}, {x[2]*100:+.1f}]".replace("-","−")


def table(groups, b, names):
    header = ["| 任务 | 配对数 | D 原线 | L 原线 | 原线任一 | D 校正 | L 校正 | 共用预算 | 共用原稿提示 % |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k in names:
        r = groups[k]
        z = r["results"][b]["counts"]
        def pair(m):
            if m not in z:
                return "—"
            return f'{z[m]["reference"]["count"]} / {z[m]["variant"]["count"]}'
        rate = "—" if "shared" not in z else percent(z["shared"]["reference"]["estimate"])
        header.append("|"+"|".join([label(k),str(r["originals"]),*map(pair,NAMES),rate])+"|")
    return header

def render(groups):
    common = [k for k in groups if groups[k]["study"] == 49]
    special = [k for k in groups if groups[k]["study"] == 41]
    select = ["idm-edit-introduction120","idm-quant-introduction120","aig-edit-introduction120",
              "aig-mixed-introduction120","idm-edit-abstract0","abstract/quantum/test/polish",
              "figure/all","figure/cue","matched-introduction120","matched-figure120"]
    lines = [
        "# 同一段论文用两款分类器检查，怎样计算误报",
        "",
        "[预先写下的比较规则](shared-plan.md) · [各项计数和区间](shared-rates.csv) · [同误报排序](shared-order.csv) · [全部统计](shared-budget.json) · [复算](REPRODUCE.md)",
        "",
        "**两款都看时，原稿误报会增加。把同一个目标各分一半，又可能少找出改写。** 在 146 对量子引言开头中，两款各用原来的 5% 档，任一越线就复核，会标记 13 份原稿、106 份改写。共用 5% 后分别是 7 份和 82 份。同批 Desklib 的原线只标记 3 份原稿，找到 96 份改写。",
        "",
        "按预先约定的条件，摘要、引言和图段均未通过。应用保留两套读数。作者若想知道同一句为何出现不同提示，可用[两份报告对照](../../docs/Compare.html)回看原分、参考线和位置。下列共用预算只用于研究。",
        "",
        "## 先看实际会提示几篇",
        "",
        "每格为原稿提示数 / 变体检出数，两臂的分母相同。D 为 Desklib，L 为 Lukkinen。“原线”沿用对应研究的阈值。“校正”把有限校准样本也算在内，每款独立使用整个预算。“共用预算”采取同样的有限样本规则，两款各用一半，任一越线则提示。",
        "",
        "### 论文里的实际用途，5% 目标",
        "",
        "沿用[第 49 节](SECOND-READ.md)的全部成对可比样本。引言和图段取 120 个正文词，摘要按原实验的有效长度。校准取两个来源各自的界线，再用更严格的一条。引言和图段有 1,000 份一般参考、160 份角色参考。摘要有 1,862 份和 198 份。",
        "",
        *table(groups,"p05",common),
        "",
        "在 2,712 对改写引言中，共用预算相对校正 D 少提示 1 份原稿，但少检出 241 份改写。两种设置的原稿提示可能落在不同论文上。在 3,085 份混合稿中，共用预算相对校正 L 新找到 138 份，也漏掉了先前能找到的 130 份。平均改进只有 8 份。三组各 40 篇的同题起草属于本次开发会话，摘要、引言和图解读分别漏掉 37、39 和 38 份。",
        "",
        "### 分学科摘要与带图号的正文，5% 目标",
        "",
        "沿用[第 41 节](CALIBRATION.md)各领域或图段的专项定线，不能把这里的数当作默认 Physics 的读数。图段两臂取同篇论文的不同位置，解读线索组是子集。图注和独立图像描述不在这组里。第 41 节两组引言只比较统计法，没有同一面板的双组件分数，另用上表引言组。",
        "",
        *table(groups,"p05",special),
        "",
        "量子主测润色比单独用 L 少检出 27 份。较晚量子润色对应的原稿报 27/535，略高于 5%。正文带图号组中，共用预算较校正 D 多检出 8 份，差值区间覆盖零。只看有解释线索的 249 篇，原稿报警为 16/249，已超过目标。没有将几个任务中各自最高的指标拼成一个检测率。",
        "",
        "## 同一预算与同一实测误报率",
        "",
        "前两列是固定 5% 目标下，共用预算相对两个校正单项的检出差。后两列看排序，把同一测试组的原稿提示率都取在 5% 处再比较。单位为百分点，方括号为按论文配对重抽 3,000 次的 95% 区间。正值表示共用方法多检出。两种比较可以给出不同方向。",
        "",
        "| 任务 | 固定目标比 D | 固定目标比 L | 同误报比 D | 同误报比 L |",
        "|---|---:|---:|---:|---:|"]
    for k in select:
        r = groups[k]
        d = r["results"]["p05"]["counts"]["shared"]["delta"]
        def delta(m):
            x = d["finite"+m]["variant"]
            return show([x["estimate"],*x["recalibrated"]])
        row = [label(k),delta("D"),delta("L"),*(show(r["ranking"]["delta"]["raw"+m]["at05"]) for m in ("D","L"))]
        lines.append("|"+"|".join(row)+"|")
    lines.extend([
        "",
        "在 868 对摘要中，共用方案在固定参考线下比校正 L 多找到 128 份改写，原稿提示也从 4 增到 21。把两者都放在同一实测 5% 原稿误报率处重新看，共用排序反而低约 9.6 个百分点。这里按并列分块线性插值，垂直跳跃取上端，每次只重抽测试论文。插值不提供新的运行阈值。",
        "",
        "## 1% 目标能否计算",
        "",
        "每款分 0.5% 时，校准组至少需要 199 份原稿。上文第一张表的 9 组都有一个较小参考组，仅 160 或 198 份，无法给出共用预算。记为未评估。单项 1% 目标只需 99 份，另列在 CSV。其余组如下。",
        "",
        *table(groups,"p01",special),
        "",
        "## 怎样复核",
        "",
        "对同一款分类器，统计原稿校准分数中有多少不低于本次值。给这个数和校准稿总数各加 1，再相除。多组参考取较大比例。单独使用一款时，比例不超过总预算就提示。共用时，任一比例不超过总预算的一半才提示。等效实现按得分降序取第 ⌊(n + 1) × 单路预算⌋ 个值，待测分数必须严格大于该值。若序号为 0，就没有可用的参考线。",
        "",
        "例如 160 份原稿和 2.5% 单路目标要取第 4 高的值，校准组内至多 3 份严格超过。对与校准稿可交换的另一个原稿，其在 161 个位置中的名次对称，同分按保守方向处理，所以单路越线的边际概率至多 4/161。两路任一越线的上界相加，无需假设两路独立。若换了学科、时期或写作任务，原稿与校准样本未必可交换。实际原稿提示可以超过目标。这里不控制同时查看许多段落时的整篇误报。",
        "",
        "固定设置的区间对校准稿和成对测试稿各自独立重抽，各方法共用相同索引。CSV 中 fixed 只重抽测试论文，refit 另外重抽校准并重定界，不训练分类器。原始两条分数与两路参考比例中较小者的相反数是三个连续排序输入。排序文件同时列出 AUC、5% 及 1% 目标的检出插值。重复使用的原稿、子组和写作任务不能相加，区间也未对多项比较调整。",
        "",
        "23 组均用已存的实际读数重放，先核对既往校准与判定。每组校准与测试原始送检文本哈希的交集为零。旧一般参考缺少可还原的论文编号，只能用原始记录键核对，无法排除同论文不同段、未知训练文本或混入的编辑。原稿和变体都采用各自提供的标签。此前已查看过这些实验的部分结果。本次没有新增独立盲测或任何模型调用。"])
    return "\n".join(lines)+"\n"


def main(record=False):
    data = read(REPORT)
    check(data)
    groups = data["groups"]
    rates, order = tabulate(groups)
    for path,s in ((ARTICLE,render(groups)),(RATES,rates),(ORDER,order)):
        if record:
            with path.open("x",encoding="utf8",newline="\n") as f:
                f.write(s)
        assert path.read_text(encoding="utf8")==s,path
    print("Verified 23 groups, 552 operating rows, 207 ranking rows and the budget summary.")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    if not __debug__:
        p.error("Use assertions.")
    main(p.parse_args().record)
