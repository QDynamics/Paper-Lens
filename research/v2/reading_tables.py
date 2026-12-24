"""Display the figure-reading study without republishing source paragraphs."""
from reading_eval import TABLE,OUT,ARMS,SAMPLES,NAMES,read,gate
from edit_tables import percent,fmt
import argparse
def score(x):
    return fmt(x['value'])+(' ['+', '.join(fmt(i) for i in x['ci'])+']' if x['ci'] else '')
def render():
    info=read(TABLE)
    z=info['test']['primary']
    decision=gate(z)
    assert decision==info['decision']
    lines=[]
    def p(*args):lines.extend([*args,''])
    def row(*args):lines.append('| '+' | '.join(map(str,args))+' |')
    def title(*args):row(*args);row(*['---']*len(args))
    p('# 从图号定位到解释图的句子','',
      '[预先登记](PROTOCOL.md) · [开发标注](paragraphs/reading-dev.json) · [主测标注](paragraphs/reading-test.json) · [逐段结果](paragraphs/reading-analysis.json) · [复现](REPRODUCE.md)')
    p('一个段落引用了图，可能只是在交代实验装置。另一种常见写法是先列出绘制了哪些量，再在下文比较不同条件的读数。这个试验只检查能否定位到解读语句。原图、数据、论证的正确性和写作者来源都要另行核实。')
    p('从 [SciDet-Bench](https://github.com/SpeedAI-Lab/SciDet-Bench) 的[整段研究](PARAGRAPHS.md)取 129 个含数字图号的原段，条件在分类器截断检查之前确定。74 篇论文按预定哈希分成两组。单个开发主会话先阅读并标注 37 篇 66 段，开发后封存程序，再阅读余下 37 篇 63 段。判读时隐藏程序结果，只看原段。最后以原文摘要、唯一短片段摘要和 UTF-16 源位置复核全部 129 个标记。主测中 1 篇的唯一段落关系待定，因此主要分析涉及 36 篇。')
    p('R 表示给出了观察、比较、具体特征、解释或推断。M 表示设定、图例、示意、索引或单纯提及。U 表示难辨。这是一名开发者的判读，无独立读者和多标注者一致性数据。许可允许的原始材料可按复现步骤自行定位，包内只存摘要、位置与简短释义。')
    p('首结论指最多两条线索中有一句完整包含人工标定的首个具体判断片段。提及和同句词表按出现顺序。跨句程序只在同段中寻找，允许向前一句、向后四句，遇另一个图号或明确的表格引用时停止向后找。比较时使用当前解析器。没有数字图号的段落未计入。')
    title('分组','处理','方式','命中','误报','漏报','正确略过','精确率','召回率','F1','首结论','首结论率')
    for part in SAMPLES:
        for group in (['primary'] if part=='dev' else ['primary','positive','negative']):
            x=info[part][group]
            for m in ARMS:
                v=x['methods'][m]
                row(NAMES[part],NAMES[group],NAMES[m],v['tp'],v['fp'],v['fn'],v['tn'],score(v['precision']),score(v['recall']),
                    score(v['f1']),str(v['anchored'])+'/'+str(v['known']),score(v['anchor']))
    p('','区间按论文整组配对重采样 10,000 次。将待定归为一类只影响段落指标，定位分母只含已经标明结论的 R。每条提示只负责找原句，不能由此证明对应图内存在该特征。')
    title('主测差值','精确率','召回率','F1','首结论率')
    for k in ARMS[:2]:
        cell=z['diff'][k]
        row('跨句减'+NAMES[k],*[score(cell[t]) for t in ('precision','recall','f1','anchor')])
    p('','**'+('符合阅读导航条件。' if decision['enabled'] else '未达到默认显示条件。')+'** '
      '初版在开发数据上 TP 44、FP 2。开发后在同一批数据上 TP 46、FP 0。主测表现更低。跨句方法通过了精确率、F1 增益、例数和锚点召回要求。锚点召回的区间仍覆盖较低水平。不能将开发集表现代替主测，也没有用这批主测段落再改提示。')
    p('## 主测中所有需复核的段落','',
      '段号与主测标注清单相同。漏报常涉及几何、分区、顺序和较远的上下文。误报包括推导、流程及分类图例。首句漏定位也可能是程序选中了后文另一处正确解读。表中“定位偏离”只表示没有覆盖指定锚点。')
    title('段号','标注','结果','原因释义')
    for q in info['test']['rows']:
        a=q['scores']['suggested']
        result='难判' if q['role']=='U' else ('漏报' if not a['hit'] else '定位偏离' if not a['located'] else None) if q['role']=='R' else ('误报' if a['hit'] else None)
        if result:row(q['order'],q['role'],result,q['why'])
    return '\n'.join(lines).rstrip()+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    v=p.parse_args()
    s=render()
    if v.check:assert OUT.read_text('utf8')==s
    else:OUT.write_text(s,encoding='utf8',newline='\n')
    print(OUT.name,len(s),'characters')
