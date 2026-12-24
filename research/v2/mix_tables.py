"""§53. Summarize the phrase match experiment without releasing the texts."""
import argparse
import csv
from io import StringIO
from mix_metrics import TARGET, GROUPS, ALGORITHMS, STEPS, STATS, ITEMS, LENGTHS, BUDGETS, HERE, load

NAMES = dict(zip(GROUPS, ("全部三稿", "共同组", "等窗数", "天体物理"), strict=True))
LABEL = {"quick":"快速", "desklib":"Desklib", "luca":"Lukkinen"}


def disk(data):
    f = StringIO()
    sheet = csv.writer(f, lineterminator="\n")
    sheet.writerow(["panel", "n", "length", "budget", "engine", "review", "comparable", "hasAB",
        "groupEligible", "aboveGroup", "withFlag", "anyB",
        *[a+"_"+b for a in ("all", "comparable", "flag", "windows") for b in ITEMS],
        "expectedB", *[a+"_"+b for a in STATS for b in ("value", "lo", "hi", "validDraws")]])
    for name, group in data["panels"].items():
        for length, checks in group["checks"].items():
            for p, d in checks.items():
                for k, methods in d["results"].items():
                    for step, v in methods.items():
                        assert all(0 <= a <= b <= c for a, b, c in zip(v["flagged"], d["common"], d["complete"], strict=True))
                        assert sum(v["flagWindows"]) <= d["windows"]
                        assert 0 <= v["anyB"] <= v["withFlag"] <= v["groupEligible"] <= group["n"]
                        assert v["aboveGroup"] is None if step == "flag" else v["withFlag"] <= v["aboveGroup"] <= v["groupEligible"]
                        vals = [v["statistics"][m] for m in STATS]
                        sheet.writerow([name, group["n"], length, p, k, step, d["comparable"], d["usableBoth"],
                            v["groupEligible"], v["aboveGroup"], v["withFlag"], v["anyB"],
                            *d["complete"], *d["common"], *v["flagged"], *v["flagWindows"], v["counts"]["expectedB"],
                            *[s[j] for s in vals for j in ("value", "lo", "hi", "validDraws")]])
    assert f.getvalue().count("\n") == 1 + len(GROUPS)*len(LENGTHS)*len(BUDGETS)*len(ALGORITHMS)*len(STEPS)
    return f.getvalue()


def pct(v):
    if v is None:
        return "—"
    return f"{v*100:.1f}"


def interval(info):
    return pct(info["value"])+" ["+pct(info["lo"])+", "+pct(info["hi"])+"]"


