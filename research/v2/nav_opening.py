"""Create the external introduction retrieval report, including removed examples and alignments."""
import argparse,collections
import numpy as np
from nav_intro import HERE,read,filepath,decision,rank,METHODS
DEST=HERE/'INTRODUCTIONS.md'
def interval(rows,mode,sel):
    lengths=[];swaps=collections.Counter()
    for r in rows:
        if 'rows' not in r:continue
        count=diff=0
        for name in ['purpose','prior']:
            old=decision(r,name,'reader',mode);new=decision(r,name,sel,mode)
            if old['n']:
                count+=1
                d=int(new['top'])-int(old['top'])
                diff+=d;swaps[d]+=1
        lengths.append([diff,count])
    data=np.array(lengths)
    ix=np.random.default_rng(23634).integers(len(data),size=(10000,len(data)))
    total=data[ix].sum(axis=1)
    u=total[total[:,1]>0]
    a,b=np.quantile(u[:,0]/u[:,1],[.025,.975])
    return f"改对 {swaps[1]} 题、改错 {swaps[-1]} 题。以可回答题为分母，按篇重抽 10,000 次的 95% 差值区间 [{100*a:+.1f}, {100*b:+.1f}] 个百分点。"
def render():
    parts={k:read(filepath(k)) for k in ('train','dev','test')}
    sel=parts['test']['selected']
    t=['# 引言里能找到研究目的和前人工作吗','',
       '**没有替换现有排序。** 开发阶段增加的阅读线索在外部测试中少命中两题。五篇可评文本只能作小规模迁移检查。题目考查查找语句，不评估科学结论是否正确、读者是否理解机制或报告的作者身份。','',
       '[MuLMS-AZ](https://aclanthology.org/2023.codi-1.1/) 对 50 篇材料科学论文做句子标注。一个句子可以有多个功能。按[发布方](https://github.com/boschresearch/mulms-az-codi2023/tree/21cc89f5d4a01d363c61fabaec25042e83195090/data)给出的范围，使用 Motivation 表示目标或动机，用 Background_PriorWork 表示具体早期研究。两者分别用原有 Contribution 和 Prior work 的候选来比较，口径不完全等同。明确的目的不一定包含缺口，有文献标注也不保证已读所引论文。','',
       '只取明示 Introduction 标题到下一标题的正文，按官方论文组拆分，删除段落排版，空格拼接成一段。实际应用以 Introduction 类型读取，未提供金标句界。额外实验给程序原始句界，保留同样的语言特征。句子的字母数字重叠需各占一半以上或恰好一半，重叠相同取前者。两个集合之间核对了所有连续 18 个英文词或数字的组合。','',
       '| 分组 | 可用/全部 | 标注句 | 应用句 | 未对齐应用句 | 空章 | 未识别标题 |',
       '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for k,v in parts.items():
        docs=v['rows'];ok=[r for r in docs if 'rows' in r]
        t.append(f"| {k} | {len(ok)}/{len(docs)} | {sum(len(x['rows']) for x in ok)} | {sum(len(x['app']['ranges']) for x in ok)} | {sum(x['app']['aligned'].count(None) for x in ok)} | {sum(x.get('excluded')=='empty' for x in docs)} | {sum(x.get('excluded')=='heading' for x in docs)} |")
    t+=['','## 检索对照','',
        'reader 为应用的既有候选。explicit 只看目的陈述、作者动作、早期研究措辞和引用。context 再用位置和上下文区分当前研究和过去时叙述。late 另给靠后的目的候选加权。strict 要求更强的明确线索。检查训练错误后增加的 anchored 提高对当前研究陈述的偏好。按开发组实际分句的正确首选、正确留空、前三命中依次选择，前两项均不能退化。完全并列按脚本固定顺序取首项。','',
        '| 方案 | 训练首选 | 开发首选 | 测试首选 | 测试前三 | 测试正确留空 |',
        '| --- | ---: | ---: | ---: | ---: | ---: |']
    for m in METHODS:
        train,dev,test=[rank(v['scores']['app'][m]) for v in parts.values()]
        t.append(f"| {m}{'（预选）' if m==sel else ''} | {train[0]} | {dev[0]} | {test[0]} | {test[2]} | {test[1]} |")
    t+=['','| 分组 | 句界 | 任务 | 可回答 | 首选 原→新 | 前三 原→新 | 正确留空 原→新 / 无答案 |',
        '| --- | --- | --- | ---: | ---: | ---: | ---: |']
    for part,v in parts.items():
        for mode,typ in [('gold','标注'),('app','实际')]:
            for name,task in [('purpose','目标或动机'),('prior','前人工作')]:
                a,b=[v['scores'][mode][m][name] for m in ['reader',sel]]
                t.append(f"| {part} | {typ} | {task} | {a['answer']} | {a['top']} → {b['top']} | {a['hits']} → {b['hits']} | {a['abstained']} → {b['abstained']} / {a['unanswered']} |")
    test=parts['test']
    assert not test['release']
    t+=['','测试组实际分句时，'+interval(test['rows'],'app',sel)+'首选损失都在前人工作。提供原文句界后没有消除差距。开发组缺少无答案题，测试只有一题，两种程序都没有正确留空。', '',
        '## 逐篇范围与数据异常','',
        '数据文件给出 Sentence 和 MatSci_Sentence 两层范围，先尝试完全一致，再按字母数字双向至少一半处理。后两列指整篇论文的标注条数，包含引言以外及非任务标签。无法对齐时不自动推断标签。初次测试在 sofc_01 全文的 25,861 码元处发现一个嵌套单字符句。该文没有明示引言，尚未生成测试预测。改为对实际纳入的句子检查不重叠，仍保留全部文件和原划分。[修改前的训练记录](navigation/intro-train.json)与[开发记录](navigation/intro-dev.json)均保留。脚本逐条核验全部候选排序、汇总及程序选择没有改变。','',
        '| 论文 | 分组 | 标注句或排除原因 | 该篇重叠映射 | 无法映射 |',
        '| --- | --- | ---: | ---: | ---: |']
    for v in parts.values():
        for doc in v['rows']:
            status={'empty':'标题后紧跟小节','heading':'没有可识别的明确标题'}.get(doc.get('excluded'),str(len(doc.get('rows',[]))))
            t.append(f"| {doc['id']} | {doc['split']} | {status} | {doc['alignment'].get('overlap',0)} | {doc['alignment'].get('unmapped',0)} |")
    t+=['','[预设条件](PROTOCOL.md) · [训练](navigation/intro-scope-train.json) · [开发](navigation/intro-scope-dev.json) · [外部留出](navigation/intro-scope-test.json) · [复现](REPRODUCE.md)']
    return '\n'.join(t)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true')
    out=render()
    if p.parse_args().check:assert DEST.read_text('utf8')==out
    else:DEST.write_bytes(out.encode())
