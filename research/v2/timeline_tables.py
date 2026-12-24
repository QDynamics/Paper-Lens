"""Create the reproducible Chinese study tables using only the released, text-free records."""
from timeline_eval import (argparse,read,dh,BASE,DEV,LOCK,OUTPUT,COUNT,TIME,DATA,METHODS)
from timeline_prepare import FRAME,RECEIPTS,records,SAMPLE
from timeline_sources import public
from timeline_test import views
FILE=BASE.parent/'TIMELINE.md'
LABEL={'rank':'窗口排名','shift':'摘要措辞','combined':'合并指标','desklib':'Desklib','luca':'Lukkinen',
       'amount':'改动比例','final':'新词表 · 末稿','delta':'新词表 · 差','half':'新词表 · 减半初稿','edit':'新词表 · 增删'}
def label(k):return '两稿差 · '+LABEL[k[2:]] if k.startswith('d-') else LABEL[k]
def p(x):return '—' if x is None else f'{100*x:.2f}%'
def f(x):return '—' if x is None else f'{x:.3f}'
def ci(a,scale=1):return '—' if not a else ('[%.2f, %.2f]' if scale!=1 else '[%.3f, %.3f]')%(a[0]*scale,a[1]*scale)
def freq(a):return '—' if not a else f'{a[0]}/{a[1]} · {p(a[2])}'
def diff(a,scale=100):
    v=a['value']*scale
    return (f'{v:+.2f}' if scale>1 else f'{v:+.3f}')+' '+ci(a['ci'],scale)
