"""§55. Human-readable tables from the numerical checks, including null comparisons."""
import argparse
import csv
import io
import math
from pathlib import Path

from edge_metrics import HERE, OUT, GRID, BUDGETS, METHODS, load, sha
from edge_position_tables import PATH, SHEET

ARTICLE=HERE/'SELECTIONS.md'
RATES=HERE/'edge-changes.csv'
GRID_PATH=HERE/'edge-grid.csv'
LABELS={'introduction':'引言','quant-introduction':'其中 quant-ph 引言','all':'图段','cue':'含解读线索的图段',
        'abstract':'摘要','quant-abstract':'其中 quant-ph 摘要'}
METHOD={'quick':'快速','desklib':'Desklib','luca':'Lukkinen'}
LAYOUT={80:'78、79 词无摘要参照，80、81 词有',90:'88、89 词借 60 词参照，90、91 词借 120 词参照',
        150:'148 和 149 各一窗，150 拆为 75 + 75，151 拆为 76 + 75',
        180:'178 拆为 89 + 89，179 为 90 + 89，180 为 120 + 60，181 为 120 + 61'}

def check(data,bridge):
    assert data['schema']=='paper-lens-edge-stability/1'
    for k,digest in data['receipts'].items():assert sha((HERE/k).read_bytes())==digest
    for k,digest in bridge['files'].items():assert sha((HERE/k).read_bytes())==digest
    assert sha(SHEET.read_bytes())==bridge['csv']
    assert list(data['panels'])==list(LABELS)
    counts=data['inputs']
    assert counts['selections']==75272 and counts['windows']==104360
    assert 4*bridge['quick']['attempts']==3*counts['selections']
    assert bridge['reports']['attempts']==7200
    for r in data['runtime'].values():
        assert r['scoreSeconds']>0 and math.isfinite(r['scoreSeconds'])
        assert r['info']['device']=='cuda' and r['info']['precision']=='fp16'
    for g,sub in data['panels'].items():
        for k,d in sub.items():
            assert d['ledger']['yes']==d['n'] and sum(d['ledger'].values())==d['initial']
            for p in BUDGETS:
                for m in METHODS:
                    for r in d['results'][p][m]:
                        n=d['n']
                        assert n>0
                        if k=='90':
                            assert sum(r['grid'].values())==sum(r['reasons'].values())==n
                            assert sum(t for bits,t in r['grid'].items() if bits[0]!=bits[-1])==r['steps'][1]['change'][0]
                        for j,v in enumerate(r['steps']):
                            if k=='80' and j<2:
                                assert v is None and r['alerts'][j] is None
                                continue
                            assert v['change'][0]==v['appear']+v['vanish']
                            assert r['alerts'][j]+v['appear']-v['vanish']==r['alerts'][j+1]
                            assert v['same']==n*(int(k)-2+j)
                            assert v['touched'][0]*int(v['start'])>=v['add']+v['remove']>=v['touched'][0]
                            if k=='90':assert v['touched'][0]==v['change'][0]

def cells(d,keys):return [d[k] if d else None for k in keys]

def lines(data):
    rates=io.StringIO(newline='')
    grids=io.StringIO(newline='')
    r=csv.writer(rates,lineterminator='\n')
    s=csv.writer(grids,lineterminator='\n')
    common=['section','center','budget','engine','arm','initial','n']
    r.writerow(common+['words_before','words_after','old_alerts','new_alerts','appear','vanish',
        'changed','pairs','fraction','wilson025','wilson975',
        'same_words','entered','left','both_alerted_but_moved',
        'some_moved','documents','touched_fraction','touched025','touched975',
        'center_minus_flanks','paired025','paired975'])
    s.writerow(common+list(GRID)+['pattern_'+format(i,'04b') for i in range(16)])
    for g,sub in data['panels'].items():
        for k,d in sub.items():
            for p in BUDGETS:
                for m in METHODS:
                    for arm,z in enumerate(d['results'][p][m]):
                        name='original' if arm==0 else 'paraphrase' if g in ('all','cue') else 'reworded'
                        part=[g,k,p,m,name,d['initial'],d['n']]
                        for j,v in enumerate(z['steps']):
                            before=int(k)-2+j
                            count=v['change'] if v else [None]*5
                            moved=v['touched'] if v else [None]*5
                            delta=z['delta'] if v and j==1 else [None]*3
                            r.writerow(part+[before,before+1,*z['alerts'][j:j+2]]+
                                cells(v,['appear','vanish'])+count+cells(v,['same','add','remove','bothAlertedButRelocated'])+moved+delta)
                        if k=='90':
                            s.writerow(part+cells(z['reasons'],GRID)+cells(z['grid'],[format(i,'04b') for i in range(16)]))
    assert rates.getvalue().count('\n')==361 and grids.getvalue().count('\n')==49
    return rates.getvalue(),grids.getvalue()

