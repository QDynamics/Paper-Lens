"""Render the panel navigation transfer study from verified non-text ledgers."""
import argparse
from nav_panel import METHODS,read,location,HERE,dh
from nav_physics import REPORT,MARK,SELECT
from nav_release import OUT
DEST=HERE/'PANEL-INDEX.md'
def delta(v):return f"{v[0]:+.3f} [{v[1]:+.3f}, {v[2]:+.3f}]"
def render():
    train=read(location('development'));fixed=read(location('test'))
    labels=read(MARK);physics=read(REPORT);sample=read(SELECT);release=read(OUT)
    assert release['test']==dh(location('test'))==physics['test']
    assert labels['method']==fixed['dev']==dh(location('development'))
    assert physics['labels']==dh(MARK) and labels['source']==release['sample']==dh(SELECT)
    best=fixed['selected'];f=fixed['stats'];result=f['full'][best]
    ph=physics['counts']['all']
    pos=release['performance']['full']
    t=['# 按面板定位正文与图注','',
       '当图 2(a) 和 2(b) 在同一段出现时，先找出写在原文里的面板号。点此前后句只能帮助人读上下文，不能把它们直接算到图 2(a) 上。论文外部标注和物理正文的内部检查都显示，靠邻近关系自动扩展会引入错连。','',
       '## 实际交付的检索','',
       f"Science → Evidence → Find a figure or panel 支持明确写出的面板、简短列表和范围。同段下一句若明确写出单个面板字母，可返回上一句检查借用的图号。普通邻句只提供手动阅读。多文件时按当前载入顺序解析，仍需核对排版后的编号。没有图像识别。", '',
       f"使用实际应用与工作线程的报告在 6 篇外部论文及 64 个物理位置上重跑。外部正确 {pos['tp']}，错连 {pos['fp']}，漏 {pos['fn']}，精确率 {pos['precision']:.1%}，召回率 {pos['recall']:.1%}。物理位置中找回 {release['counts']['explicit']}/64 个已知直接引用，自动连接下一句 {release['counts']['next']} 次。物理取样要求本来就能识别一个图号，不能用这 64 处估计任意新论文的检出率。", '',
       '检查用的 70 篇中，前一句借号且后一句直接写面板字母的链接由程序给出 '+str(release['ledger']['named'])+' 条。此项只有构造例和浏览器行为验证。程序核对产品句界和引用起止点，并比较完整报告与工作线程报告。','',
       '## 外部标注','',
       '使用 [Li 等的研究](https://aclanthology.org/2021.eacl-main.218/)及其 [FigureSpanDetection 附表](https://github.com/jacklxc/FigureSpanDetection/tree/2e3068e2ace0c22d026c6360454f66367b60664b/data)。只读 TSV。取 Results 和 Results and Discussion 下的全部分句，不执行外部代码。每个标签由分句和图号组成，字母必须对应，不把图号当作任意子图。前缀 f 统一去除，多标签按集合处理。按空格和段落换行恢复正文，未把金标句界、链接、分句编号或话语标签交给产品。按含最多该分句字母或数字的产品句分配结果，跨句相等取第一句。','',
       f"使用开发部分 {train['stats']['articles']} 篇、{train['stats']['records']:,} 个分句。测试 {f['articles']} 篇、{f['records']:,} 个分句，其中 {f['split']} 个跨了多个程序句，{f['unparsed']} 个落在程序句以外，均保留。有 {len(f['unknown'])} 种未识别标签。两个集合没有相同的连续 18 个英文词或数字片段。开发集检查错误后增加了四个受限方案，全部在外测前锁定。", '',
       'explicit 为原有同句图号，previous 在没有图号时借用同段前两句中最近一次的显式图号，direct 扩展同句的并列面板。near、one、both、nearest 分别限制距离、图号数量或双向查找。guarded 只接受邻句，检查同段冲突、表格、补充材料、话题切换、多个指向与回指。single 进一步要求唯一标记，anaphora 要求回指或两侧一致，next 只检查后文。开发时先排除精确率比 explicit 低逾 10 个百分点的方案，再按 F1 选择扩展。保留方法名以便逐行重算。','',
       '| 方案 | 开发 F1 | 测试正确 | 错连 | 漏连 | 精确率 | 召回率 | 测试 F1 | 差与 95% 区间，相对 explicit |',
       '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for m in METHODS:
        u=f['full'][m]
        t.append(f"| {m}{'（预选）' if best==m else ''} | {train['stats']['full'][m]['f1']:.3f} | {u['tp']} | {u['fp']} | {u['fn']} | {u['precision']:.1%} | {u['recall']:.1%} | {u['f1']:.3f} | {delta(u['vsexplicit'])} |")
    extra=fixed['additions']['direct']
    t+=['',f"微平均，按篇配对重抽 10,000 次，只有六篇测试论文。{best} 相对直接列表多 {extra[0]} 个正确链接和 {extra[1]} 个错连。相对 previous 的 F1 差为 {delta(result['vsprevious'])}。主比较虽然达到事先设定的条件，却没有胜过更简单的对照。空白标签 {result['null']} 个分句里有 {result['onNull']} 个被加上链接。{result['sameNumber']} 条错连与金标图号相同，但面板不同或缺少后缀。",'',
        '| 计分对象 | 同句 explicit | 前两句 previous | 预选 guarded | 预选相对前两句的 F1 差 |',
        '| --- | ---: | ---: | ---: | ---: |']
    for key,name in [('named','仅具体面板'),('figures','只认图号，忽略面板')]:
        u=f[key]
        t.append(f"| {name} | {u['explicit']['f1']:.3f} | {u['previous']['f1']:.3f} | {u[best]['f1']:.3f} | {delta(u[best]['vsprevious'])} |")
    t+=['','## 物理论文的下一句','',
        f"取此前 strict 的 {sample['papers']} 篇，{sample['potential']} 篇有 {sample['options']:,} 个符合条件的相邻句位置。要求同一段中解析器只产生一个数字图引用，两句各至少六词、合计最多 92 词及 825 个 UTF-16 码元。并列面板可处在同一个引用内，按首个编号判读。按固定哈希各取 32 篇。同一主会话在程序评分前阅读这 64 对句子，标注直接相关、无关或不明。未查看图片，仅评估文字能否关联。正文抽取有缺式、断句和指代问题。", '',
        '| 前句 | 相关 | 无关 | 未定 | 找回相关 | 错连无关 | 连到未定 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for k,name in [('panel','有面板'),('figure','无字母'),('all','全部')]:
        c=physics['counts'][k]
        t.append('| '+name+' | '+' | '.join(str(c.get(j,0)) for j in ['Y','N','U','linkedY','linkedN','linkedU'])+' |')
    t+=['',f"在能判读的位置，候选精确率 {ph['precision'][2]:.1%}，召回率 {ph['recall'][2]:.1%}。未定的 13 个链接全部算错或全部算对，精确率分别为 {ph['low'][2]:.1%} 和 {ph['high'][2]:.1%}，这是极端假设，不是置信区间。只有 10 个明确无关的例子，误连 9 个。真实无关率不能据此精确估计。此次内部检查与外部标注单位不同，未合并。", '',
        '[预设条件](PROTOCOL.md) · [拆分及散列](navigation/sources.json) · [外部结果](navigation/panel-test.json) · [物理标记](navigation/physics-labels.json) · [实际应用](navigation/recheck.json) · [复现](REPRODUCE.md)']
    return '\n'.join(t)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true')
    text=render()
    if p.parse_args().check:assert DEST.read_text('utf8')==text
    else:DEST.write_bytes(text.encode())
