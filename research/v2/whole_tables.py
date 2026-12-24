"""Render paired full-section measurements. No training, revisions or threshold search."""
import io
import argparse
import csv
from whole_input import HERE, LOCAL, BUDGETS, load
from whole_analysis import TABLE
from whole_switch import OUTPUT, STEPS

TITLES={"introduction-all":"引言","introduction-quant":"其中量子引言",
        "abstract-all":"摘要","abstract-quant":"其中量子摘要"}
METHODS={"quick":"快速","desklib":"Desklib","luca":"Lukkinen"}
MODES={"fixed":"原固定片段","first":"应用首窗","any":"至少一窗"}

def build_sheet(summary):
    out=io.StringIO()
    w=csv.writer(out,lineterminator="\n")
    w.writerow(["area","budget","method","scope","pairs","reference_alerts","reference_rate",
        "reference_lo","reference_hi","variant_alerts","variant_rate","variant_lo","variant_hi",
        "reference_only","variant_only","both","neither","variant_minus_reference","paired_lo","paired_hi"])
    def item(name,p,k,scope,v):
        a,b=v["ref"],v["edit"]
        d=v["paired"]
        assert a[1]==b[1] and a[0]==d["both"]+d["lost"] and b[0]==d["both"]+d["added"]
        w.writerow([name,p,k,scope,a[1],a[0],*a[2:],b[0],*b[2:],d["lost"],d["added"],d["both"],d["neither"],
                    *d["difference"]])
    for name,obs in summary["panels"].items():
        for p in BUDGETS:
            for k in METHODS:
                m=obs[p][k]
                for t in MODES:
                    item(name,p,k,t,m[t])
                for sub in ("aggregate","matchedWidth"):
                    if sub in m:
                        for label,rec in m[sub].items():
                            if label in ("anyToSection","anyToPrefix"):
                                assert set(rec)=={"ref","edit"}
                                continue  # Changes belong to the separate movement table.
                            if isinstance(rec,dict):
                                assert set(rec)=={"ref","edit","paired"}
                                item(name,p,k,sub+"."+label,rec)
                for group in ("all","frozen","outsideLengths","overlap","clean"):
                    data=obs[group]["available"]
                    if data["n"]:
                        item(name,p,k,"offered."+group,data[k][p])
    for name,obs in summary["intersection"].items():
        for ref,q in obs.items():
            if not q["n"]:
                continue
            for p in BUDGETS:
                for k in METHODS:
                    for stage in ("abstract","introduction","either","both"):
                        item("joint-"+name,p,k,ref+"."+stage,q[p][k][stage])
    return out.getvalue()

def movement_sheet(summary):
    out=io.StringIO()
    w=csv.writer(out,lineterminator="\n")
    w.writerow(["area","budget","method","arm","transition","pairs","gained","lost","both","neither",
                "rate_delta","lo","hi"])
    for name,obs in summary["panels"].items():
        for p in BUDGETS:
            for k in METHODS:
                m=obs[p][k]
                values={s:m[s] for s in ("fixedToFirst","firstToAny","fixedToAny")}
                if "aggregate" in m:
                    values["anyToSection"]=m["aggregate"]["anyToSection"]
                if "matchedWidth" in m:
                    values["anyToPrefix"]=m["matchedWidth"]["anyToPrefix"]
                for stage,transitions in values.items():
                    for arm,r in transitions.items():
                        n=sum(r[l] for l in ("added","lost","both","neither"))
                        w.writerow([name,p,k,arm,stage,n,r["added"],r["lost"],r["both"],r["neither"],*r["difference"]])
    return out.getvalue()