def many(d):return '、'.join(k+' '+str(n) for k,n in sorted(d.items()) if k!='ok' and n) or '无'
def render():
    result=read(OUTPUT);dev=read(DEV);m=result['chosen'];a=result['existing'];e=result['external'];s=result['self']
    assert result['reference']==dh(LOCK) and all(dev[k]==result[k] for k in ('chosen','existing','external'))
    assert dev['cuts'][m]['p05']==result['primary']['arms'][m]['p05']['cut']
    lock=read(LOCK);src=read(RECEIPTS);screen=read(FRAME);terms=read(COUNT);inputs=read(DATA);runtime=read(TIME)
    sample=result['sample'];main=result['primary'];arms=main['arms'];sub=result['sensitivity']
    n=main['n'];q=main['change']['p05'][a];own=main['change']['p05'][s]
    verdict=result['decision'];miss=[k for k,v in verdict['criteria'].items() if not v]
    picked=views(dev)
    lines=[]
    def add(*xs):lines.extend([*xs,''])
    def row(*cells):lines.append('| '+' | '.join(map(str,cells))+' |')
    def head(*args):
        row(*args)
        row('---',*(['---:']*(len(args)-1)))
    add('# 物理摘要的两个版本能否帮助识别额外润色？')
    add(f'同一篇文章保留三份摘要。A 是第一版，B 是有共同作者的后续公开版，C 是对 B 的一次存档 AI 润色。主要比较 A → B 与 A → C。每篇论文同时贡献一个对照和一个阳性，最终测试有 {n} 篇。原文报警用作误报的代理，无法排除编辑、合作者或当年的语言软件参与。')
    add(f'开发集选出的候选是**{label(m)}**。5% 校准目标下，相比{label(a)}，检出相差 {diff(q["tp"])} 个百分点，原文报警相差 {diff(q["fp"])} 个百分点。和它自己的末稿版本（{label(s)}）相比，检出相差 {diff(own["tp"])} 个百分点。区间均为 95%。')
    add(('达到预设条件，仅限用户主动查看的物理摘要两稿对照。' if verdict['passed'] else '未达到预设条件，仅作为研究结果。未通过的项目为 '+'、'.join(miss)+'。')+
        ('相对自身末稿的检出增量区间下界大于零。' if verdict['versionIntervalPositive'] else '相对自身末稿尚无可靠的前稿增益。')+'这项比较只适用于这样的历史版本与特定润色流程。')
    add('## 样本与隔离')
    add('使用 [GPABench2 的历史物理分组](https://github.com/liuzey/CheckGPT-v2/tree/7843f674c6d167e4e7baa1dc32b62530a6fa4ee6/GPABench2)，按 [arXiv 元数据接口](https://info.arxiv.org/help/api/user-manual.html)和[使用规则](https://info.arxiv.org/help/api/tou.html)核对版本。只查询已公开编号。初稿与末稿截至 2022 年 10 月，二者须有共同署名、摘要发生变化、末稿与存档原文在统一空白后相同。')
    add(f'冻结抽样 {src["n"]:,} 篇，保留 {src["status"]["ok"]:,} 篇。排除原因按首个不合格项计，{many(src["status"])}。对 8 份版本和衍生文本做连续 18 词排重。与第 21 节重合的论文仅作推导、开发或校准，核对重合时豁免了这些文章自身的旧窗口。')
    head('类别和用途','元数据符合','旧材料重合','跨文章重合','保留')
    for k,v in sorted(screen['summary'].items()):row(k,v['found'],v['old'],v['shared'],v['keep'])
    add('')
    add('quantum 为主类 quant-ph，cross 为交叉列入，other 为其他物理。两类重合可同时发生。fit 再由固定散列划为词表推导和方法选择。cal 只读取两份原稿来定阈值。测试文章与同一篇的所有衍生文本一起留出。')
    add(f'共 {inputs["rows"]:,} 条可打分输入。按输入计跳过 {sum(inputs["missing"].values()):,} 条（{many(inputs["missing"])}）。推导组有 {terms["n"]["quantum"]} 篇量子主类和 {terms["n"]["other"]} 篇其他物理，可用词表共 {terms["terms"]} 项。要求两类的增删方向一致。详见[预登记](PROTOCOL.md)。')
    head('分组','筛查后','可评估','跳过率','首项原因')
    for name,v in [('校准',dev['cal']),('开发',dev['validation']),('主测试',sample),('另一提示',sub['alternate']['population']),('起草',sub['write']['population']),('接写',sub['complete']['population'])]:
        row(name,v['n'],v['evaluated'],p(1-v['evaluated']/v['n']),many(v['why']))
    add('')
    add(f'主测试中 {sample["unchangedEnd"]} 篇润色输入与末稿对照完全相同，{sample["noChangeVsFirst"]} 篇润色稿与初稿的可见单词完全一致，照常计入。分母要求 A、B、C 均得到单个 80–360 词的英语摘要窗口、未被任何组件截断且 A 与 B 的可见词序有改动。')
    add('## 先选方法，再看测试')
    add('开发集按 5% 档检出率、较低报警率、AUC 依次选取。每种分数从高到低排列校准原稿，取 floor((n+1) × 预算) 位置，严格大于阈值才提示。阈值附近的并列样本可能使报警率偏低。')
    head('指标','5% 阈值','1% 阈值','开发原文报警','开发润色检出','开发 AUC')
    for k in METHODS:
        h=dev['metrics']['p05'][k]
        row(label(k)+(' ✓' if k in (a,e,m) else ''),f(dev['cuts'][k]['p05']),f(dev['cuts'][k]['p01']),freq(h['human']),freq(h['polish']),f(h['auc']))
    add('')
    add(f'标记依次涵盖既有离线对照（{label(a)}）、独立分类器对照（{label(e)}）与两稿候选（{label(m)}）。其他方法作消融，不按测试最高分临时替换。')
    for budget,title in [('p05','5%'),('p01','1%')]:
        add('## '+title+' 校准目标下的测试')
        head('指标','原文报警','润色检出','AUC','同篇胜率','报警/千词','词精确率','词召回','词 F1')
        for k in METHODS:
            v=arms[k][budget]
            row(label(k),freq(v['human']),freq(v['polish']),f(v['auc']),p(v['within']),f(v['fpPerK']),p(v['wordPrecision']),p(v['wordRecall']),f(v['wordF1']))
        add('')
        add('同篇胜率是 C 的得分高于 B 的比例，平手计半。每千词计对照摘要报警数。词级指标把整份润色稿算作阳性、整份原稿算作阴性，按篇是否提示回填整篇。它们不能验证单个改写词的定位。')
        head('指标','原文报警 95%','检出 95%','AUC 95%')
        for k in picked:
            z=arms[k][budget]
            row(label(k),ci(z['human'][3:5],100),ci(z['polish'][3:5],100),ci(z['aucCI']))
        add('')
        head(label(m)+' 减去','新增/失去检出','检出差与 95%','报警差与 95%','AUC 差与 95%')
        for k,t in main['change'][budget].items():
            u=t['tp']
            row(label(k),f'{u["gained"]}/{u["lost"]}',diff(u),diff(t['fp']),diff(t['auc'],1))
        add('')
        add('单个率的区间为 Wilson 百分数。差值以百分点计，按论文配对重抽样 10,000 次。AUC 与 AUC 差的区间用相同的 2,000 次论文重抽样。均为名义区间，无多重比较校正。')
    add('## 按改动量分层比较')
    add('改动比例为 1 减去两倍最长公共词序列长度占前后总词数的比值。每一档按两个组较小的样本数加权，计算同档内原文与润色稿之间的排序，再汇总各档。不保证权重相等的两组内容、作者或写作目的相同。')
    head('改动档','A → B','A → C','权重')
    for x in main['severity']:
        row(f'{x["low"]*100:g}% 至 {x["high"]*100:g}%',x['human'],x['polish'],x['common'])
    add('')
    t=arms[m]['p05']
    add(f'区间含下界，最后一档包含上界。共同权重 {t["common"]}/{n}（{p(t["common"]/n)}）。末三列另限同一篇的两次改动量相差不超过 5 个百分点，共 {t["close"]["n"]} 对。均用 5% 档。')
    head('指标','加权报警','加权检出','加权 AUC','相近幅度的报警','相近幅度的检出','相近幅度 AUC')
    for k in picked:
        z=arms[k]['p05'];b=z.get('adjusted',{});c=z['close']
        row(label(k),p(b.get('fp')),p(b.get('tp')),f(b.get('auc')),freq(c['human']),freq(c['polish']),f(c['auc']))
    add('')
    add('## 迁移与敏感性')
    add('每格依次为对照报警数、阳性检出数、AUC。所有方法沿用 5% 校准档，分母为该行论文数。署名排除按接口返回并归一化的姓名比较，无法消除同名和异名。改动档按 A → B 的改动量划分。')
    head('样本','篇数',*[label(k) for k in picked])
    for k,l in [('other','其他物理'),('quantum','量子主类'),('cross','量子交叉'),('bothQuantum','量子合计'),
            ('separate','跨组无重复署名'),('shared','跨组有重复署名'),('small','改动低于 10%'),('substantial','改动至少 10%'),
            ('plain','三份无 TeX 标记'),('direct','润色以前一份 B 作先稿'),('alternate','另一提示'),('originalBoth','两提示均合格 · 主提示'),
            ('alternateBoth','两提示均合格 · 另一提示'),('write','起草'),('complete','接写')]:
        x=sub[k]
        def cell(t):
            h=x['methods'][t]
            return f'{h["human"][0]} / {h["polish"][0]} / {h["auc"]:.3f}'
        row(l,x['n'],*[cell(t) if x['n'] else '—' for t in picked])
    add('')
    add('直接润色行的阳性臂比较 B → C，对照臂保持 A → B。起草和接写是独立的历史任务，借 A 作为对照的先稿不能证明生成时真的用过 A。交叉列入的量子论文只参与测试。')
    add('## 可追溯的成功与失败示例')
    add('下表按固定档案顺序取各类的首例。原文可按版本查看。仅给编号、改动比例与是否越过 5% 阈值，不转发摘要和润色稿。每格的两项依次是自然后稿、存档润色稿。')
    head('实例','公开摘要','改动量','候选','原离线对照','组件对照')
    versions={v['code']:v for v in public()}
    index={v['paper']:versions[v['code']] for v in records(SAMPLE)}
    for key,ok in [('自然稿报警',lambda h,g,d:h),('漏检',lambda h,g,d:not g),
                   ('检出交换 · 新增',lambda h,g,d:g and not d),('检出交换 · 失去',lambda h,g,d:d and not g),
                   ('只对润色稿提示',lambda h,g,d:g and not h)]:
        for case in main['cases']:
            y=case['status']
            if not ok(*y[m],y[a][1]):continue
            v=index[case['paper']];code=v['code'];last=v['versions'][-1]['version']
            uri='https://arxiv.org/abs/'+code
            def marks(k):return ' / '.join('越线' if j else '未越线' for j in y[k])
            row(key,f'[{code}v1]({uri}v1) → [v{last}]({uri}v{last})',' / '.join(map(p,case['edits'])),marks(m),marks(a),marks(e))
            break
        else:row(key,'无','—','—','—','—')
    add('')
    add('## 执行与复核')
    add('下表统计本机组件打分用时。批量 192，最后一批可短于此数。启动、文本准备和统计重抽样分别处理，不能据此预计单击检查的延时。')
    head('组件','设备','初始化合计（秒）','打分合计（秒）','平均毫秒/条','截断/总数')
    for k,x in runtime['components'].items():
        row(label(k),x['device']+' · '+x['precision'],f(sum(x['setup'])),f(x['seconds']),f(x['averageMs']),f'{x["clipped"]}/{x["n"]}')
    add('')
    tests={'sample':'主样本量','quantum':'量子样本量','limit':'原文报警上限','difference':'相对原文报警上限','gain':'检出差','interval':'区间下界','otherPrompt':'另一提示','adjusted':'按改动量分层'}
    add('预先约定的准入检查见[方案](PROTOCOL.md)。'+'，'.join(tests[k]+('通过' if v else '未通过') for k,v in verdict['criteria'].items())+'。')
    add(f'冻结文件 SHA-256 为 {dh(LOCK)}。其中固定抽样下限 {lock["plan"]["minN"]}，量子至少 {lock["plan"]["quantum"]}，对照报警至多 {p(lock["plan"]["fp"])}，相对报警最多增加 {100*lock["plan"]["deltaFP"]:g} 个百分点，检出至少增加 {100*lock["plan"]["gain"]:g} 个百分点。')
    add('检查[开发选择](timeline/development.json)、[测试结果与分篇记录](timeline/test.json)、[版本索引摘要](timeline/versions.json)、[词项计数](timeline/changes.json)和[复现命令](REPRODUCE.md)。统计表与原始判别结果分开保存。')
    return '\n'.join(lines).strip()+'\n'
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    a=parser.parse_args()
    text=render()
    if a.check:assert FILE.read_text('utf8')==text
    else:FILE.write_bytes(text.encode())
    print('Physics version tables',dh(FILE))
