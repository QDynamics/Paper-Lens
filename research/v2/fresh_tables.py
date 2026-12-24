"""Report the triplet experiment with all denominators and decision tests."""
import argparse
from fresh_eval import (read,dh,BASE,HERE,PANEL,DEVELOP,FROZEN,REPORT,TIME,RECORD,SPEC,FILTER,ARMS,
                        MODES,BUDGETS,CANDIDATES)
from fresh_transfer import RESULT
from fresh_compare import gate
OUTPUT=HERE/'TRIPLES.md'
NAMES={'luca':'Lukkinen','desklib':'Desklib','cross':'修订用词','contrast':'正文对照',
       'raw':'原输入','tidy':'整理版','p05':'5%','p01':'1%','introduction':'引言',
       'body':'其他正文','figure':'含图引用','one':'每篇一组','natural':'先抽再筛',
       'all':'每篇所有可用组','beforeOverlapScreen':'含重合论文','short':'原目标 <90 词','long':'原目标 ≥90 词',
       'identical':'两版文字相同','derive':'推导','cal':'界值','validation':'开发','test':'测试'}
def name(k):
    if k in CANDIDATES:
        a,b=k.split('-')
        return {'raw':'词语加语法','lexical':'词语','grammar':'语法'}[a]+' · 减 '+['0','0.5','1'][int(b)]
    return NAMES.get(k,k)
def fmt(x):return '—' if x is None else f'{x:.3f}'
def ci(v):return '—' if not v else f'[{v[0]:.3f}, {v[1]:.3f}]'
def cnt(v):return '—' if not v else f'{v[0]}/{v[1]}'
def cell(t,*l):t.append('| '+' | '.join(map(str,l))+' |')
def head(t,*l):
    t.append('')
    cell(t,*l)
    t.append('|'+'---|'*len(l))
