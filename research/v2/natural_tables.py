"""Paper-level intervals and a human-readable account of matched text in real revisions."""
import argparse
from collections import Counter
import csv
import io
import json
import math
import numpy as np
from natural_collect import rows
from natural_input import KS, PARTS, TYPES, STATES, WHY, HERE, STORE, enc, load, sha
SEED=202612240839
DRAWS=5000
OUT=HERE/'natural-results.json'
SUMMARY=HERE/'natural-rates.csv'
BREAKDOWN=HERE/'natural-counts.csv'
REPORT=HERE/'NATURAL.md'

def counters(group,i):
    by={}
    for r in group:
        v=r['trials'][i]
        assert v['k']==KS[i]
        c=v['counts']
        record=Counter(c)
        record['linked']=sum(c.get('words_'+k,0) for k in TYPES)
        record['different']=c.get('differentSurface',0)
        record['touched']=sum(c.get('touch_'+k,0) for k in TYPES)
        record['links']=sum(c.get('links_'+k,0) for k in TYPES)
        record['knownCompared']=c.get('right',0)+c.get('wrong',0)
        record['pairMoved']=int(c['moved']>0)
        record['pairComparable']=int(c['scored']>0)
        record['pairDisagreement']=int(c.get('otherLinks',0)>0)
        record['pairOutside']=int(c.get('unlisted',0)>0)
        record['pairKnownWrong']=int(c.get('wrong',0)>0)
        record['pairOverlap']=int(any(c.get(k+'_overlap',0) for k in ['before','after']))
        record['pairDifferent']=int(c.get('differentSurface',0)>0)
        record['pairWithContext']=int(c['moved_context']>0)
        for k in ('target','clear','kept','overlap','clean','equal','different','visible','total'):
            record['both_'+k]=sum(c.get(name+'_'+k,0) for name in ('before','after'))
        by.setdefault(r['paper'],Counter()).update(record)
    for c in by.values():
        c['papers']=1
        for k in ('pairMoved','pairComparable','pairDisagreement','pairOutside','pairKnownWrong',
                  'pairOverlap','pairDifferent','pairWithContext'):
            c[k.replace('pair','paper')]=int(c[k]>0)
    return [by[k] for k in sorted(by)]

def rates(part):
    fields=[('available','n'),('found','n'),('aligned','current'),('scored','aligned'),
            ('moved','scored'),('pairMoved','pairComparable'),('paperMoved','paperComparable')]
    if part=='papers':
        fields+=[('linked','aligned'),('otherLinks','aligned'),('missingLinks','aligned'),
                ('right','known'),('wrong','known'),('lost','known'),('right','knownCompared'),
                ('touched','links'),('movedKnown','right'),('movedLinked','moved'),('movedManual','moved'),
                ('entered','scored'),('left','scored'),('incomparable','aligned')]
        fields+=[('touch_'+t,'links_'+t) for t in TYPES]
        fields+=[('moved_'+x,x) for x in WHY[7:]]
    else:
        fields+=[('differentSurface','aligned'),('pairDifferent','found'),('pairOverlap','found')]
        for side in ['before_','after_','both_']:
            fields.extend((side+x,side+y) for x,y in [('overlap','kept'),('overlap','target'),
                ('clean','clear'),('equal','overlap'),('different','overlap'),('visible','total')])
    return fields

def sample(by,part):
    # The same random index stream is reused for the three choices of k.
    rng=np.random.default_rng(SEED)
    n=len(by)
    picks=rng.integers(0,n,(DRAWS,n))
    keys=sorted(by[0])
    assert all(set(v)==set(keys) for v in by)
    table=np.array([[v[k] for k in keys] for v in by],dtype='int64')
    # Number of times each article occurs in a bootstrap sample.
    weights=np.array([np.bincount(s,minlength=n) for s in picks])
    replicates=weights@table
    actual=dict(zip(keys,table.sum(axis=0).tolist(),strict=True))
    fields={}
    for x,y in rates(part):
        a,b=actual[x],actual[y]
        assert 0<=a<=b
        obs=replicates[:,keys.index(x)]
        base=replicates[:,keys.index(y)]
        keep=base>0
        lo,hi=np.quantile(obs[keep]/base[keep],[.025,.975]).tolist() if np.any(keep) else (None,None)
        fields[x+'/'+y]=dict(a=a,b=b,rate=a/b if b else None,lo=lo,hi=hi,defined=int(keep.sum()))
    return dict(counts=actual,rates=fields)

