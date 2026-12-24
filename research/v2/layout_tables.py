"""Produce typesetting and input stability tables from saved scores."""
import argparse
from layout_scores import BASE,PLAN,PILOT,REPORT,COST,FORMS,ENGINES,read,dh
from layout_parity import OUT
DEST=BASE.parent/'TYPESETTING.md'
LABELS=dict(wrap='每 11 个空白处换行',emphasis='句末强调',link='链接显示文字',color='底色框',
            cite='文献标记',citeOption='跨行多参数文献',math='行内公式',mathWrap='跨行公式')
def changes(a,b,k):return f"{a.get(k,0)} → {b.get(k,0)}"
def render():
    plan=read(PLAN)
    audit=read(REPORT);cost=read(COST);parity=read(OUT)
    assert parity['report']==dh(REPORT)
    s=['# LaTeX 排版会不会改变提示','',
       '一段话加上链接或颜色后，原有的语言输入可能少掉一个可见词，或多出一个颜色名。引文、公式前的空格也可能跟着进入分词。修订后的程序先区分显示文字和标记，把语言分析与数字、引用的原文位置分开。在本次共同可比的变换中，没有观察到阈值翻转。仍有无法比较或句界改变的例子。','',
       '## 样本和干预','',
       '用既有物理归档的 1,043 段开发，另外按固定规则测试 965 篇的 2,074 段，其中摘要 874、引言 651、图段 549。摘要限 80–360 个词，引言和图段取 120 词。原文已含特殊符号的 189 段未参与，以免产生双重转义。这里只检查对同一段增加简单标记的稳定性。论文在其他实验中已用过，原始文字不带本次人工插入的标记。实验不衡量作者身份，也不能证明处理任何 TeX 宏都正确。','',
       '操作对象是已有文字。插入引文和数学时，目标是保留相同的语言词序，同时仍能定位新增内容。没有合适插入点就不做该项，保留单独分母。多个变体会复用同一论文及输入。旧、新指本轮结构解析修复前后，并非全部版本差异。','',
       '| 操作 | 可执行 | 失去单窗 | 检测输入变动 | 词元变动 | 句界变动 | 共同可比分数 |',
       '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for k,x in audit['all'].items():
        s.append(f"| {LABELS[k]} | {x['transformed']} | "+
            ' | '.join(changes(x['prior'],x['current'],key) for key in ('scopeLost','slot','terms','breaks'))+
            f" | {x['comparable']} |")
    s+=['','输入、词元、句界各自只算该方法仍能生成单窗口的段落，失去单窗的数量另列。最后一列要求两种处理、变换前后及两个组件均可评估。','',
        '## 高亮翻转','',
        '每项计同一段由超过界线变为不超过或相反的次数。采用 Physics 对应角色的原界线，未重新校准。两个预算下的原文提示、变换后提示和变动方向可查[分角色原始读数](layout-check/analysis.json)。','',
        '| 操作 | 快速 5% | Desklib 5% | Lukkinen 5% | 快速 1% | Desklib 1% | Lukkinen 1% |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for k,x in audit['all'].items():
        s.append('| '+LABELS[k]+' | '+' | '.join(changes(x['methods'][m][p]['prior']['changes'],
            x['methods'][m][p]['current']['changes'],'flip') for p in ('p05','p01') for m in ENGINES)+' |')
    s+=['','## 仍有差异的情形','',
        '- 断行组还有一处补充材料图号落在下一行，仍被错分到图注。该项未按成功记。局部强调保留的四处输入差异均见于斜杠附近的空格。链接和底色仍有六处差异，其中两处的人工插入点在带变音符姓名的词内。保留这些测试缺陷，未为它们修改测试集。','- 引文和数学各有 124 处句界变化。插入程序可能把标记放到缩写和句点之间，例如图号的缩写。不能据此认为引文总能正确分句。修复后，未变换的材料中 148 段少计了只有标点的空引用占位，核对过评分输入均未改变。','- 同一输入按内容散列去重，分数重用。相同输入的重复推理误差不在这项评测内。不能把两种引用格式、两种公式格式或重复窗口的结果相加当作独立证据。','',
        '## 软件复核','',
        f"用实际 analyze 入口逐份核对 {parity['total']:,} 个有效版本的词元、原文位置、快速原始分、比较阈值和组件输入。{parity['unevaluated']} 份变体无共同单窗，另核验该状态。检查到 {parity['citations']:,} 个注入的文献标记和 {parity['maths']:,} 个公式均有原始位置。这里运行的是共用引擎，浏览器与扩展另行验收。",'',
        '两种本地组件分别对 8,324 个唯一窗口评分，均未截断。','',
        '| 组件 | 初始化秒 | CUDA 批次总秒 | 每窗毫秒 |','| --- | ---: | ---: | ---: |']
    for k,x in cost['timings'].items():s.append(f"| {k} | {x['init'][0]:.2f} | {x['seconds']:.2f} | {x['ms']:.2f} |")
    s+=['','[实验事先约定](PROTOCOL.md) · [开发记录](layout-check/pilot.json) · [变体定义](layout-panels.cjs) · [分组](layout-check/inputs.json) · [应用核对](layout-check/product.json) · [复现](REPRODUCE.md)']
    return '\n'.join(s)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    text=render()
    if p.parse_args().check:assert DEST.read_text('utf8')==text
    else:DEST.write_bytes(text.encode())
