"""Joint *observed* decisions, with no assumption of independent classifiers or new fitting."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import csv
import gzip
import io
import json
import math

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "results"
BUDGETS = ("p05", "p01")
LOCAL = ("desklib", "luca")
SEED, DRAWS = 202612240523, 5000
TAGS = {
    "idm-edit-introduction120": "IDMGSP 引言开头",
    "idm-quant-introduction120": "其中 quant-ph 引言",
    "idm-edit-abstract0": "IDMGSP 完整摘要",
    "idm-quant-abstract0": "其中 quant-ph 摘要",
    "aig-edit-introduction120": "AIGTxt 重述",
    "aig-mixed-introduction120": "AIGTxt 混合",
    "matched-abstract0": "同题摘要",
    "matched-introduction120": "同题引言开头",
    "matched-figure120": "同题图解读"
}
# The three bits are the ordinary quick comparison, Desklib, and Lukkinen.
# Keep all eight cells even when several are zero.
TESTS = {
    "quick": lambda x: bool(x & 4),
    "desklib": lambda x: bool(x & 2),
    "luca": lambda x: bool(x & 1),
    "localEither": lambda x: bool(x & 3),
    "localBoth": lambda x: (x & 3) == 3,
    "localNeither": lambda x: (x & 3) == 0,
    "desklibOnlyOfTwo": lambda x: (x & 3) == 2,
    "lucaOnlyOfTwo": lambda x: (x & 3) == 1,
    "anyOfThree": lambda x: bool(x),
    "missedByThree": lambda x: x == 0,
    "additionalLocal": lambda x: 0 < x < 4,
    "quickOnly": lambda x: x == 4
}

def load(path):
    return json.loads(path.read_bytes())

def ident(data):
    return sha256(json.dumps(data, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()

def wilson(k, n):
    assert 0 <= k <= n
    if not n:
        return [0, 0, None, None, None]
    p = k / n
    z = 1.959963984540054
    denom = 1 + z**2/n
    center = (p + z*z/(2*n))/denom
    half = z/denom * math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return [k, n, p, 0 if k == 0 else max(0, center-half), 1 if k == n else min(1, center+half)]

def quick(role):
    return "rank" if role == "abstract0" else "contrast"

def thresholds(role, p):
    ref = load(ROOT / "lib/budgets.json")["abstract" if role == "abstract0" else "body"]
    phys = load(ROOT / "lib/physics-guard.json")[role]
    return {m: max(ref[m][p], phys[m][p]) for m in (quick(role), *LOCAL)}

def archived():
    inputs = load(OUT / "transfer-input.json")
    summaries = load(OUT / "transfer.json")["screened"]
    stages = load(HERE / "second-scope.json")["panels"]
    groups = defaultdict(dict)
    with gzip.open(OUT / "transfer-scores.jsonl.gz", "rt", encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            role = r["section"] + str(r["size"])
            if r["set"] not in ("idm", "aig") or role not in ("abstract0", "introduction120"):
                continue
            assert r["complete"] == (not r["luca_clip"] and not r["desklib_clip"])
            if not r["complete"] or not r["clean"]:
                continue
            group = groups[r["set"], role, r["origin"]]
            assert r["paper"] not in group
            group[r["paper"]] = r
    for name in TAGS:
        if name.startswith("matched-"):
            continue
        source, variant, role = name.split("-")
        a, b, c = [groups[source, role, k] for k in ("original", "reworded", "mixed")]
        shared = a.keys() & b.keys()
        if source == "idm":
            assert inputs["idm"]["groups"] == 5000
            assert all(a[x]["edit"] == b[x]["edit"] and a[x]["part"] == b[x]["part"] for x in shared)
            total = sum(n for k,n in inputs["idm"]["paraphraseCheck"].items()
                        if k.startswith(("abstract" if role == "abstract0" else "introduction") + " edited "))
            shared = {x for x in shared if b[x]["edit"]}
            if variant == "quant":
                shared = {x for x in shared if b[x]["domain"] == "quant-ph"}
                total = stages[name]["initial"]
            v = b
        else:
            shared &= c.keys()
            v = b if variant == "edit" else c
            total = inputs["aig"]["groups"]
        audit = stages[name]
        assert audit["initial"] == total and audit["paired"] == len(shared)
        assert ident(sorted(shared)) == audit["pairedIDs"]
        assert total - len(shared) == sum(audit[k] for k in (
            "lengthExcluded","duplicateOrOverlapExcluded","clippedExcluded"))
        rec = summaries[name]
        assert rec["paired"] and len(shared) == rec["h"] == rec["g"]
        yield name, role, total, [(a[k], v[k]) for k in sorted(shared)], rec["methods"]

def matched():
    src = json.loads(gzip.decompress((OUT / "matched-scores.json.gz").read_bytes()))
    report = load(OUT / "matched-evaluation.json")
    assert src["bounds"] == report["bounds"]
    for target in ("abstract", "introduction", "figure"):
        path = "app" if target == "abstract" else "equal"
        role = target + ("0" if target == "abstract" else "120")
        pairs = []
        for block in src["results"]:
            pair = []
            for arm in ("original", "generated"):
                x, = [v for v in block["cells"] if (v["origin"], v["target"], v["path"]) == (arm, target, path)]
                assert x["paper"] == block["paper"] and x["status"] == "ok" and x["role"] == role
                assert all(not x[m]["clipped"] for m in LOCAL)
                assert x["n"] == (x["words"] if target == "abstract" else 120)
                r = {k:x[k] for k in ("paper", "hash", "n")}
                r[quick(role)] = x["base"]
                r.update({m:x[m]["margin"] for m in LOCAL})
                pair.append(r)
            pairs.append(tuple(pair))
        rec = report["all"][path]["roles"][target]
        assert len(pairs) == rec["compared"] == 40
        yield "matched-" + role, role, 40, pairs, rec["methods"]

def analyze(pairs, cut, history, p, same_source):
    n = len(pairs)
    assert n and len({a["paper"] for a,b in pairs}) == n
    assert all(a["paper"] == b["paper"] for a,b in pairs)
    assert all(math.isfinite(row[m]) for pair in pairs for row in pair for m in cut)
    assert list(cut)[1:] == list(LOCAL)

    def decision(row):
        return sum(1 << (2-i) for i,m in enumerate(cut) if row[m] > cut[m])

    masks = [(decision(a),decision(b)) for a,b in pairs]
    # Check names, direction, strictness, and both archived marginal distributions
    # before interpreting the new joint counts. Do not depend on row order in the scores.
    for bit, (engine, t) in zip((4,2,1), cut.items(), strict=True):
        stored = history[engine][p if same_source else "physics-"+p]
        assert stored["cutoff" if same_source else "t"] == t, (engine,t,stored)
        for i,key in enumerate(("fpr","tpr")):
            assert stored[key][:2] == [sum(bool(pair[i]&bit) for pair in masks), n], (engine,key,n)

    table = Counter(masks)
    grid = [[table[i,j] for j in range(8)] for i in range(8)]
    totals = [sum(x[arm]["n"] for x in pairs) for arm in (0,1)]
    out = dict(thresholds=cut, pairedCodes=grid, evaluatedWords=totals)
    for i, key in enumerate(("reference", "variant")):
        hist = Counter(m[i] for m in masks)
        counts = [hist[x] for x in range(8)]
        assert sum(counts) == n
        if i:
            assert counts == [sum(x) for x in zip(*grid, strict=True)]
        else:
            assert counts == [sum(x) for x in grid]
        missed = sum(counts[:4])
        out[key] = dict(cells=counts, givenNoQuick={
            "desklib":wilson(counts[2]+counts[3],missed),
            "luca":wilson(counts[1]+counts[3],missed),
            "either":wilson(sum(counts[1:4]),missed),
            "both":wilson(counts[3],missed),
            "neither":wilson(counts[0],missed)})
    results = {}
    for rule, fn in TESTS.items():
        # Resampling discordant outcomes is equivalent to resampling entire pairs
        # for this statistic. Use the same seed per rule so order cannot affect results.
        c = Counter((fn(a),fn(b)) for a,b in masks)
        u, v = c[True,False], c[False,True]
        a, b = u+c[True,True], v+c[True,True]
        z = np.random.default_rng(SEED).multinomial(n, [u/n,v/n,(n-u-v)/n], size=DRAWS)
        left, right = np.quantile((z[:,1]-z[:,0])/n, [.025,.975])
        results[rule] = dict(reference=wilson(a,n), variant=wilson(b,n),
            referencePer1000=1000*a/totals[0],
            referenceOnly=u, variantOnly=v, bothForms=c[True,True], neitherForm=c[False,False],
            pairedDifference=[(v-u)/n, float(left), float(right)])
        assert a == sum(out["reference"]["cells"][k] for k in range(8) if fn(k))
        assert b == sum(out["variant"]["cells"][k] for k in range(8) if fn(k))
    for key in ("reference","variant"):
        count = lambda k: results[k][key][0]
        assert count("quick") + count("additionalLocal") == count("anyOfThree")
        assert count("localBoth") + count("localEither") == count("desklib") + count("luca")
        assert count("additionalLocal") == out[key]["givenNoQuick"]["either"][0]
        assert count("localEither") + count("localNeither") == n
    out["measurements"] = results
    return out

def compute():
    files = [ROOT/"lib"/s for s in ["budgets.json","physics-guard.json"]]
    files += [OUT/s for s in ("transfer-input.json", "transfer-scores.jsonl.gz", "transfer.json",
                             "matched-scores.json.gz", "matched-evaluation.json")]
    files.append(HERE/"second-scope.json")
    panels = {}
    for name, role, total, rows, history in [*archived(), *matched()]:
        # Keep fingerprints of the paired inputs in addition to the two
        # source score files. Different origins and nested panels can overlap.
        fingerprints = [ident(sorted((p[i]["paper"],p[i]["hash"]) for p in rows)) for i in (0,1)]
        assert all((80<=v["n"]<=360 if role=="abstract0" else v["n"]==120) for pair in rows for v in pair)
        r = panels[name] = dict(role=role, available=total, compared=len(rows), fingerprints=fingerprints)
        for p in BUDGETS:
            r[p] = analyze(rows, thresholds(role,p), history, p, name.startswith("matched-"))
        for i in ("reference","variant"):
            for engine in ["quick","desklib","luca","localEither","localBoth","anyOfThree"]:
                assert r["p01"]["measurements"][engine][i][0] <= r["p05"]["measurements"][engine][i][0]
    assert list(panels) == list(TAGS)
    a, b = (panels["aig-"+k+"-introduction120"] for k in ("edit","mixed"))
    assert a["fingerprints"][0] == b["fingerprints"][0]
    for p in BUDGETS:
        assert a[p]["reference"] == b[p]["reference"]
    return dict(version=1, seed=SEED, pairedDraws=DRAWS, sourceHashes={
                path.relative_to(ROOT).as_posix():sha256(path.read_bytes()).hexdigest() for path in files},
        bits={"4":"quick","2":"desklib","1":"luca"}, rows="reference code 0..7", columns="variant code 0..7",
        rateFields=["count","n","rate","Wilson 95 low","Wilson 95 high"],
        pairedDifference="variant rate minus reference rate, lower and upper pair bootstrap percentiles",
        experiments=panels)

def spreadsheet(data):
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["group","budget","rule","paired_n","ref_words","variant_words","ref_alerts","ref_rate",
                "ref_lo","ref_hi","ref_events_per_1k","variant_alerts","variant_rate","variant_lo","variant_hi",
                "only_ref","only_variant","both_versions","neither_version","diff","paired_lo","paired_hi"])
    for group,item in data["experiments"].items():
        for p in BUDGETS:
            for rule,r in item[p]["measurements"].items():
                a,b = r["reference"],r["variant"]
                w.writerow([group,p,rule,a[1],*item[p]["evaluatedWords"],a[0],*a[2:],r["referencePer1000"],
                            b[0],*b[2:],r["referenceOnly"],r["variantOnly"],r["bothForms"],r["neitherForm"],
                            *r["pairedDifference"]])
    return out.getvalue()

def overview(data):
    def both(results, rule):
        r = results[rule]
        return str(r["reference"][0])+" / "+str(r["variant"][0])
    def fraction(x):
        if x[1] == 0:
            return "无分母"
        return f"{x[0]}/{x[1]}（{100*x[2]:.1f}%）"
    out = ["# 同一段引言，第二个检测器带来什么",
           "",
           "[方案](PROTOCOL.md) · [程序](second_read.py) · [分歧和条件分母](second-read.json) · "
           "[全部计数和区间](second-read.csv) · [两份报告对照](../../docs/Compare.html)",
           "",
           "同一段文字可能只被其中一款标记。这里固定输入，逐篇核对同一个位置。"
           "只改变采用哪条提示的做法。每条线仍用原来的 Physics 设置。两条线都设在 5% 时，"
           "任一报警和共同报警各有自己的实际误报率。把多条意见列在一起，不能继续沿用单条的误报预算。",
           "",
           "每格先列原稿报警数，再列改写、混合或同题起草的检出数。D 为 Desklib，L 为 Lukkinen。"
           "只有 D 和只有 L 都只看这两款分类器，不论快速检查的结果。末列为两款都没有越线的数量，"
           "在原稿中一般希望这个数大，在变体中则说明遗漏多。",
           ""]
    for p, label in zip(BUDGETS, ("5%","1%"), strict=True):
        out.extend([f"## 单项采用 {label} 档","",
             "| 来源 | 每臂可比 / 原始 | 只有 D | 只有 L | 两款都报 | 任一报 | 两款都未报 |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for name,item in data["experiments"].items():
            stats = item[p]["measurements"]
            out.append("| "+TAGS[name]+" | "+str(item["compared"])+" / "+str(item["available"])
                       +" | "+" | ".join(both(stats,q) for q in ("desklibOnlyOfTwo","lucaOnlyOfTwo",
                                             "localBoth","localEither","localNeither"))+" |")
        out.extend(["", "### 先快速检查，再看两种本地读数","",
                    "只考虑快速检查还未报警的部分。中间两列是新增的原稿报警和新增的变体检出，"
                    "分别除以快速检查留下的原稿和变体数量，两者分母不同。末列回到完整可比组。",
                    "",
                    "| 来源 | 快速检查原稿 / 变体 | 新增原稿报警 | 新增变体检出 | 三项都未报的变体 / 全部 |",
                    "| --- | ---: | ---: | ---: | ---: |"])
        for name,item in data["experiments"].items():
            s = item[p]
            a,b = [fraction(s[k]["givenNoQuick"]["either"]) for k in ("reference","variant")]
            out.append("| "+TAGS[name]+" | "+both(s["measurements"],"quick")+" | "+a+" | "+b
                      +" | "+fraction(s["measurements"]["missedByThree"]["variant"])+" |")
        out.append("")
    out.extend([
        "## 原始记录如何进入同一分母","",
        "依次剔除所需版本篇幅不合格、重复或重合、分类器截断。列与列之间没有重复扣减。"
        "[原始输入复核](second_scope.py)从本地存档恢复编辑章节及分类。4,000 对 IDMGSP 记录中，"
        "3,999 对至少有一个片段进入分数文件。缺失的 1 对不在 quant-ph 中。"
        "AIGTxt 要求三版齐全。三类同题起草各保留 40 对，不进入下表。",
        "",
        "| 来源 | 初始 | 篇幅 | 重复或重合 | 截断 | 保留 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for name,item in load(HERE/"second-scope.json")["panels"].items():
        out.append("| "+TAGS[name]+" | "+" | ".join(str(item[k]) for k in (
            "initial","lengthExcluded","duplicateOrOverlapExcluded","clippedExcluded","paired"))+" |")
    out.extend(["", "## 怎样理解表格","",
        "- **同一位置看两款。** 原稿一臂中，只有 L 的列就是已经看过 D 以后，再参考 L 增加的原稿报警。"
        "变体一臂同理。两个数字处在等大的对照组里。实际写作中两类文字的比例未知，不能直接换算成一次提示正确的概率。",
        "- **两稿之间的配对。** CSV 的 only_ref、only_variant、both_versions 和 neither_version 分别表示"
        "同一项条件只在原稿、只在变体、两边和两边都未出现。两种分类器是否一致与两个版本是否一致是不同的问题。"
        "diff 是变体比例减去原稿比例，paired_lo 和 paired_hi 给出按整对重抽 5,000 次的 95% 百分位区间。"
        "结果全相同时该区间会坍缩。两臂的比例另附 Wilson 95% 区间。"
        "在 localNeither、missedByThree 等行中，计数和每千词数量统计的是未报事件。",
        "- **定位和判定。** JSON 中 4、2、1 依次代表快速、D、L 越线。三者相加得到 0 至 7 的代码。"
        "例如 3 表示快速没有报警，两款本地分类器都报警。pairedCodes 的行代表原稿，列代表变体。"
        "程序先核对 [IDMGSP、AIGTxt 原记录](results/transfer.json) 和[同题试验](results/matched-evaluation.json)的每个单项分母、阈值和计数。"
        "只比较当时送入的同一输入。按稿件自动分窗可能改变输入。",
        "- **样本范围。** IDMGSP 取标注为修改的相应章节，摘要为完整 80–360 词，引言为开头 120 词。"
        "quant-ph 是子集，原始分母另外查回[原始文件和筛选计数](second-scope.json)。"
        "AIGTxt 是引言、背景或文献回顾的中间 120 词，三种版本都合格才纳入，没有独立论文标识。"
        "重述和混合共用原稿。记录级混合标签不保证选中这段里恰好有多少改写。"
        "两组资料均沿用原有重复检查、截断和长度排除。",
        "- **同题写作。** 同题三项来自同一批 40 篇论文。完整摘要和另两项的首 120 词对应主报告第 10 节。"
        "主会话根据研究资料起草，不能当作对原句逐字修改或独立生成模型的试验。包含原试验已说明的重合样本。"
        "各组不可相加。结果仅为事后复核，没有新阈值、未见盲测或来源鉴定。",
        "", "程序从存档重新计算两档的全部 8 × 8 配对表和边际计数，无需安装检测器。详见[复现说明](REPRODUCE.md)。", ""])
    return "\n".join(out)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true",help="Create three new artifacts only if absent.")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled.")
    data = compute()
    artifacts = {HERE/"second-read.json": json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n",
                 HERE/"second-read.csv": spreadsheet(data), HERE/"SECOND-READ.md": overview(data)}
    if args.record and any(p.exists() for p in artifacts):
        parser.error("Keep the recorded files and run with no flags for verification.")
    for f, string in artifacts.items():
        if args.record:
            with f.open("xb") as out:
                out.write(string.encode("utf8"))
        if f.read_bytes()!=string.encode("utf8"):
            raise AssertionError(f"Different joint decisions or table: {f.name}")
    print("Verified",len(TAGS)*len(BUDGETS),"joint panels and",
          len(TAGS)*len(BUDGETS)*len(TESTS),"paired summaries from archived scores.")

if __name__ == "__main__":
    main()
