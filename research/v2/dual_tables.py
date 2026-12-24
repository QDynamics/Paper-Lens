"""Render the numbered figure detector experiment without changing its decisions."""
import argparse
from dual_eval import (BASE,RESULT,CONFIG,FORMS,HISTORY,read,dh,PRIMARY,SINGLE,METHODS,BUDGETS,qualifies)
from dual_articles import PANEL,HERE
from dual_score import TIME,INVENTORY,LEDGER
from dual_uncertainty import OUT,ORDER
from edit_tables import fmt,percent,change
OUTPUT=HERE/'DUAL.md'
NAMES={'desklib':'Desklib','luca':'Lukkinen','contrast':'正文对照','cross':'修订措辞','both':'两分类器',
       'deskWord':'Desklib 加措辞','lucaWord':'Lukkinen 加措辞','three':'三种合用',
       'raw':'原始文本','spaced':'整理空格','ctrl':'原稿报警','tp':'改写检出',
       'paired':'配对','cue':'解读线索','unscreened':'未剔除重合','local':'仅新图段界值','guard':'双重约束',
       'p05':'5%','p01':'1%','calibration':'新原稿定界','guardSet':'早期物理定界','original':'全部原稿',
       'paraphrase':'全部改写','cueOriginal':'有线索原稿','cueVariants':'有线索改写',
       'comparable':'只含 0 和 2','boundary':'同时有 0 和 2','other':'含 1 或 3'}
def name(key):return NAMES.get(key,key)
def count(r):return str(r[0])+'/'+str(r[1])
def rate(r):return f'{count(r)} · {100*r[2]:.2f}% [{r[3]*100:.1f}–{r[4]*100:.1f}]'
def pct(r,ci=None):
    return percent(r)+(f' [{100*ci[0]:.1f}–{100*ci[1]:.1f}]' if ci else '')
def ci(r):return fmt(r['value'])+' ['+'–'.join(map(fmt,r['ci']))+']'
def point(r,k,m,b='p05',a='guard'):
    if not r['n'] or k not in r['methods'][m]:return '—'
    return rate(r['methods'][m][k][a][b])