def report(data):
    panels = data["panels"]
    def item(key="aig", k=10, p="p05"):
        return panels[key]["checks"][str(k)][p]
    main = item()
    out = ["# 混合稿中的高亮落在哪里", "",
        "[主报告](REPORT.md) · [比较方案](PROTOCOL.md) · [分母、窗口和区间](mix-local.csv) · [全部记录](mix-local.json) · [复现](REPRODUCE.md)", "",
        "把同题三份材料并排。A 是参考原稿，B 是改写稿，C 是混合稿。先只看用词，标出 C 中能在 A 或 B 找到的连续词段。再单独检查 C 的高亮。"
        "三个检测器在给 C 计分时都没有拿到用于核对的其他两稿。匹配表来自作者手上可能有的版本信息。它不提供词级作者标签。", "",
        "下文把**只与 B 形成长串的词**简称为 B 匹配词，A 同理。同一个词可以在三份文稿里都出现，判定看它所在的连续序列。"
        "大小写敏感，以应用中实际可见的正文词为准。同段可以跨句，不能跨段。标点、公式和词间符号需另看。两个匹配串重叠的词可能同时有两项匹配。", "",
        "## 一　多少位置可以核对", "",
        "| 材料 | 三稿组数 | 连续词 | 仅 A | 仅 B | 共有 | 都没有 | 共同可比词 | 兼有两类可比位置的稿件 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for key in GROUPS:
        for length in LENGTHS:
            d = item(key, length)
            z, a, b, common = d["complete"]
            out.append(f"|{NAMES[key]}|{panels[key]['n']}|{length}|{a}|{b}|{common}|{z}|{sum(d['common'])}|{d['usableBoth']}|")
    out += ["", "AIGTxt 的所有 3,607 组都保留。共同组要求第 51 节三份文本均可比较，排重后有 2,422 组。"
           "等窗数和天体物理是共同组的子集，组间不能相加。长串要求越严格，共有词也可能转入单边匹配。"
           "上表四种位置覆盖全部混合稿正文词，后两列再限制于三法有同一位置的检测窗口。"
           "独立查看两份参考时，共有词能同时找到 A 和 B 的对应位置。每个位置在四分类汇总中只计一次。", "",
           "## 二　在相同审阅量下，比在同一篇内抽查多找到多少", "",
           "每篇只取仅 A 和仅 B 位置。高亮包含的 B 匹配词除以高亮包含的两类总数，称为精确率。"
           "除以全部可比 B 匹配词，称为召回率。F1 是二者的调和平均。"
           "这三项都只衡量词串重合。共有和无匹配的位置尚不能归属，单列在 CSV。", "",
           "对每篇，设其中可比的仅 A 和仅 B 位置数分别为 a 和 b，高亮里这两类共 h 个。"
           "同篇均匀抽取 h 个可判位置，期望找到 h × b / (a + b) 个仅 B 位置。无可判位置的稿件贡献零。"
           "按篇求期望再汇总，保持相同的复核词数。实测与这个期望的召回差按论文重抽 3,000 次，给出 95% 区间。"
           "人工阅读一般会看完整句段，均匀抽词只是位置对照。", "",
           "| 共同组，十词 | 档 | 提示窗 | 含两类的提示窗 | 高亮仅 A | 高亮仅 B | 精确率 % | 召回率 % | F1 % | 抽查召回 % | 召回差，百分点 [95%] |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for tag, p in (("5%", "p05"), ("1%", "p01")):
        for key, choices in item(p=p)["results"].items():
            r = choices["flag"]
            s = r["statistics"]
            a, b = r["flagged"][1:3]
            cells = [LABEL[key], tag, str(sum(r["flagWindows"])), str(r["flagWindows"][3]), str(a), str(b),
                *[pct(s[t]["value"]) for t in ("precisionB", "recallB", "f1B", "randomRecallB")], interval(s["recallGain"])]
            out.append("|"+"|".join(cells)+"|")
    out += ["", "## 三　如果先按整节筛选", "",
         "以下为十词、5% 档。第一列直接读窗口。后两组先要求整节覆盖或均值越线，之后仍然只核对越线窗。"
         "整节过线不代表每一处都有高亮。三种方案共享上文可比词分母。", "",
         "| 材料 | 方法 | 直接读窗召回 % | 整节覆盖越线篇数 | 其中有高亮 | 召回 % | 整节均值越线篇数 | 其中有高亮 | 召回 % |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name in GROUPS[1:]:
        for k, records in item(name)["results"].items():
            cells = [NAMES[name], LABEL[k]]
            for method in STEPS:
                r = records[method]
                if method != "flag":
                    cells.extend([str(r["aboveGroup"]), str(r["withFlag"])])
                cells.append(pct(r["statistics"]["recallB"]["value"]))
            out.append("|"+"|".join(cells)+"|")
    a = main["results"]["desklib"]
    window = a["flag"]
    mean = a["meanThenFlag"]
    out += ["", f"在共同组中，Desklib 的整节均值越线 {mean['aboveGroup']} 篇，其中 {mean['withFlag']} 篇另有实际高亮。"
          f"若只读这些窗，B 匹配词召回从 {pct(window['statistics']['recallB']['value'])}% 降为 {pct(mean['statistics']['recallB']['value'])}%。"
          "读稿时宜直接检查每一处有争议的修改。查看重合位置需要拿到原稿和改写稿，正文扫描只需要当前稿。", "",
          "## 四　记录和限制", "",
          "检测窗口常横跨两种匹配，不能据此推断窗中的每个词。不同设置下的审阅量各不相同，方法间的原稿提示率也不同。"
          "例如 5% 档下，Lukkinen 对共同组的原稿整节覆盖提示 165/2,422，高于目标。不能只按 B 匹配召回挑检测器。"
          "即使当前稿与一份旧稿逐字相同，也可能同引自别处或共享本领域固定表达。没有用重合序列更新模型或阈值。", "",
          "CSV 的 all、comparable、flag 表示全部位置、三法可比位置和高亮位置。none、a、b、shared 分别表示都没有、仅 A、仅 B 和共有。"
          "windows 统计高亮窗，其中 shared 指同窗含有 A、B 两种单边位置。allRecallB 的分母包含三法没有共同窗口的 B 匹配词。"
          "区间按各组论文重抽，无定义的比率保留为空，validDraws 为实际可算次数。", "",
          "当前稿位置用 [JavaScript](mix-positions.cjs) 和独立的 [Python 元组匹配](mix_positions.py) 复核。"
          "两者共用应用的分词边界，Python 另从原始 UTF-16 区间读出每词。"
          "后者不验证分词本身是否符合作者的意思。"
          "除了无正文的匹配类别，完整校验仍需要原始三稿。", ""]
    return "\n".join(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", action="store_true")
    a = p.parse_args()
    data = load(TARGET)
    outputs = {"mix-local.csv": disk(data), "MIX-LOCATION.md": report(data)}
    if not __debug__ or a.record and any((HERE/s).exists() for s in outputs):
        p.error("Do not overwrite existing records or disable checks.")
    for name, value in outputs.items():
        path = HERE/name
        if a.record:
            with path.open("xb") as f:
                f.write(value.encode())
        assert path.read_bytes() == value.encode()
        print("Checked", name, len(value.splitlines()), "lines.")
