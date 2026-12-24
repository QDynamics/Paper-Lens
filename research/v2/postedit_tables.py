"""Generate the participant revision tables from nontext, nonidentifying summary data."""
from pathlib import Path
import argparse
from postedit_eval import ANALYSIS,LEDGER,ARMS,PANEL
from edit_tables import fmt,percent,rate,bounds,read,change
from measure import HERE

DOC=HERE/'PARTICIPANTS.md'

def render():
    spec=read(PANEL)
    x=read(LEDGER)
    a=read(ANALYSIS)['methods']
    c=x['counts']
    lines=[]
    def p(*s):lines.extend([*s,''])
    def row(*args):lines.append('| '+' | '.join(map(str,args))+' |')
    def title(*s):row(*s);row(*['---']*len(s))
    p('# 参与者审改后，能否辨认摘要初稿来自哪一组',
      '', '[实测报告](REPORT.md) · [实验协议](PROTOCOL.md) · [样本统计](participant/cohort.json) · [匿名配对和汇总](participant/selected.json) · [逐项计算](participant/results.json)')
    p('在 [Hazra 等的研究](https://arxiv.org/abs/2511.12529) 中，参与者获得同一篇论文的出版摘要或已有 AI 版本，并修改摘要。部分人被告知来源。这里使用 [Process-Oriented Evaluation](https://arxiv.org/abs/2606.15583) 发布的 [sessions 表](https://huggingface.co/datasets/patrickqdasilva/process-revision-sci-write/tree/653af114a8103cd068f2d95052007fc3d8e99d2e/data)。只读取起稿、提交稿、实验分组、排除标记和用于分组去重的键。没有使用个人问卷、按键过程、上游模型评分或自动取代缺交。公开标签描述的是起稿条件。研究不能排除出版摘要本身已有自动工具参与。')
    p(f"{spec['papers']} 篇计算机科学会议论文，{spec['participants']} 位参与者，{spec['total']} 次任务。按研究方标记排除额外粘贴的 22 次，再排除 2 次未提交。{spec['submitted']} 次提交中，合并空白后与初稿相同的有 153 次，词序相同但字面有差别的有 22 次。去重后为 {spec['unique']} 份可评分文本。与跨组及历史文本进行连续 18 词核查，发现 {spec['overlap']} 篇重合。")
    p(f"按论文整体移除重合与不适合比较的稿件后，{c['complete']} 次提交可评价，其中 {c['changed']} 次有字词变化。主分析每篇每组各取一次实际改词的提交。按预定哈希和增广路径匹配，选择 {c['selected']}/{c['offered']} 篇、{2*c['selected']} 位互不重复的参与者，所有分数使用既有标尺。每篇含两个起稿和各自终稿。起草相似性只看四份都支持该设置的 120–260 词子组。")
    title('排除原因或原因组合','会话数')
    for label,n in c['rejected'].items():row(label,n)
    p('', '## 起稿来源的区分',
       '', '按论文配对抽样 10,000 次计算 AUC 与变化区间，同一篇的两组和两版始终一起抽取。以下是研究用迁移比较。分母很小，未校正各方法之间的多次比较。')
    title('方法','论文','初稿 AUC','提交稿 AUC','差值与 95% 区间，百分点')
    for k,m in a.items():row(k,m['n'],bounds(m['initial']),bounds(m['submitted']),change(m['delta'][0],m['delta'][1:]))
    for scheme in ('physics','common'):
        p('', '## '+('原有 Physics 标尺' if scheme=='physics' else '同一早期原稿校准标尺'))
        p('列中“论文”表示参与者从出版摘要开始修改，“AI”表示从已有 AI 草稿开始修改。每个分组内，报警数均以起稿来源计，附 95% Wilson 区间。新增与消失的顺序均从初稿到提交稿。报警覆盖是该组被提示的整篇摘要词数除以本组总词数。无法根据草稿来源推断某一个词应归给谁。')
        title('方法','组别','目标','初稿','提交稿','新增 / 消失','变化与 95% 区间，百分点','每千词 前 → 后','覆盖 前 → 后')
        for k,m in a.items():
            for name,test in m['tests'].items():
                s,b=name.split('-')
                if s!=scheme:continue
                for arm in ARMS:
                    y=test[arm];d=y['difference']
                    row(k,'论文' if arm=='Human' else arm,'5%' if b=='p05' else '1%',rate(y['start']),rate(y['end']),
                       str(d['gained'])+' / '+str(d['lost']),change(d['value'],d['ci95']),
                       ' → '.join(fmt(i) for i in y['perK']),' → '.join(percent(i) for i in y['coverage']))
    p('', '## 敏感性检查',
      '', '所有合格会话，分组重叠，同稿和编辑重复出现。以下为描述性计数，没有将会话当作独立抽样。已告知和未告知两组包括留稿未改者。改幅按词序最长公共子序列度量，忽略大小写。下表为 Physics 5% 报警数，起草相似性另用共同早期 5% 标尺。每格依次为初稿、终稿和分母。')
    title('分组','来源','人数','篇数',*a.keys())
    for label,table in x['descriptive'].items():
        for arm,group in table.items():
            def values(engine):
                z=group['data'][engine]
                first,last=z['common-p05' if engine=='note' else 'physics-p05']
                return f"{first} → {last} / {z['n']}"
            row(label,'论文' if arm=='Human' else arm,group['editors'],group['papers'],*[values(k) for k in a])
    p('','样本来自其他研究，任务要求、论文风格、审改用时及可能参与的生成工具都可能改变结果。这项外部资料复核不包含对 Paper Lens 的用户试验。复现和可获取材料见[说明](REPRODUCE.md)。')
    return '\n'.join(lines).rstrip()+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    out=render()
    if args.check:assert DOC.read_text('utf8')==out
    else:DOC.write_text(out,encoding='utf8',newline='\n')
    print(DOC.name,len(out),'characters')