def render():
    x=read(RESULT);c=read(CONFIG);q=read(OUT)
    src=read(PANEL);inv=read(INVENTORY);clock=read(TIME)
    assert x['config']==dh(CONFIG) and q['result']==dh(RESULT)
    assert c['source']==dh(INVENTORY) and c['scores']==dh(LEDGER)==clock['ledger']
    assert x['decision']==qualifies(x)
    ok=x['decision']['enabled']
    lines=[]
    def p(*parts):lines.extend([*parts,''])
    def row(*items):lines.append('| '+' | '.join(map(str,items))+' |')
    def head(*items):row(*items);row(*['---']*len(items))
    p('# 带数字图号的正文，两个分类器合用能否减少漏检','',
      '[预先登记](PROTOCOL.md) · [筛选](dual/screening.json) · [分组和输入](dual/inputs.json) · [界值](dual/calibration.json) · [主测](dual/analysis.json) · [补充核对](dual/uncertainty.json) · [复现](REPRODUCE.md)')
    u=x['raw']['paired']
    decision='所有准入条件达到，限用户主动选择的第二意见。' if ok else '未满足所有准入条件。应用不提供这个组合分数。'
    p('**'+decision+'** 只考核 120 个有效词、包含明确数字图号的科研正文。按论文配对，不要求两个窗口来自同一段。'
      '5% 目标采用同时约束新图段和早期物理原稿的两条线中较严的一条。')
    head('主测','配对原稿报警','配对改写检出','全部原稿报警','配对 AUC')
    for m in ORDER:
        row(name(m),point(u,'ctrl',m),point(u,'tp',m),point(x['raw']['original'],'ctrl',m),ci(u['methods'][m]['auc']))
    p('', '## 一　样本与可评价比例','',
      '[DAGPap24](https://github.com/ChamezopoulosSavvas/DAGPap24) 的[任务说明](https://aclanthology.org/2024.sdp-1.2/)及本地原始词位标签用于测试。'
      '20,000 个测试编号包含全体开发编号。排除开发和以前研究中用过的编号后，对 4,899 篇独立编号预先切分。对照 '+format(src['history']['previous'],',')+
      ' 条旧输入检查连续 18 词重合，按篇剔除。不能据此证明没有训练集重叠。所有切窗按原文 UTF-16 位置对齐。'
      '标签 0 为资料原文，2 为 ChatGPT 改写。1 和 3 是同义词替换和 T5 摘要，这两类单列。')
    head('分组','论文','原始所有窗','合格 120 词正文窗','数字图号窗','排重后论文','重合窗','截断窗','进入比较','占数字图窗')
    for k in ['cal','test']:
        n=src['counts'][k];z=x['counts'][k]
        row(k,n['papers'],n['total'],n['eligible'],n['numbered'],n['clean'],z.get('overlap',0),z.get('clipped',0),
            z['included'],percent(z['included']/n['numbered']))
    p('', '计数中截断与重合可能交叉。主测每篇每类用同一固定哈希选一个纯窗，按论文交集配对。窗口内的趋势、比较或解释线索必须与数字图号同句。未出现这类词不排除真正解读，有这些词也不能证明解释正确。')
    head('组别','文章','原稿窗','改写窗','原稿空格改动','改写空格改动')
    sets=['calibration','guard','original','paraphrase','paired','cueOriginal','cueVariants','cue','unscreened']
    for k in sets:
        y=x['raw'][k]
        row(name(k if k!='guard' else 'guardSet'),y['papers'],y['originals'],y['variants'],*y['changed'])
    p('', '## 二　固定组合与分布变化','',
      '先在旧的 '+str(c['archive']['n'])+' 个校准图窗上分别记录 Desklib 与 Lukkinen 的原始分类分。'
      '对每路当前分数，取历史原分不低于它的个数再加一。两数相乘取负，越接近零越偏向两路同时处于上尾。'
      '没有独立性假设，也不能解释为生成概率。各方法各自校准，严格超线才提示。标点整理仅收紧指定空格，所有词元须一致，重新固定历史排序与校准。'
      '表内报告命中数、分母、百分比与名义 Wilson 95% 区间。每千词按一次报警除以 120 词折算。'
      '合用措辞的三个额外组合只作描述，不能替代预先指定的两分类器组合。')
    head('文本','方法','目标','图段线','早期物理线','采用','图段原稿报警','早期物理报警')
    for f in FORMS:
        for m in METHODS:
            for b in BUDGETS:
                z=c[f]['cuts'][m]
                row(name(f),name(m),name(b),*(fmt(z[a][b],5) for a in ['local','early','guard']),
                    point(x[f]['calibration'],'ctrl',m,b),point(x[f]['guard'],'ctrl',m,b))
    p('', '## 三　独立留出的所有配对与线索子组','',
      'AUC 在所有成对文章中交叉比较两类得分，完全相同的分数计半。以文章为单位成组重采样 2,000 次估计 AUC 区间。所有其他配对差重采样 10,000 次，固定界值，区间不覆盖分类器训练和重新校准的不确定性。')
    for f in FORMS:
        for group in ['paired','cue','unscreened']:
            y=x[f][group]
            if not y['n']:continue
            p('### '+name(f)+' · '+name(group)+' · '+str(y['n'])+' 篇')
            head('方法','目标','原稿双约束','改写双约束','原稿每千词','原稿只用图段线','改写只用图段线','AUC')
            for m in METHODS:
                for b in BUDGETS:
                    row(name(m),name(b),point(y,'ctrl',m,b),point(y,'tp',m,b),fmt(y['methods'][m]['ctrlPerK'][b]),
                        point(y,'ctrl',m,b,'local'),point(y,'tp',m,b,'local'),ci(y['methods'][m]['auc']) if b=='p05' else '同上')
            p('')
    p('### 组合减单一组件','',
      '新增和消失均在同一类上计数。原稿的正差为多报，改写的正差为多检出。变化单位为百分点。分别给出普通 95% 和同时比较两个组件的 97.5% 区间。')
    head('文本','组别','组件','目标','原稿差 95%','改写差 95%','改写差 97.5%','改写新增 / 消失','AUC 差 95%')
    for f in FORMS:
        for k in ['paired','cue']:
            if not x[f][k]['n']:continue
            for m in SINGLE:
                for b in BUDGETS:
                    o=x[f][k]['change'][m]
                    a=o['ctrl']['guard'][b];z=o['tp']['guard'][b];d=q[f]['auc'][m]
                    row(name(f),name(k),name(m),name(b),change(a['value'],a['ci']),change(z['value'],z['ci']),
                        change(z['value'],z['ci975']),str(z['won'])+' / '+str(z['lost']),
                        ci(dict(value=d['point'],ci=d['ci'])) if k=='paired' and b=='p05' else '—')
    p('', '### 单侧材料与整篇负担','',
      '以所有有原稿的论文各取一窗。全扫列改用这些论文的全部纯原稿图窗，统计每篇至少一处误报。只有改写的一侧也独立统计。')
    head('文本','方法','目标','每篇一原稿窗','全部纯原稿窗','至少一处报警的论文','每篇一改写窗','线索原稿','线索改写')
    for f in FORMS:
        for m in ORDER:
            for b in BUDGETS:
                t=q[f]['papers'][m][b];y=x[f]
                row(name(f),name(m),name(b),point(y['original'],'ctrl',m,b),rate(t['windows']),rate(t['papers']),
                    point(y['paraphrase'],'tp',m,b),point(y['cueOriginal'],'ctrl',m,b),point(y['cueVariants'],'tp',m,b))
    p('', '## 四　把一整个窗口当作复核区域','',
      '标签 0 与 2 的位置各计一次。精确率为被标记的 2 类词占所有被标记的 0、2 类词的比例。召回为 2 类词被覆盖的比例。误标覆盖为 0 类词被覆盖的比例。只含两类的所有窗与跨越两类边界的子组分别按篇重采样，给 95% 区间。表中各指标为百分数。')
    head('文本','范围','论文','窗数','方法','目标','精确率','召回','F1','误标覆盖')
    for f in FORMS:
        for sub in ['comparable','boundary']:
            a=x[f]['tokens'][sub]
            for m in ORDER:
                for b in BUDGETS:
                    y=a['methods'][m][b];interval=q[f][sub][m][b]
                    row(name(f),name(sub),a['papers'],a['windows'],name(m),name(b),
                        *(pct(y[k],interval[k]) for k in ['precision','recall','f1','spill']))
    p('', '含标签 1 或 3 的其他窗口单列。每一格为该类被标记词数与该类全部词数。')
    head('文本','方法','目标','窗口','0 原稿','1 同义词','2 改写','3 摘要')
    for f in FORMS:
        a=x[f]['tokens']['other']
        if not a['windows']:continue
        for m in ORDER:
            for b in BUDGETS:
                y=a['methods'][m][b]
                keys=[y['original'],y['other'][0],y['rewrite'],y['other'][1]]
                row(name(f),name(m),name(b),a['windows'],*(count(z) for z in zip(keys,a['labels'],strict=True)))
    p('', '## 五　用已有科研材料检查误报','',
      '这些结果来自已观察材料，只作迁移核对。early 用于保护原稿。expert 是单独的专家图像摘要。每行依次列出符合数字图号要求、其余窗口、全部。这三列共用主试验的原始输入界值，后两列用于说明超出范围的后果。')
    head('组别','方法','目标','匹配原稿','范围外','全部')
    tr=x['transfer']
    for k in HISTORY:
        for m in ORDER:
            for b in BUDGETS:
                row(k,name(m),name(b),*(point(tr[t][k],'ctrl',m,b) for t in ['controls','unmatched','all']))
    p('', '[SciDet-Bench](https://github.com/SpeedAI-Lab/SciDet-Bench) 使用可独立提取的 120 词窗。这里按窗统计，论文、原段、多个生成变体和分窗相关，Wilson 区间仅用于展示规模。')
    head('范围','任务','论文','不同原段','稿件段数','窗数','方法','5%','1%')
    for k in ['paragraphs','otherParagraphs']:
        for task,t in tr[k].items():
            for m in ORDER:
                row('匹配' if k=='paragraphs' else '范围外',task,t['papers'],t['parents'],t['paragraphs'],t['n'],name(m),
                    *(point(t,'ctrl' if task=='original' else 'tp',m,b) for b in BUDGETS))
    p('', '## 六　预先约定的判断','',
      '每项均须达到。迁移条件带最小样本量。分母不足时只记为未触发，不视为证明了低误报。')
    head('条件','观察')
    for k,v in x['decision']['conditions'].items():
        result='通过' if v else '**未达到**'
        if k in tr['controls'] and tr['controls'][k]['n']<100:result='未触发，少于 100'
        if k=='paragraphs' and tr['paragraphs']['original']['n']<30:result='未触发，少于 30'
        row(k,result)
    p('', '## 七　分数重现与计算时间','',
      '与旧图号试验中完全同输入、不同推理批次的分类记录核对。跨线统计固定本次各方法的较严格界值。')
    head('版本','方法','数量','浮点结果有差','最大绝对差','超过 0.001','5% 跨线','1% 跨线')
    for f in FORMS:
        for m in SINGLE:
            z=q[f]['repeat'][m]
            row(name(f),name(m),z['n'],z['different'],fmt(z['max'],7),z['large'],z['changed']['p05'],z['changed']['p01'])
    p('', '同样文字只计算一次。批量计时不含下载、准备或首次加载。')
    head('方法','输入','截断','总秒','平均毫秒','批次上限')
    for m,z in clock['readings'].items():
        row(name(m),z['n'],z['clipped'],fmt(z['seconds'],2),fmt(z['perInputMs']),z['batch'])
    p('', '来源分数无法判定图像内容是否支持一句话。用图段定位和证据视图另行核对实验条件、单位与推论范围。')
    return '\n'.join(lines).rstrip()+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    text=render()
    if a.check:assert OUTPUT.read_text('utf8')==text
    else:OUTPUT.write_text(text,encoding='utf8',newline='\n')
    print(OUTPUT.name,len(text),'characters')
