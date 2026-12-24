"""Build the field transfer report from a frozen study without source text or weights."""
import argparse
from field_eval import CALIBRATION,RETRIEVAL,MAIN,BUDGETS,ENGINES,SCHEMES,RECEIPT,read,GROUPS,TASKS
from field_run import FRAME
from edit_tables import fmt,percent,rate,bounds,change
from measure import HERE

OUTPUT=HERE/'FIELDS.md'
NAMES=dict(quantum='量子',physics='其他物理',cs='计算机科学',later='较晚',test='主测',cal='校准',
           write='起草',complete='接写',polish='润色',p05='5%',p01='1%',
           archive='档案',physics_cut='Physics',pool='合并',field='分领域')
def show(x):return percent(x['rate'][2])
def count(x):return f"{x[0]}/{x[1]}"
def delta(x):return change(x['value'],x['ci9833'])
def yes(v):return '是' if v else '否'
def detail(x):return show(x)+' · '+rate(x['rate'])
def render():
    x=read(RETRIEVAL)
    cfg=read(CALIBRATION)
    spec=read(RECEIPT)
    sources=read(FRAME)
    lines=[]
    def p(*s):lines.extend([*s,''])
    def row(*args):lines.append('| '+' | '.join(map(str,args))+' |')
    def title(*s):row(*s);row(*['---']*len(s))
    def cases():
        for g in GROUPS:
            for h in ('test','later'):
                yield g,h,NAMES[g]+' · '+NAMES[h],x['groups'][g][h]
    def fields():
        for g,h,label,case in cases():
            for task in TASKS:
                yield label,NAMES[task],case['tasks'][task]
    p('# 同一套检测分数，在不同领域应如何解释',
      '', '[主报告](REPORT.md) · [预先规定的判据](PROTOCOL.md) · [选择与重合](fields/selection.json) · [标尺](fields/calibration.json) · [逐项统计](fields/comparison.json) · [无原文分数](fields/scores.json.gz)')
    p('使用 [GPABench2 的论文摘要与已有变体](https://github.com/liuzey/CheckGPT-v2/tree/7843f674c6d167e4e7baa1dc32b62530a6fa4ee6/GPABench2)。'
      '量子只取首分类 quant-ph，物理对照排除含 quant-ph 的交叉稿，计算机科学只取 arXiv 编号。每个领域留出时间较晚的一组，其他论文独立分配校准和主测。较晚组与早期组的边界月份可以相同。'
      '数据中的生成条件较早，原稿的真实写作过程未知。原稿报警按数据集约定计为误报。')
    p('## 预先指定的产品判据',
      '', '主判据只看排名加措辞组合。校准和主测各需至少 800 份可评价原稿，较晚组至少 300 份。'
      '两测试组的原稿报警需要在 5% 档不超过 7%，1% 档不超过 3%。再满足预先规定的检出提高或误报降低条件之一。'
      '通过只允许提供可选的领域参照，保留原始分数。')
    title('组别','数据量','两档误报','主测提升且较晚组同向的任务','检出准入','降误报准入','可选显示')
    for g in GROUPS:
        q=x['groups'][g]['decision']
        assert q['engine']==MAIN
        row(NAMES[g],yes(q['data']),yes(q['budget']),'，'.join(NAMES[t] for t in q['clearTaskGains']) or '无',
            yes(q['gain']),yes(q['reducedFalseAlarms']),yes(q['enabled']))
    p('', '## 分母和覆盖',
      '', f"初选 {len(spec['panel']):,} 篇，含 {spec['candidates']:,} 份原稿和变体。连续 18 词核对 {spec['history']:,} 份历史文本。"
      f"与历史有重合的 {spec['prior']:,} 篇，同批不同论文有重合的 {spec['shared']:,} 篇，两类都命中的 {spec['prior']+spec['shared']-len(spec['panel'])+sum(spec['retained'].values()):,} 篇。"
      f"整篇排除后保留 {sum(spec['retained'].values()):,} 篇。校准只取原稿，主测和较晚组每篇各构造 7 份。应用解析后 {sources['retained']:,} 份进入打分。"
      '所有方法只比较共同可评价的记录，要求单摘要 80–360 个有效词、两种分类器均未截断。')
    title('领域','分组','编号年月','去重后','可比原稿','可比比例','解析或长度跳过','分类器截断')
    for g in GROUPS:
        for h in ('cal','test','later'):
            key=g+'/'+h
            total=spec['retained'][key]
            z=cfg['groups'][g] if h=='cal' else x['groups'][g][h]['original']
            assert z['n']+z['parse']+z['clipped']==z['offered']==total
            row(NAMES[g],NAMES[h],'–'.join(map(str,spec['dates'][key])),total,z['n'],percent(z['n']/total),
                z['parse'],z['clipped'])
    p('','主表每篇每项任务只取预先指定的一个提示。接写用原稿前半句数向下取整，再拼接既有接写。'
       '“重复开头”表示接写的前 12 个词与原稿开头相同。相同表示解析后内容相同。下列分母均从已去重论文开始。')
    title('样本','任务','可比 / 提供','跳过率','原稿 / 变体词数','相同','重复开头','接写词占比')
    for label,task,options in fields():
        u=options['primary']
        row(label,task,f"{u['n']}/{u['offered']}",percent(1-u['n']/u['offered']),
            f"{u['originalWords']:,} / {u['variantWords']:,}",u['identical'],u['repeated'],
            percent(u['tail']/u['variantWords']) if task==NAMES['complete'] else '—')
    p('', '## 两个预算下的原稿报警',
      '', '每个格为全组可比原稿。档案与 Physics 沿用已有标尺。合并与分领域用独立原稿的有限样本上尾名次，严格大于界值才提示。'
      '分领域列给出比例、计数和 Wilson 95% 区间。变化为分领域减 Physics，括号内为论文配对重采样 10,000 次的 98.33% 区间，单位为百分点。每千词按提示次数计，覆盖按提示摘要的全部有效词计。')
    title('样本','目标','方法','档案','Physics','合并','分领域','变化','每千词','覆盖')
    for g,h,label,case in cases():
        for b in BUDGETS:
            for m in ENGINES:
                y=case['original']['methods'][m][b];r=y['field']
                row(label,NAMES[b],m,*(show(y[k]) for k in SCHEMES[:-1]),detail(r),delta(y['change']),fmt(r['perK']),percent(r['coverage']))
    p('', '## 变体检出与原始区分度',
      '', 'rank 为连续排名，shift 为措辞，combined 为二者的既有组合，desklib 和 luca 为本机独立分类组件。'
      'AUC 按论文配对重采样 2,000 次，给出 95% 区间，只受排序影响。各标尺比较同一批可比稿件。'
      '同稿原文列只看本任务保留的配对，与上表的全组原文分母不同。变体检出的变化与上表定义一致。区间反映测试样本波动，未包含重新校准的不确定性。')
    for b in BUDGETS:
        p('','### 目标 '+NAMES[b])
        title('样本','任务','方法','AUC','档案','Physics','合并','分领域','变化','同稿原文','覆盖')
        for label,task,options in fields():
            for m in ENGINES:
                z=options['primary']['methods'][m];y=z[b]
                row(label,task,m,bounds(z['auc']),*(show(y[k]['variant']) for k in SCHEMES[:-1]),detail(y['field']['variant']),
                    delta(y['change']),show(y['field']['original']),percent(y['field']['variant']['coverage']))
    p('','## 预先指定的提示与重复开头检查',
      '', '组合分数在分领域 5% 标尺上的计数和 AUC。两种提示列使用各自可比的样本。最后一列只去掉主表中重复开头的接写，供检查重建方法敏感程度。没有把这些分组重新计入主分析。')
    title('样本','任务','预定提示','提示 1','提示 4','去重复开头')
    for label,task,options in fields():
        def brief(k):
            if not options.get(k,{}).get('n'):return '—'
            z=options[k]['methods'][MAIN]
            return count(z['p05']['field']['variant']['rate'])+' · '+fmt(z['auc'][0])
        row(label,task,*map(brief,['primary','1','4','noRepeat']))
    p('','## 已知的另一批参与者审改资料',
      '', '将计算机科学组的界值套到[已有的参与者配对](PARTICIPANTS.md)。描述性复查，每列为起稿到实际提交稿的提示数。原始出版摘要与 AI 草稿按来源分组。先前已查看这些分数，不能再用来选阈值。')
    title('方法','目标','起稿来源','档案','Physics','合并','分领域')
    for m in ENGINES:
        for b in BUDGETS:
            for key,name in [('Human','论文'),('AI','AI')]:
                def cell(k):
                    a=x['others']['methods'][m][b][k][key]
                    return f"{a['start'][0]} → {a['end'][0]} / {a['end'][1]}"
                row(m,NAMES[b],name,*map(cell,SCHEMES))
    p('', '单摘要的整体报警只能表示值得复核，无法确定接写边界或推断具体作者。分类器训练集与这些论文是否重合未知。[复现步骤](REPRODUCE.md)包含本地重新计算方法。')
    return '\n'.join(lines).rstrip()+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    out=render()
    if args.check:assert OUTPUT.read_text('utf8')==out
    else:OUTPUT.write_text(out,encoding='utf8',newline='\n')
    print(OUTPUT.name,len(out),'characters')
