"""Render the prespecified paragraph and sentence-window study from aggregate statistics."""
import argparse
from paragraph_eval import read,PRIMARY,METHODS,CUTS,TABLE,SECOND,TASKS,PAIRED,BOTH,gate,dh,BUDGETS
from paragraph_prepare import HERE,FRAME,PANEL
from paragraph_score import TIME
from edit_tables import percent,fmt,rate,change

OUTPUT=HERE/'PARAGRAPHS.md'
NAMES={'direct_rewrite':'直接改写','notes':'按笔记起草','continuation':'续写','topic':'给主题起草',
       'source':'改写和笔记','all':'一次全部','p05':'5%','p01':'1%','h':'原稿',
       'full':'整段','peak':'最高窗','physics':'原有分窗',
       'calibration':'校准样本量','test':'主测样本量','budget5':'原稿 5% 档','budget1':'原稿 1% 档',
       'falseDifference':'多报不超过 2 点','gain':'合并检出多至少 5 点','uncertainty':'配对区间下限大于 0',
       'paperWeight':'等篇权差值为正','section/introductionEnough':'引言篇数','section/introductionControl':'引言原稿',
       'section/introductionRecall':'引言检出','figureEnough':'图号篇数','figureControl':'图号原稿','figureRecall':'图号检出'}
def count(c):return str(c[0])+'/'+str(c[1])
def pctl(c):return percent(c['value'])
def interval(c):
    return (change(c['value'],c['ci']) if c['ci'] else percent(c['value']))
def auc(c):
    return fmt(c['value'])+(' ['+'–'.join(map(fmt,c['ci']))+']' if c['ci'] else '')
def metric(c):
    return pctl(c)+(' ['+'–'.join(map(percent,c['ci']))+']' if c['ci'] else '')
def trend(c):
    return ' / '.join(str(c[k]) for k in ('gained','lost'))
