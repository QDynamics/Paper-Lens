"""Review the extra reading load separately from the baseline location test."""
import argparse
from collections import Counter
import numpy as np
from natural_tables import DRAWS,SEED,encode_table,fmt
from ambiguity import HERE,RECORD,SPLITS,retained,KS,sha,enc
RESULTS=HERE/'ambiguity-results.json'
SUMMARY=HERE/'ambiguity-rates.csv'
CASES=HERE/'ambiguity-cases.csv'
REPORT=HERE/'AMBIGUITY.md'

def compile_group(group,idx):
    by={}
    for r in group:
        c=r['trials'][idx]['counts']
        by.setdefault(r['paper'],Counter()).update(c)
    keys=sorted(next(iter(by.values())))
    raw=np.array([[by[k][x] for x in keys] for k in sorted(by)],dtype='int64')
    n=len(raw)
    choices=np.random.default_rng(SEED).integers(0,n,(DRAWS,n))
    weights=np.array([np.bincount(s,minlength=n) for s in choices])
    obs=weights@raw
    totals=dict(zip(keys,raw.sum(axis=0).tolist(),strict=True))
    totals['papers']=n
    fields={}
    for key in keys:
        if not key.endswith('Flag'):continue
        name=key[:-4]
        a,b=totals[key],totals[name]
        u=obs[:,keys.index(key)];v=obs[:,keys.index(name)]
        mask=v>0
        low,high=np.quantile(u[mask]/v[mask],[.025,.975]).tolist() if np.any(mask) else (None,None)
        fields[name]=dict(a=a,b=b,rate=a/b if b>0 else None,lo=low,hi=high,defined=int(mask.sum()),
                          articles=int(np.count_nonzero(raw[:,keys.index(name)])),alerts=int(np.count_nonzero(raw[:,keys.index(key)])))
    return dict(counts=totals,rates=fields)

def summary(data):
    result={}
    for s in SPLITS:
        result[s]={}
        for part in ['papers','edits']:
            group=[r for r in data if (r['split'],r['part'])==(s,part)]
            result[s][part]={str(k):compile_group(group,i) for i,k in enumerate(KS)}
    return result

def spreadsheets(data,results):
    q=[]
    for s,parts in results.items():
        for part,opts in parts.items():
            kinds=('aligned','correct','wrong','moved','linked','elsewhere','manual','unknown') if part=='papers' else (
                   'aligned','labeled','annotated','different')
            for k,v in opts.items():
                for name in kinds:
                    q.append([s,part,k,name,v['counts'][name+'Form'],v['counts'][name+'Alternative'],
                              *v['rates'][name].values()])
    case=[]
    for r in data:
        for v in r['trials']:
            for event in v['cases']:
                case.append([r['split'],'id-'+r['paper'],r['version'],v['k'],*event])
    return (encode_table(['split','sample','k','group','surface','alternative','either','all',
            'share','lo','hi','definedDraws','articlesInGroup','articlesWithNote'],q),
            encode_table(['split','alias','previousVersion','k','currentWord','expectedOldWord','observedOldWord',
                          'currentSentence','expectedOldSentence','observedOldSentence','noteCode'],case))

def ratio(v,key):
    c=v['counts']
    return str(c[key+'Flag'])+' / '+str(c[key])

