"""Tables of original settings, resampling uncertainty and diagnostic ROC results."""
import argparse
from cutoff_inputs import BUDGETS, HERE,read
from cutoff_audit import DEST

FILE=HERE/'CALIBRATION.md'
NAMES=dict(rank='档案排名',combined='排名加措辞',shift='措辞',contrast='正文对照',edits='正文加措辞',
           desklib='Desklib',luca='Lukkinen')
LABELS={'introduction/unseen':'引言开头 · 既定筛选组','introduction/quant-ph':'引言开头 · 其中 quant-ph',
        'figure/all':'正文带图号 · 同稿两处','figure/cue':'其中带解读线索 · 同稿两处'}
def title(name):
    if name in LABELS:return LABELS[name]
    _,subject,part,task=name.split('/')
    return ' · '.join([{'quantum':'量子摘要','physics':'其他物理摘要'}[subject],
        {'test':'主测','later':'较晚组'}[part],{'write':'生成','complete':'接写','polish':'润色'}[task]])
def interval(v,delta=False):
    digit=lambda x:format(x*100,'+.2f' if delta else '.2f').replace('-','−')
    return f'{digit(v[0])} [{digit(v[1])}, {digit(v[2])}]'
def number(v):
    return str(v[0])+' / '+str(v[1])
def render():
    record=read(DEST)
    assert record['replicates']==2000
    rows=record['panels']
    ordered=['abstract/quantum/test/polish','introduction/unseen','figure/all','figure/cue']
    data=['# 校准线改变时，哪些结论还能保留','',
        '[主报告](REPORT.md) · [分析预案](PROTOCOL.md) · [全部统计量](cutoff-audit.json) · [源数据重建](REPRODUCE.md)','',
        '比较历史标签下的检出率，先看同一原稿误报率处的排序，再看实际使用的参考线。原来的定线方法、测试分组和分析资格全部保留。审核者看过旧结果，所以这是敏感性分析。','',
        '## 同一误报水平下的比较','',
        '下表只取 5% 档。差值均为百分点，正数表示候选在这组数据中检出较多。方括号是按论文重采样的 95% 分位区间。图段取数字图号，并非只含解释性陈述。最后一行是其中带解读线索的补充分析。','',
        '| 对照任务 | 方法 | 按旧校准线的检出差 | 误报同为 5% 时的检出差 | 误报 0 至 5% 范围内平均检出差 |',
        '| --- | --- | ---: | ---: | ---: |']
    for name in ordered:
        r=rows[name]
        method='combined' if name.startswith('abstract') else 'edits' if name.startswith('introduction') else 'desklib'
        z=r['budgets']['p05'][method]['delta']
        vs=NAMES[r['first']]+' → '+NAMES[method]
        data.append('| '+' | '.join([title(name),vs,*[interval(z[k],True) for k in ('tpr','rocAt','meanLowRoc')]])+' |')
    data.extend(['',
        '排名加措辞在存档量子润色样本上的提升，不能直接外推到按今天的写作习惯轻改的稿件。正文措辞在全体引言开头有改善，缩小到量子子组后，低误报区平均差的区间包含零。图段里只保留带解读线索的一组后，Desklib 在 5% 点的差值区间也包含零。细分时不要用总体数替代。','',
        '## 如何读分组表','',
        '- **原稿报警与变体检出**沿用原实验的参考线。计数列依次为原稿报警篇数、变体检出篇数。率以百分比表示，区间同时重采样校准论文与测试论文。论文分组、配对和方法间对应保留。分母见各表上方。',
        '- **定线敏感**给出只更换校准集时，分数处于阈值分布第 2.5 与 97.5 百分位之间的原稿数和变体数，低端开区间，高端闭区间。它衡量有多少判断在这两个端点不同。它不能解释为误报数或单个作者的概率。',
        '- **同误报检出**使用已有测试分数的经验 ROC 曲线。按横轴原稿误报率取 5% 或 1% 的纵坐标，并把从零至该点的面积除以横轴宽度，得到**低误报平均**。同分块作线性插值，竖直段取上端。仅用于诊断排序，没有导出可部署的新阈值。区间只重采样测试论文。',
        '- 16 个面板中每个面板的校准集和测试集均检查论文标识和评分输入散列。每路每档均重新核对旧的原稿和变体计数。各面板可复用同一论文，不可相加。每个面板进行 2,000 次重采样。区间不含特征重新拟合、训练语料重用、标签错误或跨领域变化，未校正多重比较。只有少数独立的上尾例子时需特别谨慎。','',
        '### 各组的取样方式','',
        '- [摘要](FIELDS.md)使用 GPABench2 的学科内校准和此前指定的提示条件。原稿和变体按论文配对，两臂均需通过长度、解析和截断检查。两类物理论文及两个时期分列。',
        '- [引言](REPORT.md)使用 IDMGSP 的 120 词开头。原稿与独立生成来自不同论文，分层重采样。归一化参数冻结，一般与角色参考线分别计算，取较大者。',
        '- [图段](REPORT.md)使用 DAGPap24 的 120 词原格式。筛选后需要同篇论文内有一处原稿和一处改写。两个位置不同，不能视为同一句的修改前后。以匹配的图段校准。图注、独立图像解读和单句证据核对需要分别评测。',''])
    assert all(p['calibrationHashesSharedWithTest']==0 for p in rows.values())
    for name,p in rows.items():
        base='校准原稿 '+' 与 '.join(map(str,p['calibration']))+' 篇。'
        n,m=p['originals'],p['variants']
        src=p['source']
        if 'pairs' in src:base+=f"候选 {src['pairs']} 对，共同比较 {n} 对。"
        elif 'variants' in src:base+=f"原稿 {n}/{src['originals']}，独立生成 {m}/{src['variants']}。"
        else:base+=f"筛选后 {src['beforePairing']} 篇，其中 {n} 篇有两臂。"
        data.extend(['## '+title(name),'',base,'',
             '| 方法与档位 | 原稿报警 / 变体检出 | 原稿报警率 | 变体检出率 | 定线敏感 | 同误报检出 | 低误报平均 |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: |'])
        for b in BUDGETS:
            for m,r in p['budgets'][b].items():
                x=r['joint']
                body=[NAMES[m]+(' 5%' if b=='p05' else ' 1%'),number(r['historicalCounts']),
                    interval(x['fpr']),interval(x['tpr']),number(r['thresholdSensitive']),
                    interval(x['rocAt']),interval(x['meanLowRoc'])]
                data.append('| '+' | '.join(body)+' |')
        data.append('')
    data.append('算法见[分组与参考线](cutoff_inputs.py)、[区间与排序](cutoff_audit.py)、[独立积分核对](cutoff_math.py)。完整数据也保留校准集单独波动的区间、原阈值、不同方法的配对差和随机数种子。')
    return '\n'.join(data)+'\n'
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    out=render()
    if parser.parse_args().record:
        with FILE.open('x',encoding='utf8',newline='\n') as file:file.write(out)
    else:assert out==FILE.read_text(encoding='utf8')
    print('Calibration tables verified')
