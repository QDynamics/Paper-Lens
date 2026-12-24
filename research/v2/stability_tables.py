"""Explain why text that stayed the same can gain or lose a window alert."""
import argparse
from stability_run import RESULT,CHANGES,REPORT,CURRENT,read,records,code,release,ordered,tally
DEST=RESULT.parent.parent/'STABILITY.md'
NAMES={'contrast':'正文对照','edits':'用词变化','cross':'跨来源用词'}
TITLES={'history':'真实连续版本','synthetic':'模拟插入一词'}
def render():
    doc=read(RESULT)
    rows=list(records(CHANGES))
    assert doc['methods']==code() and doc['inputs']==ordered(rows)
    newer=read(REPORT)
    data=list(records(CURRENT))
    assert newer['methods']==release() and newer['inputs']==ordered(data)
    s=['# 原句没改，为何提示变了','',
       'Paper Lens 给一段上下文打分。改动第一句就可能改变整段的分数。增加一个词还可能改变后面若干窗口的分界。一句保留原样的话因此可能进入或离开提示区。先比较两稿中完整的窗口，再决定是否要改这句话。','',
       '打开 Science → Versions，比较两稿后展开未变句一栏。Earlier 和 Now 分别显示两稿的整窗分数并定位原文。Locate 只选中这次受影响的词。JSON 的 `revisions.sameText` 保留两侧句子编号、窗口、方法、位置和阈值，不含这几处原句的正文。没有上版分数的独立分类器和只读原始分数的模式会说明缺少什么。','',
       '## 统计方法','',
       '只认两稿各出现一次、逐字相同、词元相对于句首的位置也完全相同的句子。一个词的两侧必须都有可比较的窗口，章节类型、角色、参考分布、词数、方法和阈值相同。窗口从不超过阈值变为超过记为进入，反向记为离开。分数有变化但未越线不算。未变句只要有一个可比词就计入可比句，只有可比词进入词数分母。并非每个句子都能对齐。','',
       '按物理参考和摘要默认排名分别测试三种正文设置及两种目标预算。用词设置在没有相应方法的窗口会按产品规则回到正文对照。每篇只要有一处变化就算一次。区间为以可比论文为分母的 Wilson 95% 区间。同一论文不同版本可以复用句子，因此词、句和版本对仅给计数。预算指参考分布上的设定，不等于整篇稿件的误报率。','',
       '独立实现把两次解析的词元分别映射回原始窗口，逐词复核所有变化的两个分数、阈值、两边原文位置、句子和变化方向，也检查有没有遗漏。两条实现共用分句和实际评分方法，这项检验不能证明分句准确或来源判别正确。','']
    for group,title in TITLES.items():
        part=[x for x in rows if x['group']==group]
        setup=doc['groups'][group]
        base=setup['contrast']['p05']
        w=base['words']
        s+=['## '+title,'',
            ('沿用 arXivEdits 官方测试部分的相邻版本。按归档的句序及段落恢复文本。编辑、顺序、句子和空白可能同时变化，无法分解每项影响。'
              if group=='history' else
             '沿用物理归档的 strict 对照，在每篇最长的一段连续可评正文开头插入 `Specifically, `。所有文档只多一个有效词。它可能改变语义和窗口分组，不代表人类润色。'),
            '',
            f"共 {base['papers']:,} 篇，{base['pairs']:,} 对。有逐字保留句的 {base['retainedPairs']:,} 对，有可比内容的 {base['comparedPairs']:,} 对。"
            f"保留 {w['sentences']:,} 句、{w['words']:,} 词，其中 {w['comparable']:,} 句含可比词，共 {w['compared']:,} 个可比词，跳过 {w['words']-w['compared']:,} 词。",'',
            '| 设置 | 预算 | 有变化的可比论文 | 占比与区间 | 版本对 | 句子 | 进入的词 | 离开的词 |',
            '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for method,name in NAMES.items():
            for p,label in [('p05','5%'),('p01','1%')]:
                r=setup[method][p]
                assert r==tally(part,method,p)
                assert not r['omitted'] and r['comparedPairs']==base['comparedPairs']
                a,n,x,lo,hi=r['affected']
                v=r['words']
                assert all(v[k]==w[k] for k in ('comparable','sentences','compared','words'))
                s.append(f"| {name} | {label} | {a}/{n} | {x:.2%} [{lo:.2%}, {hi:.2%}] | {r['changedPairs']} | {v['changed']} | {v['entered']:,} | {v['left']:,} |")
        s+=['']
    s+=['## 发布版分句复核','',
       '上表沿用首次实验的句界。后来程序开始识别期刊名中的缩写句点。一次从原文重跑时，独立计数仍沿用旧分句，软件采用新分句，第一处不符相差 1 句、9 个词。复核时在两套分句下分别执行逐词对照，原始两稿、插词位置和六种设置均固定。旧表的逐对记录必须原样复现。发布版另走实际应用的分析函数。','',
       '| 来源 | 任一计数改变的版本对 | 保留句 | 保留词 | 有可比词的句子 | 可比词 |',
       '| --- | ---: | ---: | ---: | ---: | ---: |']
    deltas=[]
    for group,title in TITLES.items():
        part=[x for x in data if x['group']==group]
        different=sum(x!=y for x,y in zip(rows,data,strict=True) if x['group']==group)
        assert different==newer['pairsWithDifferences'].get(group,0)
        old=doc['groups'][group]
        updated=newer['groups'][group]
        v=updated['contrast']['p05']['words']
        w=old['contrast']['p05']['words']
        keys=('sentences','words','comparable','compared')
        nums=' | '.join(f"{w[k]:,} → {v[k]:,}" for k in keys)
        s.append(f'| {title} | {different}/{len(part)} | {nums} |')
        for m,name in NAMES.items():
            for p,label in [('p05','5%'),('p01','1%')]:
                cur=updated[m][p]
                was=old[m][p]
                assert cur==tally(part,m,p)
                assert all(cur['words'][k]==v[k] for k in keys)
                def changes(z):return [*z['affected'][:2],z['changedPairs'],*(z['words'][k] for k in ('changed','entered','left'))]
                if changes(cur)!=changes(was):
                    deltas.append(f'| {title} | {name} | {label} | '+' | '.join(f'{a} → {b}' for a,b in zip(changes(was),changes(cur),strict=True))+' |')
    if deltas:
        s+=['','其余设置的下列统计不变。','',
            '| 来源 | 设置 | 预算 | 有变化的论文 | 可比论文 | 版本对 | 句子 | 进入的词 | 离开的词 |',
            '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',*deltas]
    else:s+=['','六种设置的受影响论文数、可比论文数、越线版本对数、句数和双向词数合计均未变化。']
    s+=['','[原实验脚本存档](layout-check/retained-methods.json) · [发布版逐对记录](layout-check/retained-release.jsonl.gz) · [发布版汇总](layout-check/retained-release.json)','']
    s+=['## 解释限制','',
        '这里检验的是相同文字的上下文变化。更严格的界线可能使变化变少，也可能损失对真实改写的检出。不能据此挑选方法、判断谁写了保留句，或把未提示的内容标为人工撰写。只有改动稿、缺少上版全文、句子重复或句界改变时，这项检查可能没有可比材料。','',
        '[事前约定](PROTOCOL.md) · [逐词复核](stability-test.cjs) · [无正文记录](layout-check/retained.jsonl.gz) · [汇总](layout-check/retained.json) · [复现](REPRODUCE.md)']
    return '\n'.join(s)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    text=render()
    if p.parse_args().check:assert DEST.read_text('utf8')==text
    else:DEST.write_bytes(text.encode())
