"""Summarize locked authoring tests and transfer failures without retraining."""
import argparse
from new_revision_eval import (RESULT,ARMS,METHODS,read,dh,DEST,BUDGETS)
from new_revision_prepare import check_screen
from new_revision_source import CAT
from new_revision_score import TIME
from timeline_tables import p,f,ci,diff
HANDOUT=DEST.parent/'QUANTUM-REVISIONS.md'
LABELS={'half':'两稿词表','final':'同词表后稿','amount':'仅改动量','combined':'旧组合','luca':'Lukkinen','desklib':'Desklib'}
TITLES={'original':'自然修订','light':'局部润色','rewrite':'结构重写'}
def rate(facts):
    a,n,point,l,h=facts
    return f'{a}/{n} · {p(point)} {ci([l,h],100)}'
def make():
    data=read(RESULT);n=data['summary']['available'];counts=read(CAT)['counts'];total=data['summary']['total']
    zz=data['edits']
    def main(k,m='half',b='p05'):return zz[k]['main']['methods'][m][b]
    def count(k,m='half',b='p05'):return main(k,m,b)['detected']['rate'][0]
    miss=data['excluded']
    lines=[]
    def add(*s):lines.extend([*s,''])
    def row(*args):lines.append('| '+' | '.join(map(str,args))+' |')
    def head(*args):
        row(*args);row('---',*(['---:']*(len(args)-1)))
    add('# 历史润色试验的结果能否迁移到新的量子物理改稿？')
    base=main('light')['old']['rate'][0]
    add(f'**不能可靠迁移。** [第 28 节](TIMELINE.md)的两稿指标在同一档检出了 {p(data["prior"])} 的旧存档润色稿。换到本试验，共同可评估的 {n} 篇中，局部润色只检出 {count("light")} 篇，结构重写检出 {count("rewrite")} 篇。对自然修订的报警有 {base} 篇。不要凭这个信号断定是否用过写作工具。')
    add('## 试验对象')
    add('2019–2021 年每季度按日期取最早的 120 条 [arXiv 量子物理分类记录](https://info.arxiv.org/help/api/user-manual.html)。只使用[公开描述性元数据](https://info.arxiv.org/help/api/tou.html)，包括摘要，文末给出版本出处。按时间取样可能引入季节、年份和作者群偏差。')
    v=read(CAT)['selection']
    add(f'初始 1,440 个编号，剔除连通试查 {v["probe"]}、以往资料 {v["already studied"]}、非主类 {v["secondary"]}、单版 {v["one version"]}、时间越界 {v["date"]}。再对 {v["try"]} 篇的一版及公开后稿核对版次、共同署名、改动和题材，留下 {counts["ok"]} 篇。连续 18 词排重、长度和有效修改筛查后有 {len(check_screen())} 篇。取固定散列排在最前的 {total} 篇写作，其余仅增加自然修订对照。')
    add('同一篇的四个版本共享一个编号。A 是首版，B 是有共同署名的实际后稿，L 从 A 做局部英文编辑，R 从 A 重写信息结构。B 不能证明所有词由人写成。L 中只要有改动就按 AI 参与处理，即使只改了几个词。')
    add('同一开发主会话按顺序完成两种任务，写作时只向它提供 A 的原文。L 和 R 之间未提供对方作为修改底稿，但主会话可能记得先前编辑。它知道算法和历史表现，冻结前未调取 B 的内容或新分数。不同文本不等于独立写作者。不能由此推断其他作者、当代工具的一般错误率或跨生成器差异的原因。')
    add(f'三种修订的共同分母 {n}/{total}，跳过率 {p((total-n)/total)}。未进入共同分母的记录为 '+ '、'.join(str(y['number'])+'（'+y['reason']+'）' for y in miss)+'。保留这些改稿。按单项另算时重写共有 '+str(zz['rewrite']['population']['available'])+' 篇，可在附表核查。')
    add('来源、主题、时期、改动量与改写方式都可能影响分数。第 28 节是对 B 再做一次存档润色，此处直接编辑 A。不要把两项研究的差解释为单一因素的因果效应。')
    for k in ARMS[1:]:
        add('## '+TITLES[k]+'与自然修订')
        r=zz[k]['main']
        head('比较','AUC [95%]','同篇胜率','5% 档报警 [95%]','5% 档检出 [95%]','每千词报警','篇精确率','篇召回')
        for m in METHODS:
            x=r['methods'][m];u=x['p05']
            row(LABELS[m],f(x['auc'])+' '+ci(x['interval']),p(x['within']['value']),rate(u['old']['rate']),rate(u['detected']['rate']),f(u['old']['perK']),p(u['precision']),p(u['recall']))
        add('')
        head('两稿词表减去','检出差 [95%]','报警差 [95%]','增加/损失检出')
        for m,x in r['difference']['p05'].items():
            row(LABELS[m],diff(x['tp']),diff(x['fp']),f'{x["tp"]["gained"]}/{x["tp"]["lost"]}')
        add('')
        head('比较','1% 档报警 [95%]','1% 档检出 [95%]','每千词报警','单项 5% 档检出','单项 5% 档报警')
        for m in METHODS:
            u=r['methods'][m]['p01'];v=zz[k]['individual']['methods'][m]['p05']
            row(LABELS[m],rate(u['old']['rate']),rate(u['detected']['rate']),f(u['old']['perK']),rate(v['detected']['rate']),rate(v['old']['rate']))
        add('')
    add('各目标档位沿用第 28 节的阈值。单个率的区间为 Wilson 95%，单位是百分数。配对差用百分点，每篇为一组，重抽样 10,000 次。AUC 区间用其中 2,000 次。胜率为同一篇中改稿得分更高的比例，平手计半。名义区间未校正多重比较。精确率按两臂一样多计算。词级编辑在样本间不统一，没有逐词来源真值。')
    add('## 哪些稿件会触发提示')
    head('组别','改动量中位数','四分位数','对齐到至少一句修订','需核对条件等','两稿词表 5% 越线编号')
    for k,x in data['changes'].items():
        q=x['quartiles'];notes=x['revisions']
        row(TITLES[k],p(q[1]),p(q[0])+'–'+p(q[2]),notes['atLeastOneRevision'],notes['withClues'],'、'.join(map(str,data['alerts'][k]['above'])) or '无')
    add('')
    add('这里的对齐与条件检查是独立的阅读工具。提示缺失可能出自句子没有配对、范围变化不在规则内或确实没有相应变化。不能将它们当作语义正确率。见[主会话先行记录的编辑风险](REVISION-NOTES.md)。')
    head('改动量分档','自然修订','局部润色','结构重写')
    for i in range(len(data['changes']['original']['byMagnitude'])):
        group=[data['changes'][k]['byMagnitude'][i] for k in ARMS]
        row(f'{100*group[0]["low"]:g}–{100*group[0]["high"]:g}%',*[f'{x["hits"]["half"]} / {x["hits"]["final"]} / {x["n"]}' if x['n'] else '—' for x in group])
    add('')
    add('每格依次为两稿越线、只看后稿越线、该档篇数。左闭右开，最后一档包含上界。改动量由两版的最长公共单词序列计算。改动大小能区分本组两种任务，但大改也可能由作者亲自完成。')
    add('## 自然版本的扩展对照')
    head('方法','入选 · 5%','额外 · 5%','全部 · 5%','全部 · 1%')
    for m in METHODS:
        def how(k,b='p05'):return rate(data['control'][k]['rates'][b][m]['rate'])
        row(LABELS[m],how('selected'),how('additional'),how('full'),how('full','p01'))
    add('')
    add('## 人工审改后的越线次数')
    add('另用[参与者研究](PARTICIPANTS.md)中的计算机科学会议摘要。人修改已发表原稿或已生成的初稿，保留原标记中无 AI 协助的可用提交。本项的两种来源都是由人做最后一步。越线不能推出最后这轮是 AI 润色。物理阈值用于此处属于跨学科压力测试。')
    head('初稿','提交','可比较','跳过','两稿 5%','两稿 1%','末稿 5%','末稿 1%')
    for k,x in data['participation'].items():
        def cell(m,b):
            z=x[b][m]['article']
            return f'{z["above"]}/{z["total"]} · '+p(z['above']/z['total'])
        row(k,x['total'],x['evaluated'],'、'.join(a+' '+str(n) for a,n in x['missing'].items()),*[cell(m,b) for m in ['half','final'] for b in BUDGETS])
    add('')
    head('初稿','论文组数','按论文重抽样 95%','参与者组数','按参与者重抽样 95%')
    for k,x in data['participation'].items():
        y=x['p05']['half']
        row(k,y['article']['groups'],ci(y['article']['interval'],100),y['person']['groups'],ci(y['person']['interval'],100))
    add('')
    add('两列区间分别按论文、按人进行 10,000 次成组重抽样。它们对应两种相关性敏感性分析，没有同时修正交叉聚类。只保留匿名分组的次数，没有把稿件、姓名、键入过程或会话标识加入这份结果。')
    add('## 计时与来源')
    head('本机组件','初始化合计（秒）','打分合计（秒）','平均毫秒/输入','截断/输入')
    for k,x in read(TIME)['components'].items():
        row(LABELS[k],f(sum(x['setup'])),f(x['seconds']),f(x['mean']),f'{x["clipped"]}/{x["n"]}')
    add('')
    add('只计收集好的输入在本机 GPU 上批处理的时间。没有把检索、写作、人工复核、统计重抽样和布局时间计入逐条推理。')
    add('[预登记](PROTOCOL.md) · [源版本清单](quantum-revisions/sample.json) · [局部改动](quantum-revisions/L.jsonl) · [重写稿](quantum-revisions/R.jsonl) · [写作锁](quantum-revisions/locked.json) · [逐稿对照](quantum-revisions/application.json) · [统计结果](quantum-revisions/evaluation.json) · [复算](REPRODUCE.md)')
    add('L 的每一项为原句片段和替换片段，按 A 中的唯一命中位置从后向前替换。R 的文字为测试重写。同一编号的自然稿、轻改和重写都不能以原作者名义发布。下表链接到原作者、原文和论文记录。最后三列为 5% 档下的两稿词表判定。')
    head('编号','A 首版','B 后稿','B','L','R')
    for r in check_screen()[:total]:
        i=r['number'];code=r['code'];v=r['version'];prefix='https://arxiv.org/abs/'+code
        def flag(k):
            x=data['alerts'][k]
            return '越线' if i in x['above'] else '未越线' if i in x['belowOrAt'] else '共同分母外'
        row(i,f'[{code}v1]({prefix}v1)',f'[v{v}]({prefix}v{v})',*[flag(k) for k in ARMS])
    add('')
    return '\n'.join(lines).strip()+'\n'
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    a=parser.parse_args()
    r=make()
    if a.check:assert HANDOUT.read_text('utf8')==r
    else:HANDOUT.write_bytes(r.encode())
    print('Revision failure tables',dh(HANDOUT))