def compute(data):
    groups={part:{str(k):sample(counters([r for r in data if r['part']==part],i),part) for i,k in enumerate(KS)}
            for part in PARTS}
    return dict(schema='paper-lens-natural-analysis/1',files={f.name:sha(f.read_bytes()) for f in
          (STORE,HERE/'natural_tables.py')},seed=SEED,draws=DRAWS,results=groups)

def encode_table(head,body):
    x=io.StringIO(newline='')
    writer=csv.writer(x,lineterminator='\n')
    writer.writerow(head)
    writer.writerows(body)
    return x.getvalue().encode('utf8')

def spreadsheets(groups):
    r=[]
    counts=[]
    for part,options in groups.items():
        for k,view in options.items():
            for name,fields in view['rates'].items():
                r.append([part,k,*name.split('/'),*fields.values()])
            for name,n in view['counts'].items():
                counts.append([part,k,name,n])
    return (encode_table(['part','k','numerator','denominator','a','b','rate','low','high','validReplicates'],r),
            encode_table(['part','k','count','n'],counts))

def fmt(view,name,places=2):
    p=view['rates'][name]
    if not p['b']:return '—'
    rate=lambda x:f'{100*x:.{places}f}'
    return rate(p['rate'])+' ['+rate(p['lo'])+', '+rate(p['hi'])+']'