def path_sheet(data):
    out=io.StringIO()
    w=csv.writer(out,lineterminator="\n")
    w.writerow(["area","budget","method","arm","category","pairs","archive","old_single",
                "old_new_cut","new_single","section_first","flips_archive_single","flips_cut",
                "flips_text","flips_batch","endpoint_added","endpoint_lost","multiple","cancelled"])
    for name,obs in data["panels"].items():
        for p in BUDGETS:
            for k,arms in obs[p].items():
                for arm,cells in arms.items():
                    for category,r in cells.items():
                        moves=[r["transitions"][step] for step in STEPS]
                        h=r["pathCounts"]
                        w.writerow([name,p,k,arm,category,r["n"],*r["above"],
                            *(v["added"]+v["lost"] for v in moves),r["endpoints"]["added"],r["endpoints"]["lost"],
                            sum(h[2:]),h[2]+h[4]])
    return out.getvalue()

def pair(r):
    return f'{r["ref"][0]} / {r["edit"][0]}'

def ci(values):
    mid,a,b=values
    return f"{100*mid:+.2f} [{100*a:+.2f}, {100*b:+.2f}]"

def flipped(change):
    return str(change["added"]+change["lost"])

def fraction(v):
    return f"{v[0]}/{v[1]}"

def report(base,controls):
    out=["# 从固定片段到整节，提示会改变多少","",
         "[主报告](REPORT.md) · [研究方案](PROTOCOL.md) · [按篇结果和区间](whole-rates.csv) · "
         "[变动区间](whole-movements.csv) · [输入和批次拆分](whole-paths.csv) · [复算步骤](REPRODUCE.md)","",
         "补充查看[相同原稿提示率的排序](WHOLE-ORDER.md)和[既有参考线的直接检验](WHOLE-FIXED.md)。","",
         "同一篇论文会出现多次。以下每格的第一项是原稿被提示的篇数，第二项是标为改写的版本被提示的篇数。"
         "对应的是一对原稿和变体，原稿一项越低、变体一项越高越有利。所有方法都使用 Physics 和表中指定的单窗预算。"
         "任一窗越线的机会还与窗口数量有关。该预算不能读作整篇误报率。","",
         "## 一　哪些来稿能参加比较","",
         "对本地 [IDMGSP](https://huggingface.co/datasets/tum-nlp/IDMGSP) 的完整原始字段，"
         "调用交付版解析与评分代码，按当前章节单独计分。没有整篇论文的前后文。"
         f"共 {base['papers']:,} 篇论文，{base['fields']:,} 份字段，有 {base['empty']} 份没有形成可提交的输入。"
         f"每款组件实际收到 {base['windows']:,} 个窗口位置。所有摘要论文同时出现在引言样本内。"
         "旧稿的筛除条件和配对表见[第 49 节](SECOND-READ.md)。","",
         "| 部位 | 全部对数 | 全部中三法可比 | 旧研究对数 | 保留首窗比较 | 可用整节线 |",
         "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for key,title in TITLES.items():
        info=base["panels"][key]
        sub=info["archive"]
        n=info["matched"]
        g=info["p05"]["quick"].get("aggregate",{}).get("n","—")
        out.append(f'| {title} | {info["scope"]["n"]} | {info["scope"]["pairedAll"]} | {sub["n"]} | {n} | {g} |')
    out.extend(["",
        "“全部中三法可比”要求原稿和改写都至少有一个可比位置，且各自的三种方法评估完全相同的窗口。"
        "主比较还要求原研究也有可比的固定片段，应用的第一个窗口能按预期部位给出判定。"
        "不会在首窗缺失时拿第二窗代替。整节线只用于满足至少两个引言窗和 150 个可比词的稿件。"
        "短稿、无阈值、不同的有效窗口和截断都会影响分母。未纳入主表的输入仍保留在[逐组流向](whole-analysis.json)及 CSV。","",
        "| 部位 | 版本 | 字段总数 | 无法送检 | 快速可判 | Desklib 可判 | Lukkinen 可判 | D / L 截断位置 |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for key,title in TITLES.items():
        scope=base["panels"][key]["scope"]
        for arm,label in (("ref","原稿"),("edit","改写")):
            q=scope["byArm"][arm]
            out.append(f'| {title} | {label} | {scope["n"]} | {q["noRequest"]} | '+
                " | ".join(str(q["available"][m]) for m in METHODS)+" | "+
                " / ".join(str(q["clipWindows"][m]) for m in LOCAL)+" |")
    out.extend(["", "另查主比较两版的词数。下表的 AUC 只用词数的负值，即假设越短越像变体，用作篇幅差异诊断。"
        "不向应用加入此信号。配对重采样保留同篇的两版。","",
        "| 部位 | 原稿平均词数 | 改写平均词数 | 改写更短 | 单看短文的 AUC 和区间 |",
        "| --- | ---: | ---: | ---: | ---: |"])
    for key,title in TITLES.items():
        d=base["panels"][key]["length"]
        a,b=d["mean"]
        mid,lo,hi=d["auc"]
        out.append(f'| {title} | {a:.1f} | {b:.1f} | {fraction(d["shorter"])} | {mid:.3f} [{lo:.3f}, {hi:.3f}] |')
    for n,p,budget in (("二","p05","5%"),("三","p01","1%")):
        out.extend(["",f"## {n}　单项采用 {budget} 档","",
            "各列保留同一批论文。原固定片段使用旧处理方式的完整摘要或 120 词引言。"
            "应用首窗和至少一窗来自新版对原始字段的实际分窗。末两列为“至少一窗”比“原固定片段”的差，单位为百分点，方括号是 95% 区间。",
            "",
            "| 部位 | 算法 | 对数 | 原固定片段 | 应用首窗 | 至少一窗 | 原稿提示差 | 改写检出差 |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for key,title in TITLES.items():
            item=base["panels"][key]
            for k,label in METHODS.items():
                m=item[p][k]
                out.append(f'| {title} | {label} | {item["matched"]} | '+
                    " | ".join(pair(m[g]) for g in MODES)+" | "+
                    " | ".join(ci(m["fixedToAny"][r]["difference"]) for r in ("ref","edit"))+" |")
        out.extend(["","### 单窗覆盖量与章节计数","",
            "表中每千词一列用所有可比原稿词作分母，以提示窗口为分子。按词比例回答覆盖的范围，按篇计数回答要重看多少稿件。",
            "",
            "| 部位 | 算法 | 原稿可比词 / 全部词 | 每千词提示窗 | 改写可比词 / 全部词 | 原稿 / 改写高亮词比例 |",
            "| --- | --- | ---: | ---: | ---: | ---: |"])
        for key,title in TITLES.items():
            item=base["panels"][key]
            for k,label in METHODS.items():
                m=item[p][k]
                a,b=[m[arm]["counts"] for arm in ("ref","edit")]
                out.append(f'| {title} | {label} | {a["comparable"]:,} / {a["words"]:,} | {a["perK"]:.3f} | '
                    f'{b["comparable"]:,} / {b["words"]:,} | {100*a["highlightWords"]/a["comparable"]:.2f}% / '
                    f'{100*b["highlightWords"]/b["comparable"]:.2f}% |')
        out.extend(["","### 原稿多出来的窗口是否影响比较","",
            "两版都只看到相同数量的可比窗。取每对中较少的窗数，从两篇开头各取这么多个相同序号的有效窗。"
            "只在同序且部位匹配的对内比较，等窗数无法保证词数相同。最后一列只列尾部额外窗口给整节新增的原稿和变体提示。",
            "",
            "| 部位 | 算法 | 同序对数 | 两版窗数相等的对数 | 补齐前 | 完整输入 | 尾部增加 |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |"])
        for key in ("introduction-all","introduction-quant"):
            for k,label in METHODS.items():
                w=base["panels"][key][p][k]["matchedWidth"]
                same=w["same"]["ref"][1] if w["same"] else 0
                out.append(f'| {TITLES[key]} | {label} | {w["n"]} | {same} | {pair(w["prefix"])} | '
                    f'{pair(w["any"])} | '+" / ".join(str(w["anyToPrefix"][r]["lost"]) for r in ("ref","edit"))+" |")
        out.extend(["","### 同一批长引言改用整节线","",
            "整节线根据整节可比词中高亮词的比例判断。只有两版都满足整节计算的条件才进入此表。"
            "在同一批论文上对比任一窗和整节。末两列为后者减前者，单位为百分点。",
            "",
            "| 部位 | 算法 | 对数 | 整节覆盖线 | 至少一窗 | 整节越线 | 原稿提示差 | 改写检出差 |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for key in ("introduction-all","introduction-quant"):
            for k,label in METHODS.items():
                g=base["panels"][key][p][k]["aggregate"]
                out.append(f'| {TITLES[key]} | {label} | {g["n"]} | {100*g["threshold"]:.2f}% | '
                    f'{pair(g["any"])} | {pair(g["section"])} | '+
                    " | ".join(ci(g["anyToSection"][r]["difference"]) for r in ("ref","edit"))+" |")
        out.extend(["", "### 同一篇论文同时检查摘要和引言","",
            "同一行用相同论文。分母取主分析共同有资格的交集。摘要按至少一窗，引言按行内指定规则。"
            "任一和两者都指两种部位，统计单位都是论文。",
            "",
            "| 组别 | 引言规则 | 算法 | 对数 | 摘要 | 引言 | 任一部位 | 两个部位 |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"])
        for cohort,title in (("all","全部"),("quant","其中量子")):
            for method,mode in (("any","至少一窗"),("section","整节")):
                g=base["intersection"][cohort][method]
                if not g["n"]:
                    continue
                for k,label in METHODS.items():
                    d=g[p][k]
                    out.append(f'| {title} | {mode} | {label} | {g["n"]} | '+
                               " | ".join(pair(d[t]) for t in ("abstract","introduction","either","both"))+" |")
    counts=controls["movement"]
    out.extend(["","## 四　首窗文字、阈值与组批的影响","",
        f"检查 {controls['pairs']*2:,} 个旧输入。字符相同 {counts['same']:,} 个，只有尾部标点不同 {counts['trailing']} 个，"
        f"词数改变 {counts['length']} 个，其他等词数变化 {counts['other']} 个。无法按原类型比较的有 {counts['unavailable']} 个。"
        f"两款组件各自另外逐条运行 {controls['distinctInputs']:,} 个不同输入，同一输入复用同一份单条计算。","",
        "A 是旧研究保存的得分和阈值。B 把同一旧文本单独送入交付的组件。C 保留 B 的分数，只换成新首窗的阈值。"
        "D 把新首窗单独送检。E 为新首窗在应用整节请求中的实际结果。步骤顺序固定，换一种顺序可能产生不同的归因。"
        "A 到 B 还可能包含版本、运行环境和批次数值变化。表中为判定改变的次数，A 到 E 只比较两个端点。"
        "中间若跨线两次会抵消。尾部标点列只计该输入类别在 C 到 D 这一步的变化。","",
        "| 档位 | 部位 | 方法 | 版本 | 份数 | A→B | B→C | C→D | 其中尾部标点 | D→E | A→E |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for p,budget in zip(BUDGETS,("5%","1%"),strict=True):
        for key in ("introduction-all","abstract-all"):
            for k in LOCAL:
                for arm,label in (("ref","原稿"),("edit","改写")):
                    z=controls["panels"][key][p][k][arm]
                    t=z["total"]
                    r=t["transitions"]
                    punctuation=flipped(z["trailing"]["transitions"]["changedInput"]) if "trailing" in z else "—"
                    out.append(f'| {budget} | {TITLES[key]} | {METHODS[k]} | {label} | {t["n"]} | '+
                               " | ".join(flipped(r[x]) for x in STEPS[:3])+
                               f' | {punctuation} | {flipped(r["rebatch"])} | {flipped(t["endpoints"])} |')
    out.extend(["","## 五　如何复算和读原始计数","",
         "旧分数只在固定片段对照中使用。整节请求和逐条对照都实际运行了安装的本地组件。"
         "整节测试每份单独请求，进程保持加载并清空上一份输入缓存。下表是当前机器上的计时，"
         "整节列仅计已加载组件后每次请求的执行时间总和，逐条列包括请求构造和结果记录。两种时间不能直接换算成加速倍数。",
         "",
         "| 组件 | 实际设备和精度 | 整节启动秒 | 整节计分秒 | 逐条启动秒 | 逐条循环秒 | 单条截断数 |",
         "| --- | --- | ---: | ---: | ---: | ---: | ---: |"])
    for k in LOCAL:
        x=base["devices"][k]
        y=controls["devices"][k]
        out.append(f'| {METHODS[k]} | {x["device"]} {x["precision"]} | {x["setup"]:.2f} | {x["seconds"]:.2f} | '
                   f'{y["setup"]:.2f} | {y["elapsed"]:.2f} | {y["clipped"]} |')
    out.extend(["",
        "- [逐项统计](whole-analysis.json)保留不同输入集合。all 为所有提供的稿件，frozen 为原比较组，outsideLengths 为原篇幅条件之外且未因重合排除的对，"
        "overlap 为原排重规则排除的对，clean 为所有未因重合排除的输入。各自的 available 要求三种方法有共同可比窗。"
        "主表再要求第一窗合适。triple 的三位与[上节](SECOND-READ.md)一致，指一篇中某一项是否提示，跨窗时不要求指向同一句。"
        "同一批论文重复出现，不相加。",
        "- [输入变化明细](whole-switch.json)含各步连续分值变化、实际阈值变化和各自判定增减。"
        "same 为送入文本完全相同，trailing 为只差已列出的尾部标点，other 为其他等词数变化，length 为词数改变。"
        "对照需要同一对的旧、新首窗均未截断而且两款组件都能用。"
        "动作分解是顺序条件下的观测，不能推出作者身份或其他写法的表现。",
        "- [CSV](whole-rates.csv) 各比例为 0 到 1。lo、hi 为 Wilson 95% 区间，only 及 both 指配对两稿。"
        "每行的 variant_minus_reference 为变体比例减原稿比例。[变动表](whole-movements.csv)另列同一版本在两种检查方法间的差值。"
        f"配对差与词数排序各按论文整体重抽 {base['draws']:,} 次，区间为 2.5% 与 97.5% 百分位数。"
        "零事件的配对区间可能收缩为零。小样本和跨设定重复比较的结果只作描述。"
        "没有重新校准、选择新分界或把语义核验当作来源标签。",
        "- [实际应用核对记录](whole-replay.json)来自应用的解析、送检、分数读取及引言汇总，并由独立算术逐窗检查。"
        "命令行保留 UTF-16 起止位置、来源摘要值、实际原始分和环境。"
        "原文和私有草稿不附入。主文档的研究代码、压缩分值和运行依赖请从完整源码包读取。",""])
    return "\n".join(out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true")
    args=p.parse_args()
    if not __debug__:
        p.error("Assertions required.")
    base,controls=load(TABLE),load(OUTPUT)
    items={HERE/"WHOLE.md":report(base,controls),HERE/"whole-rates.csv":build_sheet(base),
           HERE/"whole-movements.csv":movement_sheet(base),HERE/"whole-paths.csv":path_sheet(controls)}
    if args.record and any(f.exists() for f in items):
        p.error("Keep original tables. Run with no flags to verify.")
    for f,v in items.items():
        if args.record:
            with f.open("xb") as dest:
                dest.write(v.encode())
        if f.read_bytes()!=v.encode():
            raise ValueError(f"Different output: {f.name}")
        print("Checked",f.name,len(v.splitlines()),"lines.")

if __name__=="__main__":
    main()
