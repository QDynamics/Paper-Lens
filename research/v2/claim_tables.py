"""Render the published warnings and their denominators from the locked outputs."""
import argparse
from claim_eval import OUT,read,METHODS,HERE
PATH=HERE/'CLAIM-STRENGTH.md'
NAMES=['旧版任一方向措辞差异','只检索后句的因果表达','给定整对结论，比较强度','解析并自动找旧句']
def p(x):return f'{100*x:.1f}%'
def render(x):
    c=x['confirmation']
    s=['# 改写中的主张变强了吗？','',
       '入口为 **Science → Versions → Check claim strength**，默认折叠。试用[旧稿](../../examples/strength-before.md)和[新稿](../../examples/strength-after.md)。这是作者复核工具。它不判断谁改了稿，也没有验证增补的说法是否正确。','',
       '在虚构示例中，腔内反差和相位漂移原本相关，新稿直接说漂移导致反差损失。请核对干预、混杂因素与原实验能否支持推断。整段改写后，即使句子没有逐一配对，仍可用共享词检索旧句。点击两侧原句及相应词语检查是否在讨论同一对象。','',
       '## 独立因果措辞标签','',
       '采用 [Wright 与 Augenstein 的论文](https://aclanthology.org/2021.emnlp-main.845/)和[固定数据版本](https://github.com/copenlu/scientific-exaggeration-detection/tree/6e535ca60e1e5b09bb2b9b6119637073036660f0)。原研究将专家对两侧主张的标注映成无关系、关联、带限定的因果、因果四档，按档位变化推导是否增强。公开配对的句子抽取本身也可能出错。领域是健康科学新闻，和量子论文改稿相距很远。此处只检验文字强弱。未使用作者的推理程序或权重。','',
       '开发集 100 对中有 22 个正例。给定两句时初版检出 4 个，误报 3 个。修订谓词与限定词规则后检出 8 个，误报 3 个。解析后自动比较从检出 0 个、误报 1 个变为检出 5 个、误报 3 个。[初版输出](argument/pilot.json)只作开发记录。之后[锁定](argument/rule.json)规则。','',
       '官方测试集共 563 对，122 对因果表达增强，441 对不变或减弱。下列区间来自固定种子、按 563 个文件标识有放回抽样 5,000 次的 95% 分位区间。未发出提示按阴性计算。每千词误报只计算 441 份阴性后稿的词数。','',
       '| 处理方式 | 命中 / 122 | 误报 / 441 | 精确率 | 召回率 | 误报率 | F1 | 每千词误报 |',
       '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for key,title in zip(METHODS,NAMES):
        q=c['methods'][key]
        cells=[p(z)+' ['+p(l)+', '+p(h)+']' for z,(l,h) in zip(q['rates'],q['interval'])]
        s.append(f"| {title} | {q['tp']} | {q['fp']} | "+' | '.join(cells)+f" | {q['falsePerK']:.2f} |")
    s+=['',f"旧版只要模态、个别方向词或范围标记有变即提醒。后句对照看有无非否定的关系谓词。给定整对时，{c['bothLevels']} 对能在两侧都找到强度线索。经过实际切句和自动定位，{c['eligible']} 份后稿有待查句，{c['matched']} 份至少找回一处候选。后两个数字是检索范围，可能包含非因果候选。只把因果增强和去掉限定计为报警。主表均按全部配对计数。给定句对和实际路径还存在分句不同，二者之差不能全部归于检索。",
        '', '旧检查覆盖更多，误报也多。自动比较的精确率提高，漏掉了 100 个增强案例。给定句对的 F1 也不足以证明部署优势。不可将未提示当作主张没有变化。', '',
        '## 自然修订与当期改稿','',
        '旧制通用提醒按自动主配对计算。跨句表示新检查依靠共享主题词找回旧稿上下文，普通差异视图的原有匹配结果不变。此表只计需要阅读多少处。自然版本可能增添有效结论，其报警不能直接当作误报。','',
        '| 来源 | 篇数 | 通用提醒篇数 | 有提示篇数 | 新提示条数 | 其中跨句找回 | 每千词提示 | 候选句 | 找到旧句 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for key,title in [('archive','历史自然版本'),('cal','其中曾查看片段'),('fit','其中另组'),('test','其中测试时段'),('B','量子自然修订'),('L','主会话轻改'),('R','主会话重写')]:
        z=x['physics'][key]
        s.append(f"| {title} | {z['pairs']} | {z['generic']} | {z['flagged']} | {z['warnings']} | {z['byTerms']} | {z['perThousand']:.2f} | {z['counts']['candidates']} | {z['counts']['compared']} |")
    s+=['','在[主会话改稿](REVISION-NOTES.md)中，19 号由较大改善变为预期最大改善，30 号由可调变为连续可调，两个例子都找回了对应旧句。27 号新增读出的具体方式、40 号替换物理对象仍然漏掉。它们是开发例，不能计作未知稿件验证。','',
        '## 两稿逐例复核','',
        '主会话在看到程序的逐例提示前阅读了 60 对公开自然修订，按预先混排的序号保留[原始判断](argument/labels.csv)和[位置对照](argument/evaluation.json)。先前用于本次规则开发的 535 篇全部排除。样本含 57 对历史材料和 3 对新的量子材料。选择 40 份有提示、20 份无提示，不能从这里估算无偏的总体精确率、召回率或作者错误率。开发者知道规则，只有新闻数据具备外部标签。','',
        '50 处有待复核的新增或变强表达中，35 处有旧稿对应，15 处为新增。另 4 处材料不足。有提示的 40 篇中 28 篇存在至少一项增强，但只有 12 篇的提示与记录在类别和用词位置上都一致。无提示的 20 篇中也有 6 篇、合计 8 处增强。','',
        '| 类别 | 复核标出 | 程序提示 | 同类且用词重叠 | 同类且在同一句 |',
        '| --- | ---: | ---: | ---: | ---: |']
    for k,name in [('cause','因果归因'),('certainty','确定性'),('experiment','实验状态'),('priority','首次性'),('proof','证明'),('rank','排名'),('scope','范围'),('continuum','连续性')]:
        z=x['manual']['byType'].get(k,{})
        s.append('| '+name+' | '+' | '.join(str(z.get(a,0)) for a in ('markers','alerts','exact','line'))+' |')
    s+=['','46 条提示中 12 条严格重叠，15 条同类且同句，9 条同类且前后两句都匹配。因果类 11 条没有一条严格匹配。首次性 4 条、证明 2 条全部重叠，数量不足以说明可靠。全句复核也包括删除误差、提升结论确定性或增加对象等超出程序规则的变化。词义变化需作者核实。','',
        '例如抽查 21 号新增首次性，24 号新增比较排名，均能定位。15 号“几乎全部”的限制被误读，31 号插入逗号引起不当提示。22 号增加适用阶数时，旧稿的任意性本已存在。重复同类词无法区分其作用域。未根据这批结果重调判据。','',
        '## 重现','',
        '查看[预先记录](PROTOCOL.md)和[命令](REPRODUCE.md)。`claim-score.cjs` 只接收两文及关联编号。`claim_run.py` 将程序结果关联到试验标签，`claim_eval.py` 按类、跨度和两版句号序号核算。分母和配对区间见[结果文件](argument/evaluation.json)。无原始缓存时可以复算汇总，不能重新获取逐字上下文。']
    return '\n'.join(s)+'\n'
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--check',action='store_true')
    data=render(read(OUT))
    if cli.parse_args().check:assert PATH.read_text('utf8')==data
    else:PATH.write_bytes(data.encode())
