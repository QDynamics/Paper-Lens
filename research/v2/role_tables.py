"""Rebuild the sentence function report and all confusion matrices."""
import argparse
from role_eval import OUT
from role_trial import HERE,BASE,sealed,read,DEV
DEST=HERE/'SENTENCE-ROLES.md'
names=dict(position='只看位置',grouped='位置与旧标签计数',rule='旧标签按优先级折算',fallback='旧标签缺失时回到位置',
           tokens='词组和频次',local='开发集最好的单句方案',winner='入选的邻句方案',woPos='去掉位置',
           woContext='去掉邻句',woWords='去掉词组',woTags='去掉旧标签',selective='分差小时留空')
categories=['背景','目标','方法','结果','其他']
def render():
    x=read(OUT);p=sealed();product=read(BASE/'product.json');g=x['groups']
    s=['# 摘要中每句话在做什么','',
      '在 **Science → Outline → Abstract → Sentence roles** 逐句查看。遇到不确定的句子，先想清楚它主要在说明已知问题、研究目标、做法还是结果。一个句子可以同时承担几项工作。允许先讲结果，不要求固定顺序。','',
      '![摘要中第 5 句、竞争的阅读与分差来源](../../docs/images/roles.png)','',
      '## 数据与边界','',
      '外部标签来自 [Cohan 等人的 CSAbstruct](https://arxiv.org/abs/1909.04054) 及[指定修订的数据](https://github.com/allenai/sequential_sentence_classification/tree/cf5ad6c663550dd8203f148cd703768d9ee86ff4/data/CSAbstruct)。研究团队用多位标注者的加权投票给计算机科学摘要逐句分类。所有文件的论文编号都为零，无法依靠它们确认独立性。按规范化全文、首句、尾句或连续 18 词重合，从较早部分去除重复。官方训练、开发、测试分别保留 1,595/1,668、283/295、226/226 篇。按测试集中 225 个不同全文指纹整组重抽，同一篇里的句子一起抽取。无法排除改名或深度改写的同稿。','',
      '量子迁移只使用第 29 节未被改稿且未进入第 30 节审稿的 52 篇初稿。开发主会话先按应用解析出的 295 句标记主要功能，再计算和比较候选。它们有独立题材，没有独立标注者。量子评测混合了领域差异和标注规则差异。参照[物理标记与歧义](roles/tags.csv)，查回[编号与切句](roles/physics.json)。','',
      '## 计数和选择','',
      '以训练集 10,798 句统计角色频次、相对位置、词和相邻双词、句首、既有手工标签及角色之间的相邻次数。只存至少 12 句出现的短特征，共 4,478 项。同一段字符上的嵌套特征只取一项，至多用八项。词的计数向角色基准频率平滑。分量是条件角色频率相对基准的对数比。对五种角色的所有排列做动态规划，在每个位置比较分别固定首选和次选时的整段最高分，保留分差与局部提示。该值没有概率校准。','',
      '在开发集比较四种简单基准与 324 组固定计数权重。按五类宏观 F1 选定位置基准和 `v163`。分差小于 0.5985 时应用不下判断。全部候选和[开发成绩](roles/development.json)与[锁定配置](roles/choice.json)可审计。权重不使用物理标注。未用其他语言模型、序列标注程序或其权重。','',
      '## 原始句界','',
      '下表按外部原分句或物理预标句计算。宏观 F1 平均五类，微观 F1 汇总各句。留空计入漏检，不计作与其他类的混淆。覆盖和已给标签精度见后表。去掉某一项时，其他入选权重保持不变。','',
      '| 规则 | 公开测试宏 F1 | 公开微 F1 | 量子宏 F1 | 量子微 F1 |','| --- | ---: | ---: | ---: | ---: |']
    for k,name in names.items():
        m=[g[d]['annotated']['metrics'][k] for d in ('test','physics')]
        s.append('| '+name+' | '+' | '.join(f"{v[f]:.3f}" for v in m for f in ('macro','micro'))+' |')
    s+=['','使用整篇有放回重抽样 5,000 次，其他消融仅供解释。预先规定的主对照是官方分句相对位置基准，门槛为宏观 F1 至少多 0.03 且差值区间下界为正。','',
        '| 语料和句界 | 入选宏 F1 | 相对位置差与 95% 区间 | 相对去邻句差与 95% 区间 | 全部选时正确 | 分差留空后正确 / 给出 |',
        '| --- | ---: | ---: | ---: | ---: | ---: |']
    for k,name in [('dev','开发'),('test','公开测试'),('physics','量子')]:
        for mode in (['annotated','actual'] if k!='physics' else ['actual']):
            o=g[k][mode]
            a,b=o['metrics']['winner'],o['metrics']['selective']
            def diff(key):
                d=o['delta'][key]
                l,h=d['interval'][0]
                return f"{d['macro']:+.3f} [{l:+.3f}, {h:+.3f}]"
            s.append('| '+name+('原句' if mode=='annotated' else '重切')+f" | {a['macro']:.3f} | {diff('position')} | {diff('woContext')} | {a['diagonal']}/{a['n']} | {b['diagonal']}/{round(b['coverage']*b['n'])} |")
    s+=['','## 从论文到界面','',
        '各篇原句依序以单个空格连接，再经应用的纯文本解析。把每个标注句映到相交字符最多的解析句。不同标注句可能落到同一解析句。没有相交算漏。公开测试的 226 篇有 206 篇完全保留边界，1,349 个标注句有 1,319 个精确重合，1 个没有映射。物理标签本来就是对解析句打的，不能据此评估切句。第 62、75、84 篇因姓名缩写、`et. al.` 和引文出现残片，第 102 篇有合句。','',
        '应用只显示 3–16 句且各句最多 2,000 个 UTF-16 单位的摘要。核对 Worker 精简对象和 JSON 报告的原文范围、词语线索、两种候选及每一项分差。对照上表，真实页面分母另外去除一篇四句被合为一句的论文。映射分母仍保留它。','',
        '| 来源 | 实测篇数 | 显示的解析句 | 给出标签的解析句 | 映回后覆盖 / 全部原句 | 映回后正确 / 已覆盖 |',
        '| --- | ---: | ---: | ---: | ---: | ---: |']
    for k,name in [('test','公开标注'),('physics','量子初稿')]:
        v=product[k]
        s.append(f"| {name} | {v['papers']} | {v['parsed']} | {v['visible']} | {v['covered']}/{v['sourceSentences']} | {v['correct']}/{v['covered']} |")
    boundary=read(HERE/'role-boundaries.json')
    assert boundary['original']==product and boundary['current']['test']==product['test']
    v=boundary['current']['physics']
    s.append(f"| 量子初稿，交付版 | {v['papers']} | {v['parsed']} | {v['visible']} | {v['covered']}/{v['sourceSentences']} | {v['correct']}/{v['covered']} |")
    s+=['','前两行为冻结原始句界时的实测。交付版在量子样本第 22 篇（原编号 84）合并了期刊缩写后的两个片段。第 5、6 个旧位置落入同一个新句，按最大重叠映射，可映射的标注数比显示判断的句数多一。命中数没有增加，未重标原句。公开组全部一致。见[两次核对和差异](role-boundaries.json)。',
        '','## 混淆与漏检','',
        '行为外部或主会话标注，列为入选方案的判断，下表使用原始句界且强制选一项。所有错误的篇号、句号序号与标签保留在[逐项结果](roles/evaluation.json)中。']
    for k,title in [('test','公开'),('physics','量子')]:
        m=g[k]['annotated']['metrics']['winner']
        s+=['','| '+title+' | '+' | '.join(categories)+' | 精确率 | 召回率 |','| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for i,label in enumerate(categories):
            s.append('| '+label+' | '+' | '.join(map(str,m['matrix'][i][:5]))+' | '+
                (f"{m['precision'][i]:.1%}" if sum(row[i] for row in m['matrix']) else '无预测')+f" | {m['recall'][i]:.1%} |")
    s+=['','公开材料通过预设对照。物理 118 个结果句有 50 个被读成方法，其他类没有命中。第 61 篇第 6 句既给实验步骤也交代已制得的态，主会话选结果，计数选方法。第 62 篇第 3 句已有明确的发现措辞，也被读成方法。相邻信息在物理样本上的差值区间跨过零。此处不能推断真实读者理解、物理机制、句子作者或 AI 参与情况。','',
        '[复现方法](REPRODUCE.md) · [产品逐项检查](roles/product.json) · [约定](PROTOCOL.md)']
    return '\n'.join(s)+'\n'
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--check',action='store_true')
    text=render()
    if cli.parse_args().check:assert text==DEST.read_text('utf8')
    else:DEST.write_bytes(text.encode())