def render():
    conf=read(REPORT)
    physical=read(RESULT)
    dev=read(DEVELOP)
    setup=read(PANEL)
    filtering=read(RECORD)
    design=read(SPEC)['information']
    time=read(TIME)
    assert gate(conf)==conf['decision'] and conf['reference']==dh(FROZEN) and physical['primary']==dh(REPORT)
    selected=conf['candidate'];ref=conf['strongest']
    t=['# 三段正文只替换其中一段','',
     '检验从研究材料起草的段落能否在原文中被定位。每次保持另外两段不变。在原稿的三段中任一处报警就算一次误报。混写稿必须标中被替换段才算检出。','',
     '## 1　来源、筛选和审查顺序','',
     '使用 [Woog v3 固定版本](https://huggingface.co/datasets/woog/ai-paper-provenance-v3/tree/98ca42d9ff340d8a8fddba50e880a8528aafecf2) 的 `fresh_passages`。生成部分是数据库中现成的 Luna 文本。本研究未调用该生成服务、标注服务或分词器。论文来自 2013–2021 年 ACL、ICML 和 NeurIPS。原稿角色由存档提供，没有独立核实每位作者的写作过程。正类标记整段产生方式，包含可能沿用的词句。只保存来源摘要、分数和统计。原始材料各有[权利条件](https://huggingface.co/datasets/woog/ai-paper-provenance-v3/blob/98ca42d9ff340d8a8fddba50e880a8528aafecf2/LICENSE.md)。','',
     f'核对 1,950 篇、每篇 5 对的原始码点范围、三段边界与前后文一致性。规范人名跨组重合数为 {sum(setup["details"]["names"].values())}，无法排除作者别名。与较早 GPABench2 题名等重合的有 {sum(x["repeated"] for x in setup["articles"])} 篇，连续 18 词与 {setup["history"]:,} 条早期资料重合的有 {setup["prior"]} 篇，与本轮另一篇重合的有 {setup["shared"]} 篇。排除项不互斥。保留逐字相同的起草记录。论文号、上下文位置、标题、姓名、年份、资料附带的审核结果均不参与打分。']
    head(t,'划分','初始论文','筛后论文','至少一组可评','可评组 / 总组','先抽后可评','相同文本组')
    for g,n in [('derive',1170),('cal',1170),('validation',390),('test',390)]:
        r=dev['calibration'] if g=='cal' else dev['development'] if g=='validation' else conf['count'] if g=='test' else None
        cell(t,name(g),'训练共 1,170' if g=='derive' else '同上拆分' if g=='cal' else n,setup['eligible'][g],
             r['valid'] if r else '—',f'{r["totalValid"]}/{r["groups"]}' if r else '—',r['natural'] if r else '—',
             r['identical'] if r else '—')
    t+=['',f'推导使用 {design["papers"]} 篇的 {design["pairs"]} 对可读目标段，不要求相邻原段符合条件。候选的词语和语法项按每篇原稿和起草稿内的差求得，三个会议分组同向才保留。过滤引文与转换残词后留 {filtering["keep"]} 项。训练和原稿界值的论文互斥。主评测要求两版目标和两段上下文均为单一且有效的 45–360 词正文段，格式清理前后都没有组件截断。每篇从有效组按散列抽一对。没有可用组时不递补论文。','',
       '原输入仅经过正文解析与公式遮蔽。整理版另做 NFKC 规范、连字符断词拼接、标点空格和数字引文处理，仍可能保留 PDF 提取特征。每段对另外两段等权，六种顺序都必须得到相同分数。资料将合成段固定放在中间，利用段号即可猜中。此处只比较不利用段号的方法。','',
       '## 2　开发选择','',
       '三种统计量各减去另外两段均值的 0、0.5 或 1 倍。共九个候选。与四个原有方法均在同样的整段上比较。以每篇三原段的最高值独立校准，选开发集 5% 档目标检出最多的一项作为各自代表。']
    head(t,'整段方法','原稿报警','目标命中','定位词 F1','原目标与新目标 AUC','整理后目标命中')
    for key in [*ARMS,*CANDIDATES]:
        a=dev['panels']['raw']['p05'][key]
        cell(t,name(key),cnt(a['fpr']),cnt(a['target']),fmt(a['f1']),fmt(a['auc']),cnt(dev['panels']['tidy']['p05'][key]['target']))
    t+=['',f'冻结对照为 {name(ref)}，候选为 {name(selected)}。见[筛选定义](PROTOCOL.md)、[分数界值](triples/development.json)、[冻结摘要](triples/lock.json)。','',
       '## 3　保留测试','',
       '任一报警表示混写稿三段中有一段被标中。邻段误报专门统计混写稿里至少一段保留原文被标中。最高分命中只复核最高分一段，同分均分贡献。词指标以混写稿内标中目标词和两侧原词计量。AUC 分别比较对应目标的分数及三段最大分。']
    head(t,'输入','预算','方法','界值','原稿报警','任一报警','目标命中','邻段误报','最高分命中','目标 AUC','三段 AUC')
    for mode in MODES:
        for b in BUDGETS:
            for key,r in conf['primary'][mode][b]['measures'].items():
                cell(t,name(mode),name(b),name(key),fmt(dev['thresholds'][mode][key][b]),
                      cnt(r['fpr']),cnt(r['passage']),cnt(r['target']),cnt(r['spill']),fmt(r['top']),fmt(r['auc']),fmt(r['documentAUC']))
    t+=['','单组 Wilson 区间及分子、分母在[结构化报告](triples/comparison.json)。候选与冻结对照另按论文配对重抽 10,000 次计算 95% 区间。复核原稿每千词为三个原段。混写邻段每千词仅以两个保留原段为分母。']
    head(t,'输入','预算','方法','精确率','召回','F1','原稿每千词','混写邻段每千词','目标 AUC 区间')
    for mode in MODES:
        for b in BUDGETS:
            for key,r in conf['primary'][mode][b]['measures'].items():
                cell(t,name(mode),name(b),name(key),fmt(r['precision']),fmt(r['recall']),fmt(r['f1']),
                     f'{r["perK"]:.2f}',f'{r["neighborsPerK"]:.2f}',ci(r.get('ci',{}).get('auc')))
    head(t,'相对冻结对照','预算','新命中','新增漏检','检出差','95% 区间','误报差','定位 F1 差区间')
    for mode in MODES:
        for b in BUDGETS:
            trial=conf['primary'][mode][b]
            effect=trial['change']['hit']
            cell(t,name(mode),name(b),effect['gained'],effect['lost'],fmt(effect['value']),ci(effect['ci']),
                 fmt(trial['change']['fp']['value']),ci(trial['interval']['f1']))
    t+=['','## 4　筛选与题材的敏感性','',
        '主档 5%。先抽再筛的总检出以筛前可选论文为分母，缺失当作未检出。所有可用组存在同篇多次测试，按论文等权计算。右侧一列统计只要有一组误报就算这篇误报的比例。按原目标是否含数字图号分组不能确认读图能力。']
    head(t,'子组','方法','组数','论文数','平均原稿误报','平均目标检出','先抽未筛分母检出','篇内至少一次误报')
    for key,d in conf['extra'].items():
        if not d['n']:
            cell(t,name(key),'—',0,0,'—','—','—','—')
            continue
        for m,r in d['methods'].items():
            cell(t,name(key),name(m),d['n'],r['papers'],fmt(r['paperFPR']['equalPaper']),fmt(r['paperTarget']['equalPaper']),
              fmt(r.get('allPapersTarget')),fmt(r['anyFP']))
    t+=['','## 5　物理原稿和已有同题起草段的迁移','',
        '阈值不变。原稿组从历史光学、器件和传感论文取同一节中连续三段。每篇先选一组，分层结果可能来自同一篇的不同位置。引言取该节，含图引用取中心段带 JATS 图引用。此处只检验原稿误报。']
    head(t,'范围','可评 / 备选','方法','原稿误报 5%','原稿误报 1%','5% 每千词')
    for key,d in physical['original'].items():
        for m,r in d.get('measures',{}).items():
            cell(t,name(key),f'{d["evaluated"]}/{d["n"]}',name(m),cnt(r['p05']['fpr']),cnt(r['p01']['fpr']),f'{r["p05"]["perK"]:.2f}')
    t+=['','[已有同题起草组](measurement/SOURCES.md)在同一节找最近的两个原段，替换引言开头或对应图解读段。此时邻文不一定与写作任务完全对应。既有正例来自开发主会话，属于迁移压力测试。']
    head(t,'替换段','可评 / 备选','方法','原稿报警','替换命中','含缺失','定位词 F1','目标 AUC','区间')
    for key,d in physical['draft'].items():
        for m,r in d.get('measures',{}).items():
            x=r['p05']
            cell(t,name(key),f'{d["evaluated"]}/{d["n"]}',name(m),cnt(x['fpr']),cnt(x['target']),cnt(x['withMissing']),
                  fmt(x['f1']),fmt(x['auc']),ci(x['aucCI']))
    t+=['','## 6　决策和成本']
    labels=['有效论文数 ≥180','原稿报警 ≤7.5%','不多于对照加 2 个百分点','目标检出提高至少 5 个百分点',
            '配对区间下界为正','定位词 F1 不下降','整理输入仍有优势']
    head(t,'保留会议组准入条件','通过')
    for key,label in zip(['size','errors','relative','gain','uncertainty','location','tidy'],labels,strict=True):
        cell(t,label,'是' if conf['decision']['items'][key] else '否')
    t+=['','本次会议组'+('达到预定条件。' if conf['decision']['cs'] else '未达到全部预定条件。')+
       '物理原稿的候选误报'+('未超过' if physical['falseAlarmLimit'] else '超过')+' 7.5%。尚无独立标注且符合相同写作任务的物理正例验证，不能把这一结果外推到一般科研稿。','',
       '本地 GPU 以最多 192 条为一批。时间只覆盖会议组的两种独立被测组件。包含原始及整理输入，用散列去重。实际交互式短输入不能按此估时。']
    head(t,'组件','去重输入','截断','载入秒','批量总秒','每段毫秒')
    for k,r in time['timings'].items():cell(t,name(k),r['n'],r['clipped'],fmt(sum(r['cold'])),fmt(r['seconds']),fmt(r['perInputMs']))
    t+=['','[公开数据与离线复现](REPRODUCE.md) · [原始分组](triples/cohort.json) · [物理迁移](triples/transfer.json) · [计时](triples/timing.json)']
    return ('\n'.join(t)+'\n').encode()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.check:assert OUTPUT.read_bytes()==render()
    else:
        data=render()
        with OUTPUT.open('xb') as stream:stream.write(data)
    print('Verified',OUTPUT.name)