def article(g):
    qs=g['papers']
    primary=qs['10']['counts']
    paper='https://aclanthology.org/2022.emnlp-main.641/'
    data='https://github.com/chaojiang06/arXivEdits/tree/113913d68522c1c8428d8e191d5c9bed633da6ce/data'
    s=['# 两稿对照在真实修改中能找回哪些词','',
       '[操作步骤](../../docs/DRAFTS.md) · [原方案](natural-plan.md) · [冲突复核](AMBIGUITY.md) · [比例与区间](natural-rates.csv) · [逐项分母](natural-counts.csv) · [复现](REPRODUCE.md)','',
       '默认按 10 个词在段内寻找不重复的相同原文。'+str(primary['current'])+' 个新稿有效词中可对齐 '+str(primary['aligned'])+' 个。两版都能比较的 '+str(primary['scored'])+' 个词中，有 '+str(primary['moved'])+' 个进入或离开了提示窗。词本身相同，所处窗口可能改变。','',
       '在能由给定相同句唯一指定旧稿位置的 '+str(primary['known'])+' 个新稿词中，找到原位置 '+str(primary['right'])+' 个，未配 '+str(primary['lost'])+' 个，指向别处 '+str(primary['wrong'])+' 个。五处偏移来自同一篇论文里两段近乎相同的算法说明。跨句边界的一串文字在另一个位置更长。保留这项失败，并在读者打开这几个位置时给出可比较的备选上下文。','',
       '## 一　整篇相邻版本','',
       '[arXivEdits 数据]('+data+')与[论文]('+paper+')。官方 test 中 150 篇论文，208 个相邻版本对，按存档顺序在同段句间加空格、段间加空行，保留公式和引用占位符。程序选择纯文本、自动章节、物理 5% 档和快速检查。每种匹配长度都独立运行。给定链接不进入匹配和打分。和[整句稳定性研究](STABILITY.md)共用语料，统计范围不同。','',
       '下表比例为百分数，方括号是把同一论文的全部版本一起抽取，重复 5,000 次后的 95% 百分位区间。种子 202612240839。比值使用各论文计数之和。遇到分母为零时保留空结果。有效抽样次数另列在 CSV。','',
       '| 连续词 | 可匹配的版本对 | 对齐 / 新稿全部词 | 对齐占比 | 两侧可比 | 进入 | 离开 | 状态改变 / 两侧可比 | 涉及论文 |',
       '|---|---|---|---|---|---|---|---|---|']
    def row(*values):s.append('|'+'|'.join(map(str,values))+'|')
    def ratio(c,x,y):return str(c[x])+' / '+str(c[y])
    for k,d in qs.items():
        c=d['counts']
        row(k,ratio(c,'found','n'),ratio(c,'aligned','current'),fmt(d,'aligned/current'),c['scored'],
            c['entered'],c['left'],fmt(d,'moved/scored',3),ratio(c,'paperMoved','paperComparable'))
    s+=['','以选中词两侧窗口最先出现的差别归类。换参考线也可能同时改变长度。只记一类。不能用这些计数推断因果。','',
        '| 连续词 | 参照不同，变化 / 总计 | 长度不同 | 等长但输入不同 | 同窗同分 | 已对齐但不可比 | 未对齐 |',
        '|---|---|---|---|---|---|---|']
    for k,d in qs.items():
        c=d['counts']
        row(k,*[ratio(c,'moved_'+key,key) for key in ('reference','length','context','fixed')],
            c['incomparable'],c['missing'])
    s+=['','**与存档句对是否相符。** 下表先数至少有一个对齐词的给定句对，再看词位。完全相同、其他及人工链接互斥，人工优先。跨句的长串按每个词各自的两侧句号计算。存档没有标注全部合理的对应。','',
        '| 连续词 | 自动相同句 | 其他句对 | 人工句对 | 人工触及率 | 位于已知句对的词 | 两边各有别的链接 | 至少一侧未收录 |',
        '|---|---|---|---|---|---|---|---|']
    for k,d in qs.items():
        c=d['counts']
        row(k,*[ratio(c,'touch_'+t,'links_'+t) for t in TYPES],fmt(d,'touch_manual/links_manual'),
            ratio(c,'linked','aligned'),c['otherLinks'],c['missingLinks'])
    s+=['','**可以直接给出原词坐标的子集。** 取一对一、两版中各只出现一次且文字完全相同的对应句。再要求词元相对于句首的 UTF-16 区间表相同。只在这一层有足够证据把不同位置记为偏差。','',
        '| 连续词 | 坐标相同 | 其他位置 | 未配 | 检回占比 | 偏差涉及论文 | 原位置找回且移入或移出提示窗 |',
        '|---|---|---|---|---|---|---|']
    for k,d in qs.items():
        c=d['counts']
        row(k,ratio(c,'right','known'),c['wrong'],c['lost'],fmt(d,'right/known'),c['paperKnownWrong'],c['movedKnown'])

    s+=['','## 二　人工标记的改动范围','',
        '另取 69 篇论文中有逐词编辑范围的 200 个 test 句对。句子单独输入，和前表按整篇输入的结果不相加。按照[原始编辑任务](INTENT.md)的主标注，使用空白词位置作为分母。只要其中一个可见正文词对齐，就记这个空白词被覆盖。每一侧去重后合计。','',
        '| 连续词 | 达到长度 | 实际配上 | 被覆盖的未改位置 / 全部未改位置 | 占比 | 被覆盖的改动位置 / 全部改动位置 | 其中整个空白词仍相同 |',
        '|---|---|---|---|---|---|---|']
    for k,d in g['edits'].items():
        c=d['counts']
        row(k,ratio(c,'available','n'),ratio(c,'found','n'),ratio(c,'both_clean','both_clear'),
            fmt(d,'both_clean/both_clear'),ratio(c,'both_overlap','both_target'),c['both_equal'])
    s+=['','以默认长度为例，200 对中 6 对不足 10 词，另有 52 对虽达到长度但找不到可用串。5 对的 6 个正文位置落在人工修改的词内，旧稿和现稿各计 6 次。三处涉及连字符词的局部变化，一处涉及斜线后的大小写，两处只改了缩写后的句点。不能把看见相同的词根、前缀或后缀理解成整个词没改。复核时请看上下文和相连的符号。','',
        '## 三　验证边界','',
        '先由[产品程序](natural.cjs)运行所有输入，核对旧稿到新稿及反方向、原位、CSV 范围和显示状态。再由 [Python](natural_input.py) 分别按字节、句内位置和窗口首尾独立找对应。[计数程序](natural_collect.py)核对每个词的窗口类别、进入和离开以及未对齐。三档合计 1,224 次尝试，包含两侧不足所要求长度的情形。用的是同一份正文分词和快速评分。候选词没有重复计数，跨版本的重复观察保留。','',
        '这些历史文章没有可靠的用 AI 标注。自动链接、人工句对与人工改动范围都不是逐词作者来源。只检查了文字位置与读数归属。改动范围受标注规范、空白词与应用词的差异影响。[原始计数和区间](natural-results.json)。完整离线源码包还含逐稿无正文记录 `natural-pairs.jsonl.gz`。']
    return ('\n'.join(s)+'\n').encode('utf8')

def products(data):
    obj=compute(data)
    rates_csv,counts_csv=spreadsheets(obj['results'])
    return {OUT:enc(obj),SUMMARY:rates_csv,BREAKDOWN:counts_csv,REPORT:article(obj['results'])}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true')
    o=p.parse_args()
    if not __debug__:p.error('Assertions are required.')
    out=products(rows())
    if o.record and any(f.exists() for f in out):p.error('Use new output files only.')
    for f,buf in out.items():
        if o.record:
            with f.open('xb') as fp:fp.write(buf)
        assert f.read_bytes()==buf,f.name
        print(f.name,'lines',buf.count(b'\n'),sha(buf))