def cost(c):return count(c['rate'])+' · '+pctl(c)
def render():
    spec=read(PANEL);st=read(FRAME);cut=read(CUTS);s=read(TABLE);r=read(SECOND);clock=read(TIME)
    assert s['reference']==dh(CUTS) and r['primary']==dh(TABLE)
    decision=s['decision']
    assert gate(s,cut)==decision
    rows=s['tests'];both=rows[BOTH];h=s['original']
    control=h['methods'][PRIMARY]['p05']
    main=both['methods'][PRIMARY]['p05']
    lines=[]
    def p(*args):lines.extend([*args,''])
    def row(*args):lines.append('| '+' | '.join(map(str,args))+' |')
    def title(*args):row(*args);row(*['---']*len(args))
    p('# 科研正文是整段读，还是切成短窗读', '',
      '[预先登记](PROTOCOL.md) · [输入](paragraphs/inputs.json) · [标尺](paragraphs/reference.json) · [首次处理](paragraphs/primary.json) · [再次处理](paragraphs/followup.json) · [复现](REPRODUCE.md)')
    p('**'+('达到预定条件，允许作为独立可选对照。' if decision['enabled'] else
               '未达到全部预定条件，整段来源分数不进入应用。')+'** 唯一候选是 Desklib 整段模式。以下为独立于提示开发的静态科研论文数据，首次处理只用一次，不按结果另挑方法。')
    p('主要对照为 5% 目标。直接改写与按笔记起草的共同评测中，段内最高窗检出 '+cost(main['peak'])+
      '，整段检出 '+cost(main['full'])+'，变化 '+interval(main['change'])+' 个百分点。原稿报警从 '+cost(control['peak'])+
      ' 到 '+cost(control['full'])+'，变化 '+interval(control['change'])+' 个百分点。主要结果用实际可评价的衍生稿数作分母。')
    p('## 一　材料和可评价范围','',
      '[SciDet-Bench](https://github.com/SpeedAI-Lab/SciDet-Bench) 的[静态数据](https://huggingface.co/datasets/SpeedAI-Lab/SciDet-Bench/tree/5f0b7d0b1d38952e49c08f0d8fdbfd4575c04187/data)含 292 篇论文的 1,000 个原段、31,997 个生成段和 189,428 个再次处理段。参见[论文](https://arxiv.org/abs/2612.35160)。本地没有运行资料中的生成程序。原段沿用资料的标签，不能逐字证明作者身份。主测八个生成来源用作静态分层。只有直接改写和按笔记起草考核再处理。')
    p('按论文分组，与 '+format(spec['history']['previous'],',')+' 条早期输入核查连续 18 词和已知编号。'
      '按篇排除 5 篇，校准 114 篇，主测 173 篇。[追踪记录](paragraphs/panel.json)分列各次去重和分割。只纳入单个英文正文段，90–360 有效词，原段和衍生稿都要可评，所有分类器的所有读法均未截断。'
      '完整段落从段首读到段末。普通窗口用该段单独输入时的实际切分，起止标点和边界符号可能有差异。阈值分别按全段原稿和每段最高值校准，严格超过才提示。原有分窗列按每个窗口现有的 Physics 阈值，只要有一个触发即算一段。')
    title('版本','原始候选','长度或结构筛除等','剩余','任一截断','可评','完整占比','切为多窗 / 筛后')
    for k,name in [('cal/h','校准原段'),('test/h','主测原段'),('test/a','一次生成'),('test/b','二次改写')]:
        group=st['groups'][k];inputs=s['counts'][k]
        n=sum(inputs.values());ok=inputs['ready'];eligible=group['eligible']
        assert eligible==ok+inputs.get('clipped',0)
        row(name,n,n-eligible,eligible,eligible-ok,ok,percent(ok/n),str(eligible-group.get('oneWindow',0))+'/'+str(eligible))
    p('', '单版本可评还需满足配对条件。每一行的原稿只计一次。完整的缺失交叉原因在首次处理及再次处理 JSON 的 skipped 中。')
    title('配对目标','可评 / 候选','跳过','论文','不同原段','多窗版本','有效词')
    def cases():
        yield '主测原稿',h
        for k in [*TASKS,BOTH,'all']:yield NAMES[k],rows[k]
        for k in [*PAIRED,BOTH]:yield '二次 · '+NAMES[k],r['tests'][k]
    for label,a in cases():
        row(label,str(a['n'])+'/'+str(a['offered']),percent(1-a['n']/a['offered']),a['papers'],a['originals'],a['split'],a['words'])
    p('', '## 二　校准和主测原稿','',
      'Desklib 和 luca 是本地独立分类软件。cross 是离线修订措辞，contrast 是离线正文对照。cross 在非 120 词处作试验性外推，原有分窗在该处回落到 contrast。阈值不使用任何来源任务或章节。区间为 95%。Wilson 只展示单次计数的名义不确定度。主要比率与差按论文和同稿的全部变体整组重采样 10,000 次，AUC 整组重采样 2,000 次，校准线固定。差为整段减最高窗，单位为百分点。')
    title('方法','目标','读法','界值','校准计数','原稿 · Wilson','原稿 · 按论文抽样','每千词','报警词覆盖','有报警的论文')
    for m in METHODS:
        for b in BUDGETS:
            for a in ['peak','full','physics']:
                cell=h['methods'][m][b][a]
                cfg=cut['methods'][m].get(a)
                row(m,NAMES[b],NAMES[a],fmt(cfg['cuts'][b],5) if cfg else '分窗各自',
                    count(cfg['actual'][b]) if cfg else '—',rate(cell['rate']),metric(cell),fmt(cell['perK']),
                    percent(cell['coverage']),str(cell['anyPaper'])+'/'+str(h['papers']))
    p('', '每千词按报警段数除以可评总词数再乘千。报警词覆盖按整段计，不定位其中哪一词来自改写。')
    title('方法','目标','原稿变化','等篇权变化','新增 / 消失','整段减原有分窗')
    for m in METHODS:
        for b in BUDGETS:
            c=h['methods'][m][b]
            row(m,NAMES[b],interval(c['change']),percent(c['change']['equalPaper']),trend(c['change']),interval(c['vsApp']))
    p('', '## 三　首次处理与二次改写的检出','',
      '同一行比较的是完整可比的同一批原稿与衍生稿。原稿控制组在不同任务中的分母可能有差异。任务对应的原稿精确计数及 Wilson 区间见 JSON 的 matched。续写部分不含上游给定的首句。')
    for b in BUDGETS:
        p('### '+NAMES[b]+' 目标')
        title('任务','方法','原有分窗','最高窗','整段','变化 · 论文区间','等篇权变化','新增 / 消失')
        for label,z in list(cases())[1:]:
            for m in METHODS:
                cell=z['methods'][m][b]
                row(label,m,cost(cell['physics']),cost(cell['peak']),cost(cell['full']),interval(cell['change']),
                    percent(cell['change']['equalPaper']),trend(cell['change']))
        p('')
    p('### AUC 与配对区间','',
      '每个可比较的原段作一次对照，正例为这个任务的所有对应稿。等篇权先在论文内平均，再在论文之间平均。')
    title('任务','方法','最高窗','整段','整段减最高窗','等篇权整段')
    for label,z in list(cases())[1:]:
        for m in METHODS:
            u=z['methods'][m]['auc']
            row(label,m,auc(u['peak']),auc(u['full']),auc(u['change']),fmt(u['full']['equalPaper']))
    p('', '## 四　引言、物理和带图段落','',
      '首次处理只合并直接改写和按笔记起草，5% 目标。section 和 field 使用数据集原段标记。figure 只要求原段有明确数字图号，cue 还要求同句有现有趋势、比较或解释线索。bothFigure、bothCue 还要求衍生稿有对应线索，不保证图号相同。similarLength 限有效词差在原段的 10% 以内。bothSplit 要求双方均切为多窗。short 为原段 90–149 词，long 为 150–360 词。分层之间可重叠，原段数不足或仅在正例上定义时不推断误报。')
    title('范围','方法','原段可用 / 候选','原段最高窗','原段整段','论文','变体可用 / 候选','最高窗检出','整段检出','变化 · 论文区间')
    for key,z in s['bySourceTask'].items():
        negative=s['byOriginal'].get(key)
        if not z['n']:continue
        for m,v in z['methods'].items():
            c=v['p05']
            a=negative['methods'][m]['p05'] if negative and negative['n'] else None
            row(key,m,str(negative['n'])+'/'+str(negative['offered']) if negative else '—',
                cost(a['peak']) if a else '—',cost(a['full']) if a else '—',z['papers'],
                str(z['n'])+'/'+str(z['offered']),pctl(c['peak']),pctl(c['full']),interval(c['change']))
    p('', '## 五　仅在完整六种后处理都可评的同稿上追踪','',
      '一次生成稿及其原段必须也可评。首次与二次的分母完全配对。二次平均先在每个初稿的六种版本间取平均。全六次为同一初稿的六个衍生版本均触发，不要求初稿也触发。多次可评的稿可能更短。这个表限定适用范围，不能外推到未入组的长稿。')
    title('任务','论文','完整初稿 / 全部初稿','方法','目标','读法','初稿检出','二次平均','变化 · 论文区间','六个均检出','至少一个')
    for k,z in r['tests'].items():
        if 'common' not in z:continue
        co=z['common']
        for m in METHODS:
            for b in BUDGETS:
                for a in ['peak','full']:
                    t=co['methods'][m][a+'-'+b]
                    row(NAMES[k],co['papers'],str(co['n'])+'/'+str(co['offered']),m,NAMES[b],NAMES[a],
                        pctl(t['initial']),pctl(t['mean']),interval(t['delta']),pctl(t['allSix']),t['any'])
    p('', '## 六　同一输入为什么会有不同结果','',
      '以下是主测结束后做的[原因分解](paragraphs/boundaries.json)。分别按每个输入自身的词数分组。固定最高窗原始分数，代入整段界值，观察单独放宽界值会发生什么，再对换两者。交叉两列没有重新校准，不能作为可替换的产品规则。完全相同要求实际分类文本一致。')
    title('档','来源','本次切窗','输入','最高窗','整段','最高窗用整段线','整段用最高窗线','新增 / 消失')
    for b in BUDGETS:
        for k,x in read(HERE/'paragraphs'/'boundaries.json').items():
            tag,sub=k.split('/');q=x[b]
            row(NAMES[b],'原稿' if tag=='original' else '改写和笔记',
                {'all':'全部','single':'单窗','multiple':'多窗','identical':'单窗且文本完全相同'}[sub],
                q['n'],q['peak'],q['full'],q['peakAtFull'],q['fullAtPeak'],str(q['gained'])+' / '+str(q['lost']))
    check=read(HERE/'paragraphs'/'parity.json')
    p('', '5% 档净增 613 次检出。单窗增 632，多窗减少 19。单窗中有 571 次只需改变界值。总体原稿报警相等也掩盖了单窗原稿多报 10 段、多窗原稿少报 10 段的差异。1% 档整段少检出 132 次。原稿与衍生稿同时切窗的子集见第四节。',
      '', '在实际产品切分、合并重复输入和判定模块中[回放](paragraphs/parity.json) '+format(check['n'],',')+' 段和 '+format(check['slots'],',')+' 个整段与分窗位置。对齐原始文本指纹，两档核对 '+format(check['tests'],',')+' 个结果，其中 '+str(check['clipped'])+' 段因截断保留判断。回放复用分类原始输出，检验程序与研究的一致性。')
    p('', '## 七　准入复核和计算成本')
    title('预设检查','达到')
    for k,v in decision['requirements'].items():row(NAMES.get(k,k),'是' if v else '**否**')
    p('', '各项条件须全部达到。每一次完整段落和所有分窗的单一输入做了哈希去重。下表记录批量处理的分类耗时，冷启动和界面延迟另计。')
    title('组件','输入数','截断数','总秒数','平均毫秒 / 输入','批次上限')
    for m,z in clock['classifiers'].items():row(m,z['n'],z['clipped'],fmt(z['seconds'],2),fmt(z['perInputMs']),z['batch'])
    p('', '不同学科内的论文选择、段落长度和处理方式均可能影响观察到的结果。论文分组不排除外部分类器训练集重合。已有同一生成来源或改写程序的文本会同时出现在许多篇论文里。置信区间没有覆盖更换生成来源、改写工具或校准数据产生的额外误差。')
    return '\n'.join(lines).rstrip()+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    output=render()
    if a.check:assert OUTPUT.read_text('utf8')==output
    else:OUTPUT.write_text(output,encoding='utf8',newline='\n')
    print(OUTPUT.name,len(output),'characters')