def pct(v):return f'{100*v:.1f}%'
def conf(a):return f'{pct(a[2])} [{100*a[3]:.1f}, {100*a[4]:.1f}]'
def delta(t):return f'{100*t[0]:+.1f} [{100*t[1]:+.1f}, {100*t[2]:+.1f}]'
def ratio(k,n):return pct(k/n) if n else '—'

def tables(data,bridge):
    raw=data['panels']
    out=[]
    add=out.append
    def section(g,k):return raw[g][str(k)]
    def view(g,k,m,i,p='p05'):return section(g,k)['results'][p][m][i]
    def pair(z,key):return ' / '.join(str(r[key]) for r in z)
    add('# 选区多一个词时，哪些提示跟着变了')
    add('')
    add('[先定的规则](edge-plan.md) · [三个相邻步骤及区间](edge-changes.csv) · [89 与 90 词的交叉试算](edge-grid.csv) · [完整计数](edge-results.json) · [两稿对照说明](../../docs/DRAFTS.md) · [复算](REPRODUCE.md)')
    add('')
    add('在有标题的引言中，优先核对同一小节、同一版次和同一套设置。选区变长可能换比较规则，也可能把原来的一窗拆成两窗。提示的单位是整窗。没有证据把提示变化归到新加的那个词。')
    add('')
    d=section('introduction',150)
    v=view('introduction',150,'desklib',1)
    u=v['steps'][1]
    add(f"例如，{d['n']:,} 份改写引言从 149 词延长到 150 词，Desklib 标出至少一窗的稿件数从 {v['alerts'][1]:,} 变为 {v['alerts'][2]:,}。新增 {u['appear']:,} 份，消失 {u['vanish']:,} 份。另有 {u['bothAlertedButRelocated']:,} 份前后都提示，但原来 149 个词中的部分高亮已改变。只看净变化会漏掉这些位置。")
    add('')
    add('## 选区和样本')
    add('')
    add('用公开 IDMGSP 中的原稿和 CC 改写，及标为原文或改述的两组图段。沿用既有重复与交叉排除。图段各取 120 词原始窗口的开头，第二组规定原窗口有同句解读线索。截短后线索可能不再出现。两组共用 '+str(data['commonFigurePapers'])+' 篇论文。quant-ph 是相应组内的子集。不同长度、文章和组别不能相加当作独立论文数。')
    add('')
    add('| 部位 | 长度 | 起始对数 | 两端与所有方法均可用 | 未计入 |')
    add('| --- | --- | ---: | ---: | ---: |')
    for g,group in raw.items():
        for key,panel in group.items():
            k=int(key)
            add(f"| {LABELS[g]} | {k-2}–{k+1} | {panel['initial']:,} | {panel['n']:,} | {panel['initial']-panel['n']:,} |")
    add('')
    add('先按完整段落识别正文词，按原位置截取前缀，每个长度重新通过实际编辑器的解析。四个长度、原稿和变体共用同一组论文。任何一侧过短、排重、原先的词位或段落类别改变、输入不支持或组件截断都使整对退出该长度组。两端的原因保存在每组 ledger。摘要的前两个长度只核对没有可用参考的状态。')
    add('')
    for k in (90,150,180,80):add('- '+LAYOUT[k]+'。')
    add('')
    add('## 还有提示的稿子，可能已经换了高亮')
    add('')
    add('物理 5% 档，观察至少一窗超过参考线。每行给出中心一步，箭头两侧分别是提示篇数。变动率按出现或消失的篇数除以可比较篇数，括号内是 Wilson 95% 区间。最后两列包括前后都提示、位置发生变化的情形。旧词是前后共有的正文位置，不包括新增的末词。')
    add('')
    add('| 引言 | 选区 | 检查 | 提示数 | 新增 / 消失 | 变动率 | 旧词有变化的稿数 | 改变高亮的旧词占比 |')
    add('| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |')
    for k in (90,150,180):
        for arm,title in enumerate(['原稿','改写']):
            for m in METHODS:
                z=view('introduction',k,m,arm)
                a=z['steps'][1]
                add(f"| {title} | {k-1}→{k} | {METHOD[m]} | {z['alerts'][1]:,} → {z['alerts'][2]:,} | {a['appear']} / {a['vanish']} | {conf(a['change'])} | {a['touched'][0]:,} | {ratio(a['add']+a['remove'],a['same'])} |")
    add('')
    add('## 与相邻两次增词比较')
    add('')
    add('每行的三个数字依次是前一步、中心一步、后一步发生提示翻转的稿件比例。末列为中心一步减另两步平均的百分点差，按论文成组重抽 5,000 次。相邻步骤也会改变文字、分词和计算批次，178→179 本身会让第一窗从 89 到 90。这里量化稳定性，没有把差异分解成唯一原因。')
    add('')
    add('| 材料 | 中心一步 | 检查 | 原稿的三步 | 原稿的差 [95% 区间] | 变体的三步 | 变体的差 [95% 区间] |')
    add('| --- | --- | --- | ---: | ---: | ---: | ---: |')
    for g,group in raw.items():
        for key,panel in group.items():
            k=int(key)
            if k==80:continue
            for m in METHODS:
                values=[]
                for z in panel['results']['p05'][m]:
                    values.extend([' / '.join(pct(t['change'][2]) for t in z['steps']),delta(z['delta'])])
                add(f"| {LABELS[g]} | {k-1}→{k} | {METHOD[m]} | "+' | '.join(values)+' |')
    add('')
    add('## 只换参照，或只换文字')
    add('')
    add('对 89 和 90 词分别试算两条规则。快速检查按各自的统计基准重新计算，Desklib 和 Lukkinen 各自保留同一输入的分类分数，只交换对应阈值。只用实际长度下的决定计入主表。下表按 5% 档给出变动数。各格均为原稿 / 变体。')
    add('')
    add('| 部位 | 检查 | 发生翻转 | 只随参照变 | 只随文字变 | 两者都变才翻转 | 任一改变即翻转 | 两者相抵 |')
    add('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |')
    for g in ('introduction','quant-introduction','all','cue'):
        for m,z in section(g,90)['results']['p05'].items():
            a=' / '.join(str(t['steps'][1]['change'][0]) for t in z)
            values=[pair([r['reasons'] for r in z],name) for name in ['rule','text','joint','either','cancel']]
            add(f"| {LABELS[g]} | {METHOD[m]} | {a} | "+' | '.join(values)+' |')
    add('')
    add('“两者相抵”指单独改任何一项都会改变原来的决定，但两项一起改回来，实际两版状态相同。它不计入发生翻转。差异随文字变也包含分词、补齐或数值计算方式的影响。16 种组合按“89 词用短参照、89 词用长参照、90 词用短参照、90 词用长参照”排列，1 表示超过。完整组合包含两个端点相同，但只有一个交叉试算与实际不同的情形。')
    add('')
    add('## 摘要到 80 词才出现对照')
    add('')
    add('这里刻意选短前缀，不要求摘要已经写完。78、79 词没有匹配阈值。下表只统计有参考线的两次读数，括号列出 80→81 从无到有、从有到无的次数。不能把第 80 个词之前视为未触发。')
    add('')
    add('| 摘要 | 检查 | 原稿 80 → 81 | 改写 80 → 81 |')
    add('| --- | --- | ---: | ---: |')
    for g in ('abstract','quant-abstract'):
        for m,z in section(g,80)['results']['p05'].items():
            def change(v):
                a=v['steps'][2]
                return f"{v['alerts'][2]} → {v['alerts'][3]}（+{a['appear']} / −{a['vanish']}）"
            add(f"| {LABELS[g]} | {METHOD[m]} | {change(z[0])} | {change(z[1])} |")
    add('')
    add('## 换成 1% 档时还会翻转吗')
    add('')
    add('下表为中心一步出现或消失的原稿 / 变体数。分母与 5% 表相同。1% 是给定参考窗口上的名义目标，不是这批短选区的实际误报率。')
    add('')
    add('| 部位 | 选区 | 快速 | Desklib | Lukkinen |')
    add('| --- | --- | ---: | ---: | ---: |')
    for g,group in raw.items():
        for key,panel in group.items():
            k=int(key)
            j=1 if k!=80 else 2
            cols=[' / '.join(str(r['steps'][j]['change'][0]) for r in panel['results']['p01'][m]) for m in METHODS]
            add(f"| {LABELS[g]} | {k-2+j}→{k-1+j} | "+' | '.join(cols)+' |')
    add('')
    add('## 在实际两稿工具上核对原话')
    add('')
    add('[附加方案](edge-location-plan.md) · [分组计数](edge-positions.csv) · [程序摘要](edge-position-summary.json)')
    add('')
    add('同一篇的短选区作为 A，增加一词后作为 C。选区的原字符位置已知，因而可核对程序是否把任一词跳到了另一个位置。两稿按默认 10 个连续词对齐，要求每边唯一、双向一致且串内字符匹配。包括主分析中可能因外接组件截断而退出的输入。每一步各自保留未对齐、未评估和变化的位置。')
    add('')
    add('| 对照途径 | 成功 / 提交 | 两边原有位置次 | 可对齐 | 位置错误 | 窗口状态可比 | 旧词中改变高亮 | 其中未对齐 |')
    add('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
    for title,g in [('快速检查，5%',bridge['quick']),('导入两款报告，5% 与 1%',bridge['reports'])]:
        add(f"| {title} | {g['completed']:,} / {g['attempts']:,} | {g['oldWords']:,} | {g['aligned']:,} | {g['errors']:,} | {g['compared']:,} | {g['trueMoved']:,} | {g['missedMoved']:,} |")
    add('')
    add('快速检查逐次调用页面使用的同一模块。报告路径取 10 层、每层 30 对，两端与三个相邻步骤，分别用两款检测器的实际原分，按两个预算重建报告，再读入对照模块。重复读同一位置算作多次核对。仅浏览器和宿主的专门测试实际点击了界面。真实删改、换序和多版合稿不能从这里推断准确率。')
    add('')
    add('## 复查时应该看什么')
    add('')
    add('在[两稿工作台](../../docs/Drafts.html)选择“两稿变化”。先确认 A 和 C 各自取了哪一段、分了几窗，再查原分、阈值和上下文。如果支持的只是整窗相似性，不应为消除提示而删掉必要的实验条件或图表读数。[演示](../../docs/DRAFTS.md)用的是特意挑选的虚构例子，未加入上面任何一组。')
    add('')
    for k,r in data['runtime'].items():
        add(f"- {METHOD[k]}。CUDA，FP16。载入 {r['setup']:.2f} 秒，{data['inputs']['selections']:,} 个独立请求的打分合计 {r['scoreSeconds']:.2f} 秒。没有跨请求复用。")
    add('')
    add('每款收到 '+format(data['inputs']['windows'],',')+' 个窗口，每个请求包含一或两窗。测量期间机器还在运行复算，耗时只说明本次工作量。两款分类器仅提供读数。这里没有训练新检测器、改变默认阈值或更换测试组。图段原文与改述片段可以来自同一论文的不同位置。以上均是回顾性的稳定性试验，没有增加可用于判断作者身份的独立证据。')
    return '\n'.join(out)+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__ or a.record and any(f.exists() for f in [RATES,GRID_PATH,ARTICLE]):
        p.error('Enable assertions. Record only to fresh files.')
    data=load(OUT)
    pos=load(PATH)
    check(data,pos)
    rates,grid=lines(data)
    for file,txt in [(RATES,rates),(GRID_PATH,grid),(ARTICLE,tables(data,pos))]:
        if a.record:
            with file.open('x',encoding='utf8',newline='\n') as f:f.write(txt)
        assert file.read_bytes()==txt.encode('utf8'),file.name
    print('Checked 360 transitions, 48 sets of 16 cells, position counts and generated narrative.')