def article(results):
    s=['# 两稿对照把哪些位置留给作者核对','',
       '[使用图解](../../docs/DRAFTS.md) · [初次对齐结果](NATURAL.md) · [新增核对方案](ambiguity-plan.md) · [全部区间](ambiguity-rates.csv) · [偏移记录](ambiguity-cases.csv)','',
       '连续 10 词可以在两版各出现一次，但它的一部分可能在另外的段落也出现。复合词也可能只对上前半个词。页面保留原来的对应，并用点线标出需要核对的完整写法或另一处上下文。点击按钮可以看原词、另一个出现位置的行列和前后句段。','',
       '## 一　要多看多少位置','',
       '完整写法按空白边界向两边扩展。另有位置要求存在包含这个词且连续六词、词内位置和词间所有字符都相同的候选。它在任一稿内给出的偏移与当前配对不同。两类提示可能重叠。只在已有对应的位置计算，未配词仍然单列在两稿界面。提示不改变检测分数、定位或 CSV。','',
       '| 划分 | 连续词 | 完整写法不同 | 另有位置 | 至少一项 / 已对齐 | 占比及区间，% | 进入或移出提示窗的词中有说明 |',
       '|---|---|---|---|---|---|---|']
    def row(*a):s.append('|'+'|'.join(map(str,a))+'|')
    for split in SPLITS:
        for k,v in results[split]['papers'].items():
            c=v['counts']
            row(split,k,c['alignedForm'],c['alignedAlternative'],ratio(v,'aligned'),fmt(v,'aligned'),ratio(v,'moved'))

    s+=['','## 二　看到点线时，原配对是否一定有问题','',
        '不能这样理解。能从完全相同且唯一的句子恢复坐标时，以该句中的相对位置为准。表中各格按有附加提示的词数 / 该类所有对齐词数计算。两侧有其他链接表示两句都出现在给定关系里，但没有给定这两句相连。它们也可能是重复的正确匹配。','',
        '| 划分 | 连续词 | 可核对且位置正确 | 可核对但位置偏移 | 两侧有其他链接 | 至少一侧无链接 | 人工对应句内 |',
        '|---|---|---|---|---|---|---|']
    for split in SPLITS:
        for k,v in results[split]['papers'].items():
            row(split,k,*[ratio(v,label) for label in ['correct','wrong','elsewhere','unknown','manual']])
    s+=['','默认 10 词设置，test 有 42,313 个已证实位置正确的词也收到提示。五个坐标偏移全在同一篇，均能看到另一个六词片段的位置。另一方面，两侧各有别的链接的 80 个词中，42 个没有提示。长串对齐没能消除全部疑点。','',
        'dev 同设置下没有已知坐标偏移可供检验。另有 3 个与给定链接不符的匹配，都没有提示。18 词设置出现一个已知偏差，在重复的公式占位符附近，界面能给出另一处位置。这只帮助作者发现歧义，没有自动更改对应词。','',
        '## 三　人工编辑范围','',
        '这一表以新稿中已经匹配到旧稿的**有效正文词**为单位。人工范围指它或它在旧稿的对应词落在主标注改动范围。与[双侧空白词表](NATURAL.md)分母不同。dev 的两份缺主标注句对只进入输入记录，不纳入标注范围与完整写法列。','',
        '| 划分 | 连续词 | 句对 | 长度合格 | 有标注的已对齐词 | 人工范围内，有提示 / 全部 | 扩展到空白后不同，有提示 / 全部 |',
        '|---|---|---|---|---|---|---|']
    for split in SPLITS:
        for k,v in results[split]['edits'].items():
            c=v['counts']
            row(split,k,c['n'],c['available'],c['labeled'],ratio(v,'annotated'),ratio(v,'different'))
    s+=['','dev 的 10 词匹配有一个已对齐正文词落在修改范围却没有提示。它的两侧恰好都是同一个公式占位符。没有原式就无法判断数学表达是否一样。词串相同、词的完整写法相同、数值含义相同是三个不同的判断。','',
        '## 四　数据和复算','',
        'test 为 150 篇 208 个版本对，dev 另有 75 篇 113 个版本对。编辑范围是 69 篇 200 个 test 句对与 46 篇 200 个 dev 句对。整篇及编辑任务各自的两个划分内没有交叉论文，不把两类任务合并计数。test 的首次结果用于提出这一辅助显示，dev 在其他研发中也曾使用。没有新的独立盲测。','',
        '每个带区间的比例均按同一篇的版本成组重采样 5,000 次，区间是比值的 2.5% 和 97.5% 分位数。CSV 另列有效抽样数。某个偏差只涉及一篇时，排除该篇的重复样本分母为零。即使其余重复样本比例都是 100%，也无法支持对新论文的保证。','',
        '位置计算程序让同一稿件实际生成两张位置 CSV，逐字节核对加入提示前后的数据，核对替代片段原文和读数。Python 独立检查按原文中的连续六词及字节范围构建索引，对 721 对输入的三种长度逐个比较。test 的全部 408 对还要对上首次测量时的导出散列。完整源包中的 ambiguity.jsonl.gz 只保留匿名标识、计数、位置和散列。','',
        '偏移记录中的位置从 0 开始，句子按恢复顺序编号。noteCode 中第 1 位表示完整写法不同，第 2 位表示有另一处六词匹配。表内保留了不同长度重复命中的同一位置。']
    return ('\n'.join(s)+'\n').encode('utf8')

def products(data):
    g=summary(data)
    obj=dict(schema='paper-lens-alignment-warning-analysis/1',data=sha(RECORD.read_bytes()),
             method=sha((HERE/'ambiguity_tables.py').read_bytes()),seed=SEED,draws=DRAWS,results=g)
    summary_csv,case_csv=spreadsheets(data,g)
    return {RESULTS:enc(obj),SUMMARY:summary_csv,CASES:case_csv,REPORT:article(g)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true')
    opt=p.parse_args()
    if not __debug__:p.error('Assertions must be enabled.')
    out=products(retained())
    if opt.record and any(f.exists() for f in out):p.error('Use new output files only.')
    for path,payload in out.items():
        if opt.record:
            with path.open('xb') as f:f.write(payload)
        assert path.read_bytes()==payload
        print(path.name,'lines',payload.count(b'\n'),sha(payload))
