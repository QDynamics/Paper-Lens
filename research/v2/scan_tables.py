"""Rebuild the first-window and cross-corpus report."""
import argparse
from scan_eval import PICK,RESULT,COST,BASE,read,BUDGETS,LOCAL
from scan_audit import OUT
DEST=BASE.parent/'FIRST-VISIT.md'
NAMES={'base-cross':'旧措辞','base-luca':'Lukkinen','scan-lucaWords':'组合滑窗','scan-paired':'词频滑窗'}
def band(x):return f'{x[0]:.3f} [{x[1]:.3f}, {x[2]:.3f}]'
def shift(x):return f'{100*x[0]:+.1f} [{100*x[1]:+.1f}, {100*x[2]:+.1f}]'
def ratio(x):return f'{x[0]}/{x[1]}'
def render():
    plan=read(PICK)
    res=read(RESULT)['views'];audit=read(OUT)
    costs=read(COST)['timings']
    s=['# 打开第一处高亮，能找到改写区域吗','',
       '对 75 份有局部替换的科研摘录，滑动窗口在默认实验预算下有 74 次把读者带到改写较多的位置。最强对照已能做到 71 次。差异区间触零。无需额外组件的计数方案增益更大，原文误报也更多。两种方法均未通过预设的启用条件。保留为可复现研究，不更改主检测器。','',
       '## 来源与分组','',
       '使用 [heterogeneous-ai-spans 固定修订](https://huggingface.co/datasets/open-text-detector/heterogeneous-ai-spans/tree/c8a59b129c34cfd9c67f739ae049abfff26fc2d3) 中 2015 年前的 JMLR 科研摘录。作者与期刊保留相应权利，见[来源声明](https://huggingface.co/datasets/open-text-detector/heterogeneous-ai-spans/blob/c8a59b129c34cfd9c67f739ae049abfff26fc2d3/LICENSE.md)。原纸本逐篇许可未统一确认，软件包不附原文。五个归档来源标签仅表示已发布的替换记录。没有调用相应的生成器。历史原文是人写候选，档案没有逐人核验作者身份。替换标签定义的是被替换的区段，可能保留原词。','',
       '1,700 对摘录来自 810 篇论文。按重复标题、跨稿 18 词重用、与既往记录重合依次排除 49、9、3 篇。剩 1,587 对。每篇按稳定散列取一对作主分析。训练分区再按篇拆成 300 篇估计措辞和 310 篇校准。开发 64，测试 75。共同可分析的校准 301，开发 63，测试 75。跳过来自短窗无法做旧措辞对照。1,700 对共 1,702 个替换区间，全部核验了原文段落、Unicode 码点与两版排版的一致性。标注按 UTF-16 转换后以词元中点归属。','',
       '原摘要、图注及不可评估文本不进入滑动窗口。每个连续正文区域取 120 词，前移 60 词，末尾对齐。只推荐一处，重叠不会相加。对照在产品无重叠窗上取最高原始分，旧措辞要求 90 词。组合以 Lukkinen 的原始余量与同稿词频计数在训练原文上分别标准化后等权平均。词频来源只用估计组的标注改写区和相应旧段。每篇每侧至多计一次，每词至少 12 篇，双词项减半，取 3,932 个频次差。开发选择包括去掉组件、组合及邻窗支持的 22 种配置。主指标为过线且首窗至少一半词元在替换区。每个方法用 301 对中的原文校准篇内最大值，5% 档均报警 15 次，1% 档样本较少。','',
       '## 按论文留出的测试','',
       '每行有 75 对。词元精确率分母包含原文误报和混写中的错误高亮。召回率以混写稿所有有效替换词元为分母，未提示计漏检。区间为按论文配对重抽 5,000 次的 95% 区间。千词为每千有效原文词元的提示次数。','',
       '| 预算 | 方案 | 原文提示 | 混写提示 | 首位命中 | AUC 与区间 | 词元精确率 | 词元召回率 | F1 | 千词 |',
       '| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |']
    for p in BUDGETS:
        for m,r in res['main'][p]['metrics'].items():
            s.append(f"| {int(p[1:])}% | {NAMES[m]} | {r['originals']} | {r['positives']} | {r['successful']} | {band(r['intervals']['auc'])} | {r['precision']:.1%} | {r['recall']:.1%} | {r['f1']:.3f} | {r['alertsPerThousand']:.2f} |")
    s+=['','| 5% 档差值 · 百分点 | 首位命中 | 原文提示 | 词元 F1 |','| --- | --- | --- | --- |']
    for k,name in [('primary','组合相对 Lukkinen'),('portable','词频相对旧措辞')]:
        x=res['main']['p05']['differences'][k]
        s.append('| '+name+' | '+' | '.join(shift(x[j]) for j in ('hit','fp','f1'))+' |')
    s+=['','原先按单窗阈值逐处检查，Lukkinen 有 8 篇原文至少出现一次提示。按摘录最大值重新定线后下降到 3 篇。词频滑窗漏掉第 789 号的 425 个有效词中的一次大段替换。75 份混写里有 70 份的改写至少占三分之一，只有 5 份低于三分之一。不能据此推断轻度润色效果。切换回原排版，两种主要比较的 5% 命中与误报计数均不变。加入其余同源摘录，共 141 对可用，原文提示和命中依次为 Lukkinen 6 和 134、组合 2 和 139、旧措辞 2 和 62、词频 3 和 137。这些重复没有扩大独立主样本。','',
        '## 版式、引用与迁移','',
        '仅删除预先列出的 22 个含图表、章节、证明及引文等线索的词项，再用同一组 301 份原文校准。词频法 5% 档仍有 3 份原文提示、74 次首位命中。1% 档从 71 次命中降到 68。此操作没有消除年代、用语、公式、段落组织以及合成替换方式等其他因素。','',
        '以下是曾用于其他研究的材料。两种线都固定应用于整篇正文最高分。每篇只数一次。只有归档物理第一组用来定物理线。','',
        '| 归档对照 | 篇数 | 120 词候选 | 摘录线 5% | 整篇线 5% | 摘录线 1% | 整篇线 1% |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for g,name in [('physics1','物理校准'),('physics2','物理留出'),('strict','后续物理')]:
        x=audit['originals'][g];z=x['excerpt']['raw']['p05']
        s.append(f"| {name} | {z['available']} | {z['windows']} | "+
                 ' | '.join(str(x[k]['raw'][p]['alerts'][0]) for p in BUDGETS for k in ['excerpt','physics'])+' |')
    s+=['','在第 26 节原有三段组中，按原实验顺序把居中的一段替换，另两段不变。所有样本仍用摘录线。旧实验的整段命中与这里的首窗命中定义不同。前两种物理改写来自开发者主会话，不能代表其他起草者。','',
       '| 5% 档 | 同稿对 | 原文提示 | 混写提示 | 首位命中 | AUC 与区间 | 词元 F1 |',
       '| --- | ---: | ---: | ---: | ---: | --- | ---: |']
    for g,name in [('introduction','物理引言'),('figure','物理图解读'),('cs','外部计算机论文')]:
        x=audit['changed'][g]['raw']['p05']
        s.append(f"| {name} | {x['n']} | {x['originals'][0]} | {x['any'][0]} | {x['hit'][0]} | {band(x['auc'])} | {x['f1']:.3f} |")
    s+=['','另有 1,702 个没有替换的物理三段组，37 个提示。两种既有材料上的表现差异很大，尤其不能把合成替换的 74/75 推到所有科研混写。','',
        '## 成本及记录','',
        '两种排版共 6,348 条输入，25,864 个无重叠候选，45,232 个滑动候选，按内容去重为 24,312 个窗口。两款分类器均未截断。下面为本机 CUDA 半精度批量实测，不含外层解析和交互延时。','',
        '| 本地组件 | 初始化秒 | 总推理秒 | 每窗毫秒 |','| --- | ---: | ---: | ---: |']
    for m,x in costs.items():s.append(f"| {m} | {x['setup'][0]:.2f} | {x['seconds']:.2f} | {x['averageMs']:.2f} |")
    s+=['','[预先记录](PROTOCOL.md) · [分组与排除](scans/panel.json) · [选择和所有开发候选](scans/selection.json) · [每篇首位及分组](scans/outcomes.json) · [消融和跨语料压力](scans/stress-outcomes.json) · [复现](REPRODUCE.md)']
    return '\n'.join(s)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    report=render()
    if p.parse_args().check:assert report==DEST.read_text('utf8')
    else:DEST.write_bytes(report.encode())
