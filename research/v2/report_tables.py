"""Render the published measurements from fixed summaries. No fitting or requests."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
D=HERE/'results'
def read(name):
    return json.loads((D/(name+'.json')).read_bytes())
def fmt(x,k=3):
    return '—' if x is None else ('%.*f'%(k,x))
def interval(x):
    if x is None:return '—'
    if isinstance(x,(float,int)):return fmt(x)
    return fmt(x[0])+(f' [{fmt(x[1])}, {fmt(x[2])}]' if len(x)>=3 else '')
def pc(x):
    return '—' if x is None else f'{100*x:.2f}%'
def rate(x):
    if not x or x[2] is None:return '—'
    return f'{x[0]}/{x[1]} · {pc(x[2])}'+(f' [{100*x[3]:.2f}, {100*x[4]:.2f}]' if len(x)>=5 else '')
def metric(row):
    a=row.get('fpr',row.get('before',row.get('fp')))
    b=row.get('tpr',row.get('after',row.get('tp')))
    return [rate(a),rate(b),fmt(next((row[k] for k in ['perK','fpK','beforePerK','perThousand'] if k in row),None))]
display={'quick':'快速','contrast':'正文对照','edits':'正文对照 + 用词','rank':'归档排名','shift':'摘要用词',
         'combined':'排名 + 用词','luca':'Lukkinen','desklib':'Desklib','coverage':'高亮覆盖率','legacy50':'1.1 固定 50%'}
def method(s):return display.get(s,s)
roles={'abstract0':'摘要','introduction60':'引言 60','introduction120':'引言 120',
       'figure60':'图解读 60','figure120':'图解读 120','figure':'图解读组','introduction':'引言组','paper':'文章组'}
buf=[]
def text(s):buf.extend([s.strip(),''])
def table(header,rows):
    head=header.split('|')
    assert rows
    buf.append('| '+' | '.join(head)+' |')
    buf.append('| '+' | '.join(['---']*len(head))+' |')
    for row in rows:
        assert len(row)==len(head),(len(row),len(head),row)
        buf.append('| '+' | '.join(str(x).replace('|','/').replace('\n',' ') for x in row)+' |')
    buf.append('')
def study(rows,name,methods,settings=('p05','p01'),first=''):
    for m,v in methods.items():
        for p in settings:
            k=first+p
            if k not in v:continue
            rows.append([name,method(m),{'p05':'5%','p01':'1%'}[p],*metric(v[k]),interval(v.get('auc'))])
common='样本|方法|目标|原稿报警率|变体报警率|原稿每千词误报窗|AUC'
def intro():
    text("""# Paper Lens 2.0 实验明细

从同目录的固定实验记录生成。读表前请先看[报告](REPORT.md)和[协议](PROTOCOL.md)。运行 `python research/v2/report_tables.py --check` 可核对本文件。

- 报警率单元格给出分子、分母、百分率和 95% Wilson 区间，区间单位为百分点。AUC 和定位指标以 0–1 表示，方括号为有记录的 95% 重采样区间。无区间的数值是点估计。破折号表示未测、无定义或不适用。
- 目标是原稿校准分位。阈值比较严格大于，旧版固定 50% 使用大于等于。不同语料、窗口、长度、任务和论文组的分母不同。请在同一行组内比较。正例率、论文数和入选标准不同的结果不能直接排名。
- 原稿沿用上游标签或历史发表时间，只作为负对照。历史原稿上的报警率是误报代理。每千词误报窗是原文报警窗口数量除以对应原文词数再乘 1,000。对照集只有原稿时不填检出率和 AUC。模拟、翻译、轻度润色、学科迁移和同一作者的偏差可破坏假设。
- IDMGSP 的 edit、draft、control、quant 分别对应已改写、生成、未改动对照、量子子集。结论见原始派生记录及主报告。不同档位的数据有交叠，不合并为一个总分。""".replace('`',chr(96)))
    text('## 1　历史基线与共同可比样本')
    d=read('replay')['metrics']
    q=[]
    for key in ('original_50','original_100','coverage_calibrated','mean_rank_calibrated'):
        a=d[key]
        for part in ['cal','other','quantum']:
            z=a[part];n=z['n']
            q.append([key,part,fmt(a['threshold']),n,pc(z['fp']/n),pc(z['tp']/n),fmt(z['auc'],5)])
    table('方法|分区|阈值|对数|原文报警|生成报警|AUC',q)
    a=d['quantum_paired_bootstrap']
    text('量子标题子集按论文配对重采样 '+str(a['replicates'])+' 次，连续排名相对高亮覆盖率的 AUC 差为 '+interval([a['difference'],*a['ci95']])+'。')
    d=read('metrics')
    table('原始面板|窗口|两检测器均完整|仅按截断计的跳过率|Desklib 截断|Lukkinen 截断',[
        [k,r['n'],r['complete'],pc(1-r['complete']/r['n']),r['desklibClipped'],r['lucaClipped']] for k,r in d['eligible'].items()])
    text('主表采用可比完整输入。摘要需配对完整，SciHRA 需三份完整，正文人工与生成是非配对样本。coverage 的校准阈值可能达到 100，严格大于会导致完全不报警。这里使用通用参考，不混入物理行业的附加阈值。来源为 metrics.json。')
    rows=[]
    for name,ms in d['unclipped'].items():
        if 'legacy50' in ms['coverage']:rows.append([name,'1.1 固定','50% 线',*metric(ms['coverage']['legacy50']),interval(ms['coverage']['auc'])])
        study(rows,name,ms)
    table(common,rows)
    text('## 2　短文本的实际应用重放')
    current=json.loads((HERE/'stress-current.json').read_bytes())['results']
    text('每格为出现至少一个提示的样本数 / 至少有一个可比窗口的样本数。分母为零表示全部未评估。non-overview 汇总其他五类，不能与分项相加。末五类是另四组笔记及其衍生文本。全部为已知开发案例。')
    text('两表使用同一批样本。排版修正后，公式旁的空白改变了两个打分字符串。Lukkinen 对 C5 的 5% 判断翻转。参见[交付实测](stress-current.json)和[历史数据](results/stress-application.json)。')
    for label,d in [('交付版',current),('更改排版处理之前',read('stress-application'))]:
        text('### '+label)
        rows=[]
        for group,s in d['groups'].items():
            for p,z in s.items():
                rows.append([group,'5%' if p=='p05' else '1%',z['quick']['n']]+[str(m['hit'])+'/'+str(m['compared']) for m in z.values()])
        table('类别|预算|给定|快速|用词组合|Desklib|Lukkinen',rows)
    text('## 3　物理领域原稿与图注')
    d=read('strict')['screened']
    rows=[]
    for role,g in d['roles'].items():
        for k,settings in g['methods'].items():
            for p,v in settings.items():
                a,b=v['unadjusted'],v['guarded']
                rows.append([roles[role],method(k),p,rate(a['rate']),rate(b['rate']),fmt(b['perK']),pc(1-g['eligible']/d['papers'])])
    table('窗口|方法|目标|通用阈值|物理阈值|物理误报窗/千词|原稿未入选率',rows)
    text('上表以严格题名检索、剔除重叠后的历史论文为分母。下表使用单独的图注压力测试阈值。SciCap 和 VisText 的写作任务、结构和风格不同。图注测试没有启用为产品报警。')
    rows=[]
    for length,group in read('captions')['screened'].items():
        for name,z in group['tests'].items():study(rows,name+' '+length,z['methods'])
    table(common,rows)
    text('## 4　正文与图解读迁移')
    text('下表按已筛选的论文和片段比较。采用 Physics 档位。在没有对应角色阈值的方法上沿用通用参考。ana-figure 是专家撰写的图解读负对照，没有生成标签。AIGTxt 的行限于许可范围内的本地研究。')
    rows=[]
    for group,z in read('transfer')['screened'].items():
        if '-length-' in group or '-astro-' in group or '-control-' in group:continue
        study(rows,group,z['methods'],first='physics-')
    table(common,rows)


def editing():
    text('## 5　摘要生成、润色、结构调整和真实作者修订')
    text('GEN 与 APT 表示冻结的论文配对抽样。相同原稿可出现在多个操作行，不能把它们当作独立论文相加。只报告实际已计算的档位。MixSet 两个长度是通用正文参考。art 为 SciHRA 改写，agt 为生成。')
    d=read('editing-summary')
    rows=[]
    for corpus in ('gen','apt','mixset'):
        for length,items in d[corpus].items():
            for kind,v in items.items():
                study(rows,corpus+' '+kind+(' '+length if corpus=='mixset' else ''),v['stats'],('p05',),
                     'general-' if corpus=='mixset' else 'physics-')
    for kind,v in d['other'].items():
        if 'methods' in v:study(rows,kind,v['methods'],first='physics-')
        else:
            for m,z in v.items():
                for p in ('p05','p01'):
                    a=z['physics-'+p]
                    rows.append([kind,method(m),p,rate(a['rate']),'—',fmt(a['perK']),'—'])
    for kind,v in read('language-transfer')['screened'].items():
        study(rows,'IDMGSP '+kind,v['methods'],first='physics-')
    table(common,rows)
    text('下表针对原始输入重跑可移植算法。regular 使用实际应用可接收的原稿与变体配对。sensitivity 另排除预先定义的格式痕迹。不要把格式清理的效果解释为措辞鉴别能力。')
    rows=[]
    for group,z in read('raw-application').items():
        for k in ('regular','sensitivity'):
            study(rows,group+' '+k+' (供选 '+str(z['requested'])+')',z[k]['methods'])
    table(common,rows)
    text('作者修订对照采用 arXivEdits 的匹配 120 词窗口。两版均作为历史负对照，差值以比例为单位，按稿件重采样。')
    rows=[]
    for m,opts in read('author-revisions')['screened']['methods'].items():
        for p,v in opts.items():rows.append([method(m),p,rate(v['before']),rate(v['after']),interval(v['change']),rate(v['new'])])
    table('方法|目标|早稿报警率|修订稿报警率|变化|新增报警',rows)
    text('## 6　局部改写与摘要上下文')
    text('OpAI 的新稿组使用共同可比的 278 篇。whole 给整篇摘要一次分数，dense 取重叠窗口最大值并另校准。rank 的 dense 版本在应用中也独立计算。定位按覆盖词统计，单一整体判断等于把全部词放在同一窗口。此处使用物理阈值。')
    g=read('context-guard')
    rows=[]
    for name,v in g['panels']['new-papers'].items():
        if name=='n':continue
        for key,m in v.items():
            if key.startswith('coarse-') or key=='dense-contrast':continue
            for p in ('p05','p01'):
                a=m[p];l=a['location']
                rows.append([name,key,p,rate(a['fpr']),rate(a['tpr']),fmt(a['fpK']),interval(m['auc']),
                             interval(l['precision']),interval(l['recall'])])
    table(common+'|词级精确率|词级召回率',rows)
    text('同一上下文统计量在历史量子论文的转移。整篇和局部使用不同的零假设分布，下面两组阈值的结果不可取并集。')
    rows=[]
    for k,m in g['domains']['screened'].items():
        if k.startswith('coarse-') or k=='dense-contrast':continue
        for p,a in m.items():
            rows.append([k,p,rate(a['unadjusted']['rate']),rate(a['guarded']['rate']),fmt(a['guarded']['perK'])])
    table('方法|目标|通用原稿报警|物理原稿报警|物理误报窗/千词',rows)
    text('有旧稿时，Versions 标记变化句并按参考修改区间验收。每版 266 篇，跨版本按论文聚类。分母没有改动时召回率无定义。这里测量文本变化，不能证明修改来源。')
    table('版本|篇数|涉及变化的篇数|原始目标词|正确定位词|误定位词|精确率|召回率',[
        [k,x['nDocs'],x['changedDocs'],x['gold'],x['tp'],x['fp'],interval(x['precision']),interval(x['recall'])]
        for k,x in read('revision-accuracy-release').items()])

def grouped():
    text('## 7　整篇和章节聚合')
    text('文章级需要至少五窗和 600 词。引言组和图解读组需要至少两窗和 150 词。Physics 的组级统计量是可比较词中超过窗口阈值的比例，再按组做一次校准。any 表示任一窗口报警。IDMGSP 文章组仅含可取得的三个章节，不代表完整论文。')
    d=read('paper-summary')['screened']
    rows=[]
    for role,z in d.items():
        for name,v in z['coverage'].items():
            rows.append([roles[role],name,v['total'],v['clean'],v['eligible'],pc(1-v['eligible']/v['total']) if v['total'] else '—',
                         v['words'],pc(v['words']/v['allWords']) if v['allWords'] else '—'])
    table('单元|来源|原数|筛后|合格|未入选率|可比词|词数占比',rows)
    rows=[]
    for role,z in d.items():
        for name in ['physics2','strict','idm-edited-original','idm-edited-variant','idm-quantum-original','idm-quantum-variant',
                     'idm-original','idm-generated','idm-control-original','idm-control-variant']:
            if name not in z['sample']:continue
            for m in ['quick','desklib','luca']:
                for p,v in z['sample'][name]['methods'][m+'-physics'].items():
                    rows.append([roles[role],name,method(m),p,rate(v['any']),rate(v['fraction']),fmt(v['perK'])])
    table('单元|来源|方法|目标|任一窗报警|组级报警|每千词报警窗',rows)
    rows=[]
    for role,z in d.items():
        for name,v in z.get('comparisons',{}).items():
            for m,s in v['methods'].items():
                rows.append([roles[role],name,method(m),v['nh'],v['ng'],interval(s['fraction-p05']),interval(s['fraction-p01']),interval(s['mean'])])
    table('单元|对照|方法|原稿|变体|5% 覆盖率 AUC|1% 覆盖率 AUC|平均排名 AUC',rows)


def mixed():
    text('## 8　人机混合正文的局部定位')
    text('基于 DAGPap24。用释义和摘要化词作主正例。普通同义词替换另列，严格精确率把这些词算作非主正例。定位区间按论文聚类。Ⅰ 取产品常规窗口，Ⅱ 在同批 933 篇混写论文的限定窗上使用独立标定，Ⅲ 使用另 1,200 篇混写论文评估快速分数。不同组的分母和阈值不同。')
    a=read('mixed-summary')['screened']
    d=read('ledger-final')
    rows=[]
    def row(group,name,p,u):
        rows.append([group,name,p,interval(u['precision']),interval(u['strictPrecision']),interval(u['recall']),
            interval(u['originalFP']),interval(u['paraphrase']),interval(u['summary']),interval(u['boundaryRecall']),
            fmt(u['counts']['falseWindowsPerK'])])
    for name,opts in a['shipped'].items():
        for p in ('p05','p01'):row('Ⅰ',method(name),p,opts['physics-'+p]['mixed'])
    parts=[]
    for name,opts in a['candidates']['methods'].items():
        for key,v in opts.items():parts.append(('Ⅱ',method(name)+' '+key,v))
    for name,v in d['primary']['methods'].items():parts.append(('Ⅲ',method(name),v))
    pure=[]
    for group,label,v in parts:
        for p in ('p05','p01'):
            r=v[p];u=r['mixed']
            row(group,label,p,u)
            pure.append([group,label,p,rate(r['fp']),rate(r['tp']),interval(v['auc']),interval(u.get('f1'))])
    table('组|方法|目标|词精确率|严格精确率|词召回率|原文词报警比例|释义召回|摘要化召回|边界召回|原文误报窗/千词',rows)
    text('下表在每篇稿件中分别取一个全原文窗和有条件时一个全改写窗。混写 F1 仍来自所有合格混写窗。single 是单窗，local 是同节近邻，relative 是稿内相对读数。未通过预设验证的算法只在研究记录中保留。')
    table('组|方法|目标|纯原文窗报警|纯改写窗报警|AUC|混写词 F1',pure)
    text('Ⅲ 的其他独立稿组、量子子集及历史压力复核。unseen 是另一批 IDMGSP 论文，quant-ph 是其子集。known 是已有结果的复核。图解读指定独立正例仍不足。')
    rows=[]
    for name,group in d['secondary'].items():
        for role in ('introduction','conclusion'):study(rows,name+' '+role,group[role]['methods'],first='physics-')
    for name,x in d['known'].items():study(rows,'known '+name,x['methods'],first='physics-')
    table(common,rows)
    text('Ⅱ 的 Desklib 邻窗迁移到较早文章。control 每篇只抽一个，any 表示扫描后至少碰到一窗。可见长文误报累积。')
    rows=[]
    for group,v in read('locality')['transfer'].items():
        for m in ['single','local']:
            for p,x in v[m].items():rows.append([group,m,p,rate(x['control']),rate(x['any']),pc(x['share']),fmt(x['perThousand'])])
    table('来源|模式|目标|原文抽样窗报警|原稿任一窗报警|高亮词比例|每千词误报窗',rows)

def evidence():
    text('## 9　科学证据、阅读与版本定位')
    text('功能回归先暴露问题再修复，验收材料可见。自然论文上的三轮判断为同一开发会话的内部判读。分类统计按被抽中的规则输出分层，不能用下表估计所有主张的正确率。')
    rows=[]
    for wave,suffix in [(1,''),(1,'-release'),(2,''),(2,'-notation'),(3,'')]:
        x=read('evidence-audit'+str(wave)+suffix)
        for k,v in x['stats'].items():
            if not v['n']:continue
            rows.append([str(wave)+suffix,k,v['n']]+[v['reference'].get(key,0) for key in ['supported','conflict','insufficient']])
    table('波次与版本|程序输出|样本|句对有支持|句对有冲突|句对证据不足',rows)
    text('测点峰谷。开发题和算术迁移都以每条陈述为单位，合格须同时通过适用的所有检查。迁移题每篇共十题，取公开表格中的两个数字列，重新指定虚构坐标与单位。仅测试受控算术和英文模板，不评价论文原图。')
    rows=[]
    for title,name in [('开发 · 改动前','extrema-initial'),('开发 · 改动后','extrema-current'),
                       ('数值迁移 · 首轮','extrema-transfer-initial'),('数值迁移 · 重放','extrema-transfer')]:
        x=read(name)
        rows.append([title]+[str(x[k][0])+'/'+str(x[k][1]) for k in ['passed','statusAndPanel','anchor','pointLinks','abstention']])
    table('阶段|合格|状态与面板|原文定位|导入点索引|合理保留',rows)
    text('阅读定位代理测试。首选与前三名只用有参考答案的问题，错误链接只用无答案的问题。最后一组 fresh 在修改规则后才解封。')
    rows=[]
    for wave in ('initial','current','broad-release','strict','strict-release','fresh-release'):
        x=read('reading-'+wave)
        for label,v in [('all',x['overall']),*x['role'].items(),*(x['question'].items() if wave=='fresh-release' else [])]:
            rows.append([wave,label,v['answerable'],v['first'],v['top3'],v['absent'],v['falseLinks']])
    table('阶段|角色或问题|可回答|首选命中|前三命中|无答案|错误链接',rows)
    text('遮住显式图号后，从同文其他图注中检索。最后一列表示人工移除正确候选后仍推荐了错误目标。')
    rows=[]
    for part in ('physics1','physics2','strict'):
        v=read('trace-'+part)['metrics'];q=read('trace-qualified-'+part)
        rows.append([part,rate(v['base1']),rate(v['new1']),rate(q['shown']),rate(q['precision']),rate(q['recovered']),rate(q['withheld'])])
    table('组|原始首位|改版首位|展示比例|已展示中正确|全部中正确展示|缺目标仍给出建议',rows)
    text('arXivEdits 的已给句界与应用解析句界分别评估。manual 对应人工标注的链接子集。精确率和召回率以已提供的链接表为准，未标记的替代对齐可能合理。')
    rows=[]
    for group in ('dev','train','test'):
        for mode,pairs in read('links-'+group).items():
            for state in ('old','current'):
                r=pairs[state];z=r['metrics']
                rows.append([group,mode,state,r['papers'],r['versions'],interval(z['precision']),interval(z['recall']),interval(z['manual']),interval(z['otherChanged'])])
    table('组|句界|方法|论文|版本对|精确率|召回率|人工链接召回|其他修改召回',rows)

def temporal():
    text('## 10　按时间隔离的量子主题原稿')
    text('时间对照保留 Physics 主阈值。早期原稿给出额外单侧容忍界限，后期是 2022 年 1–10 月样本。较严比较不会增加报警数量。IDMGSP 改写用来观察丢失多少旧正例，没有为图解读补造正例。')
    doc=read('temporal')
    cfg=read('temporal-frozen')
    rows=[]
    titles=[]
    for role,z in doc['roles'].items():
        for name,settings in z['methods'].items():
            for p,x in settings.items():
                if not x:continue
                a=x['current'];b=x['augmented']
                f=cfg[role]['options'][name][p]
                get=lambda a,key:rate(a[key]['rate']) if key in a else '—'
                rows.append([roles[role],method(name),p,z['reference'],f['k'],fmt(a['threshold']),fmt(b['threshold']),
                             get(a,'later'),get(b,'later'),fmt(b['later']['perK']),get(a,'reworded'),get(b,'reworded')])
                titles.append([roles[role],method(name),p,get(a,'unfiltered'),get(b,'unfiltered'),get(a,'titleMatch'),get(b,'titleMatch'),
                    get(a,'quantum-reworded'),get(b,'quantum-reworded')])
    table('角色|方法|目标|早期 n|k|主阈值|较严阈值|后期主报警|后期较严|较严每千词|既有改写主报警|既有改写较严',rows)
    text('筛查前和题名含量子词的敏感性对照。quant-ph 修改组与其他修改组有重合。')
    table('角色|方法|目标|筛查前主报警|筛查前较严|题名组主报警|题名组较严|quant-ph 改写主报警|quant-ph 改写较严',titles)
def mentions():
    text('## 11　带实际图号的科研正文')
    text('独立抽取的 DAGPap24 论文。先排除曾用论文和所有开发集 ID。原始窗口、只收紧标点周围空格的版本、两种格式下嵌套的 60 词片段均可完整评分，才进入比较。原稿标签 0，改写标签 2。成对样本来自同一篇论文的不同段落。')
    d=read('fig-study')
    rows=[]
    for k,r in d['selection'].items():
        w=r['windows']
        rows.append([k,r['articles'],r['fitted'],r['seen'],r['clean'],w['all'],w['eligible'],w['role'],w['numeric'],w['caption'],w['cue'],w.get('invalid',0),w['original'],w['paraphrase'],w['other'],r['cells'],r['clipped']])
    table('组|论文数|撞历史|撞校准|保留|总窗|合格 120|图角色|有图号|图注排除|带线索|格式无效|纯原稿|纯改写|其他|选中|不完整',rows)
    text('同一主会话先对隐藏来源和组别的 40 段作判断。没有使用这些判断拟合或改变阈值。带线索指与图号同句出现趋势、比较或推断表达。')
    table('分组|有图解读|仅提及或图示|上下文不足',[[k,rate(v['reading']),v['counts'].get('depiction',0),v['counts'].get('unclear',0)] for k,v in d['review'].items()])
    rows=[]
    for tag,v in d['screened'].items():
        rows.append([tag,v['n'],v['originals'],v['rewrites'],v['originalChanged'],v['paraphraseChanged']])
    table('组|独立论文|原稿|改写|改动空格的原稿|改动空格的改写',rows)
    text('all 指含图号，cue 限定同句出现线索。paired 要求两类均存在，available 使用每类的全部可用论文。Physics 沿用应用的阈值。local 在本次实验的独立校准原稿上逐方法、逐格式取分位点，不在软件中启用。60 词窗口从原 120 词中围绕图号截取。不同列的比率、AUC 和每千词报警均基于整窗。')
    for group in ('all120','cue120','all60','cue60'):
        rows=[]
        for selection in ('paired','available'):
            v=d['screened'][group+'-'+selection]
            for m,z in v['methods'].items():
                for p in ('physics-p05','local-p05','physics-p01','local-p01'):
                    for layout,variant in z.items():
                        r=variant[p]
                        rows.append([selection,method(m),p,layout,fmt(r['threshold']),*metric(r),interval(variant['auc'])])
        text('### '+group)
        table('取样|方法|目标|格式|阈值|原稿报警率|改写报警率|每千词误报窗|AUC',rows)
    text('同论文 120 词对照的差值。相对快速正文对照的差值在同格式下计算。空格调整的差值为 spaced 减 raw。区间来自按论文重采样。local 的空格比较同时改变输入和校准原稿格式。Physics 比较固定阈值。')
    rows=[]
    for group in ('all120-paired','cue120-paired'):
        for m,z in d['screened'][group]['methods'].items():
            for p in ('physics-p05','local-p05','physics-p01','local-p01'):
                a=z['raw'][p];b=z['spaced'][p]
                rows.append([group,method(m),p,interval(a.get('fpMinusContrast')),interval(a.get('tpMinusContrast')),interval(b.get('tpMinusContrast')),interval(b['fpAfterSpacing']),interval(b['tpAfterSpacing']),b['origFlips'],b['editedFlips']])
    table('组|方法|目标|原稿差|检出差|收紧后检出差|改格式原稿差|改格式检出差|原稿翻转|改写翻转',rows)
    text('未做 18 词重叠筛查的全组点估计见 results/fig-study.json 的 unfiltered 字段。此次测试不包括对所指图的视觉判断。')

def quarters():
    text('## 12　以 30 词为定位单位的正文实验')
    text('每个目标读取包围它的 120 词窗口。single 只看所属窗，adjacent 给所属窗双倍权重，两侧各一份。rolling 的同一上下文对四个目标分别贡献 1、3、3、1 份权重。文末不足 120 词和没有合格对照的段落不作目标。历史组为单独的 2022 年原稿。剔除重叠之前和之后共用一组已冻结的校准阈值。')
    report=read('quarter-comparison')
    fixed=read('quarter-frozen')
    rows=[]
    for group in ['unfiltered','screened']:
        for part,z in report[group]['counts'].items():
            rows.append([group+' · '+part,z['articles'],z['small'],z['clipped'],z['eligible'],z['mixed'],z['original'],z['modified'],z['inputs'],
                         z['windows'],z['compared'],z['body'],pc(z['compared']/z['body']),pc(1-z['eligible']/z['articles'])])
    table('筛查与组别|篇|少于五窗|有截断|可比较|含混写|可取原稿窗|可取改写窗|评分输入|目标的整窗数|目标词|参考正文词|覆盖|跳过篇比',rows)
    rows=[];detail=[];changes=[];labels=[]
    for group in ['unfiltered','screened']:
        for m,by in report[group]['metrics'].items():
            for v,item in by.items():
                for p in ['p05','p01']:
                    c=item[p]
                    name=method(m)+' '+v
                    rows.append([group,name,p,fmt(c['cutoff'],6),rate(fixed['calibration'][m][v][p]),rate(c['fpr']),rate(c['tpr']),interval(item['auc']),rate(c['lateFpr'])])
                    for key in ['mixed','boundary','introduction','figure','whole','later']:
                        a=c[key]
                        if not a:continue
                        detail.append([group,key,name,p,a['articles'],rate(a['any']),fmt(a['perK'])]+[interval(a[t]) for t in ('precision','recall','f1','false')])
                        if group=='screened' and key in ['mixed','boundary','introduction','figure']:
                            labels.append([key,name,p,' · '.join(map(str,a['words'])),' · '.join(map(str,a['flagged']))]+[interval(a[t]) for t in ('paraphrase','summary','synonym','strictPrecision')])
                        if 'change' in a:
                            d=a['change']
                            changes.append([key,method(m),p]+[interval(d[t]) for t in ('precision','recall','f1','false')]+[fmt(d.get('adjustedLower'),5)])
    text('原稿与改写分别每篇取至多一个纯窗内的目标，周围可以混有异类。按篇重采样 1,000 次计算 AUC 区间。')
    table('筛查|方法|预算|阈值|校准原稿|测试原稿|测试改写|AUC|历史原稿',rows)
    text('以下使用范围内的所有目标。每千原稿词报警数只统计完全处于原稿的 30 词目标。原稿误标率则按所有被标出的原稿词计，包含边界中的原稿词。篇报警为至少有一个目标被标出，受长度影响。含混写的文章按原始全文标签划定。boundary 要求该 120 词内同时有原稿和改写。引言与图段使用程序角色，允许与边界组交叠。')
    text('预设的 introduction 子集没有解析到可用目标，24 个切分、设置与方法组合均为空。不得将其解读为零误报或零检出，更不能据此证明引言定位改善。')
    table('筛查|范围|方法|预算|篇|篇报警|每千原稿词报警|精确率|召回率|F1|原稿误标率',detail)
    text('词数顺序为原稿、同义替换、释义、概述。主评价排除同义替换，严格精确率把高亮中的同义替换也计入分母。')
    table('范围|方法|预算|全部词数|标记词数|释义召回|概述召回|同义标记率|严格精确率',labels)
    text('同篇差值为 rolling 减去对照。正文措辞对照是 single，Desklib 对照是 adjacent。区间按文章整体重采样 2,400 次。校正后下界取 1.25% 分位，主要判据只看 5% 档下 mixed 的校正下界。误标率差为正表示标出更多原稿词。')
    table('范围|方法|预算|精确率差|召回率差|F1 差|原稿误标率差|F1 校正下界',changes)
    table('方法|满足完整要求|未通过项',[[method(m),'是' if g['ready'] else '否',', '.join(k for k,v in g['requirements'].items() if not v) or '—'] for m,g in report['gate'].items()])

def matched():
    text('## 13　同题研究材料起草的摘要、引言和读图段落')
    text('40 篇公开论文、120 段由同一主会话新写的英文。材料及授权见[原文索引](MATCHED-SOURCES.md)，窗口和阈值见[协议](PROTOCOL.md)。原稿由早年发表时间代替来源标签。新稿与目标或已见材料无连续 12 词命中，故该项筛查前后完全相同。严格行再排除两篇原稿和所给材料有此重合者。')
    v=read('matched-evaluation')
    assert v['noCopy']==v['all']
    names={'base':'离线对照','phrase':'加措辞','desklib':'Desklib','luca':'Lukkinen'}
    rows=[];loss=[];cover=[];trios=[];deltas=[]
    for mode,tag in [('all','全部'),('strict','严格')]:
        for path,title in [('equal','前 120 词'),('app','应用同角色首窗')]:
            subset=v[mode][path]
            for role,r in subset['roles'].items():
                group=tag+' · '+title+' · '+role
                for o,run in r['coverage'].items():
                    cover.append([group,o,run['inputs'],run['words'],run['min'],run['median'],run['max'],
                                  run['alignedWords'],run.get('transferred','—'),run.get('product',{}).get('checked','—'),
                                  sum(run['clipped'].values()),r['compared'],r['skipped']])
                for p in ('p05','p01'):
                    q=r['errors'][p]
                    loss.append([group,p,rate(q['allMiss']),rate(q['anyFP']),rate(q['allFP'])])
                    for name,item in r['methods'].items():
                        a=item[p]
                        rows.append([group,method(name),p,fmt(a['cutoff'],5),*metric(a),interval(item['auc']),interval(a['gap'])])
                        if 'tprDifference' in a and mode=='all':
                            deltas.append([group,method(name),p,interval(item['aucDifference']),interval(a['fprDifference']),interval(a['tprDifference'])])
            for case,a in subset['joint'].items():
                for p in ('p05','p01'):
                    for name,r in a[p].items():
                        trios.append([tag,title,case,names[name],p,a['compared'],a['skipped'],rate(r['fpr']),rate(r['tpr'])])
    text('适用词是该侧本身有全部分数的首窗用词。可比较对数还需另一侧合格。应用已对照词为同一输入中全部可用研究窗口的词数，包含借用相邻长度参考的段落。首窗借长是使用附近长度参考的次数。')
    table('筛查 · 输入 · 角色|来源|篇|总词|最短|中位|最长|适用词|首窗借长|应用已对照词|截断|可比较对|跳过对',cover)
    text('两侧相同文章、同一方法的检出差为新稿报警率减原稿报警率，AUC 与差值区间为按论文整体重采样 5,000 次。')
    table('组|方法|预算|阈值|原稿报警|新稿报警|原稿每千词误报|AUC|同题检出差',rows)
    table('组|预算|四法都漏的新稿|任一方法误报的原稿|四法均报的原稿',loss)
    text('相对同组离线对照，差值为该方法减去摘要排名或正文对照。均为配对区间，探索性对照未作多重检验校正。')
    table('组|方法|预算|AUC 差|原稿报警差|新稿检出差',deltas)
    text('同篇至少一项报警，body 为引言与图段，three 再要求摘要。加措辞指各角色对应的不同措辞统计。三个角色均有正文不等于检测过一篇完整论文，联合提示不改变主界面窗口分数。')
    table('筛查|入口|角色组合|方法|预算|共同论文|跳过|原稿至少一次|新稿至少一次',trios)
    text('图段补测使用每个首窗实际匹配的参考，包括短窗及一个通用短窗。短窗会把措辞开关回退至正文对照。不同量纲没有合并计算 AUC。')
    full=read('matched-app')
    table('原稿窗|方法|预算|原稿报警|新稿检出|原稿每千词误报',
          [[kind,names[name],p,*metric(q)] for kind in ('all','short','body') for p in ('p05','p01') for name,q in full[kind][p].items()])

def conpara():
    text('## 14　新增 ConPara 的共同原稿校准试验')
    text('早期原稿分开按角色校准所有方法，表中离线对照和加措辞在摘要对应 rank 和 combined，在正文对应 contrast 和 edits。Lukkinen 与 Desklib 也使用本实验的阈值。只为本次等预算比较，应用中的 Physics 设置见上一节。ConPara 默认阈值为档案内的分类边界，只作独立测试。')
    obj=read('conpara-comparison')
    labels={'base':'离线对照','phrase':'加措辞','conpara':'ConPara','preserved':'ConPara 保留字符','published':'ConPara 默认'}
    def name(m):return labels.get(m,method(m))
    rows=[];diffs=[];gains=[]
    for h,z in read('conpara-thresholds')['settings'].items():
        for k,v in z.items():
            rows.append([h,name(k),fmt(v['p05'],6),rate(v['rates']['p05']),fmt(v['p01'],6),rate(v['rates']['p01'])])
    table('参考|方法|5% 阈值|校准原稿|1% 阈值|校准原稿',rows)
    rows=[]
    text('later 只有 2022 年原稿。intro 和 quant-ph 为 IDMGSP 对应段落。matched 用等长截段，whole 用完整摘要，其余为 GEN。')
    table('任务|论文|原稿|变体|可配|无截断|筛查后',[[k,*[r['sample'][i] for i in ('papers','original','variants','aligned','withoutClips','clean')]] for k,r in obj['panels'].items()])
    for group,z in obj['panels'].items():
        for m,item in z['methods'].items():
            for p in ('p05','p01','fixed'):
                if p not in item:continue
                a=item[p]
                rows.append([group,name(m),p,*metric(a),interval(item.get('auc')),interval(a.get('gap'))])
        for p,v in z['difference'].items():
            for k in ['desklib','luca','preserved']:
                pt=v[k]
                diffs.append([group,p,name(k),interval(pt['fpDelta']),interval(pt['tpDelta']),pt['originalFlips'],pt['generatedFlips']])
            for arm in ('original','generated'):
                if arm not in v:continue
                pt=v[arm]
                gains.append([group,p,arm,pt['oldAny'],pt['extra'],pt['none']])
    table('任务|方法|设置|原稿报警|变体检出|每千词误报|AUC|变体减原稿报警差',rows)
    text('以下差值为 ConPara 标准预处理减相同任务下列出的对照。按篇重采样 1,500 次，AUC 另按篇重采样 1,200 次。没有变体时不计算变体差。')
    table('任务|预算|对照|原稿报警差|变体检出差|原稿判定不同|变体判定不同',diffs)
    text('将同一阈值预算下四种既有方法都遗漏的输入单列，观察 ConPara 是否额外报出。这是报警重合度检查，同时衡量新增误报。产品没有采用取并集的判定。')
    table('任务|预算|输入|既有四法至少一种报出|ConPara 额外报出|仍未报出',gains)
    rows=[]
    for group,z in obj['summary'].items():
        for kind,m in z['changes'].items():
            rows.append([group,kind,m['n'],m['flips'],*[fmt(v) for v in m['distance']]])
    text('比较 ConPara 标准预处理与只合并空白，按输入哈希去重。希腊字母组可以同时含其他发生变化的字符。判定翻转以档案默认阈值为准。')
    table('切分|组|输入|判定翻转|绝对分差中位数|95 分位|最大',rows)

def snap():
    screen=read('snap-screen')
    cuts=read('snap-frozen')
    ref=read('snap-reference')
    results=read('snap-results')
    text('## 15　外部正文与数学证明')
    text('只用 [SnapJudge 固定数据](https://huggingface.co/datasets/Benson555/SnapJudge/tree/4312515aabf0cea5abf3e89a3f2625e458a9d9b7) 的两种文字形式。论文 ID 缺失和表格均先计数，再排除。多条是指同一篇、同一形式、语域和标签组合有多个段落可选，按哈希只取一例。以下每个数据列的长度处理独立，不跨表相加。')
    table('原始文件|行数|缺论文号|表格|多条组合|实际抽取',
          [[key,*[s[k] for k in ('rows','missingIds','tables','multiple','retained')]] for key,s in screen['byFile'].items()])
    text('排除原因可能重叠。旧编号仅能检查可还原的那部分。前序查重包括 '+str(screen['history'])+' 条历史记录。测试还与全部已抽取的验证候选作 18 词比对。')
    table('分区|抽取论文|旧文字|验证重复|旧编号|保留论文|抽取段|保留段|所有抽取的不同评分输入',
          [[k,z['papers'],*[z['excluded'][i] for i in ('earlier','within','exact')],z['cleanPapers'],z['selected'],z['clean'],z['inputs']] for k,z in screen['split'].items()])
    text('每行按选定的测试论文计，0 为原稿，1 为润色，2 为生成。先查重，后看长度、英文比例和任一组件的输入截断。')
    rows=[]
    for key,item in results['panels'].items():
        for label,c in item['eligibility'].items():
            rows.append([key,label,*[c[k] for k in ('selected','excluded','short','language','desklib','luca','clipped','eligible')],
                         pc(1-c['eligible']/c['selected']) if c['selected'] else '—'])
    table('形式 / 语域 / 词|标签|抽取|排重|过短|语言|Desklib 截断|Lukkinen 截断|任一截断|可用|全部跳过率',rows)
    rows=[]
    for key,z in cuts.items():
        for m,cut in z['cuts'].items():
            r=ref[key.split('/')[-1]]['archive'][m]
            rows.append([key,method(m),z['n'],fmt(cut['p05'],6),fmt(cut['p01'],6),fmt(r['p05'],6),fmt(r['p01'],6)])
    table('形式 / 语域 / 词|方法|验证原稿|同域 5%|同域 1%|既有归档 5%|既有归档 1%',rows)
    text('**主分析与迁移。** 生成稿按同一篇配对，不能保证段落完全对应。润色正负两组来自互不重复的论文，报告非配对比较。`local` 用本档案 validation 的相应参考，`archive` 用另一批既有普通正文校准。两套都在评分前冻结。AUC 重采样 1,000 次。无同域可用阈值的组只列覆盖。')
    main=[];aux=[];change=[];origins=[];availability=[]
    for key,item in results['panels'].items():
        for branch in ('screened','unique','originalSelection'):
            for task,z in item[branch].items():
                c=z['counts']
                availability.append([key,task,branch,*c['before'],*c['used'],*[pc(1-b/a) if a else '—' for a,b in zip(c['before'],c['used'])]])
                for m,t in z.get('methods',{}).items():
                    if branch!='screened':
                        aux.append([key,task,branch,method(m),*metric(t['local-p05']),interval(t['auc'])])
                        continue
                    for setting in ('local-p05','local-p01','archive-p05','archive-p01'):
                        h=t[setting]
                        main.append([key,task,method(m),setting,*metric(h),interval(t['auc']),h.get('onlyOriginal','—'),h.get('onlyGenerated','—')])
                if branch=='screened':
                    for setting,v in z.get('changes',{}).items():
                        a,b=v['fpr'],v['tpr']
                        change.append([key,task,setting,interval(a),interval(b),interval([b[0],*b[3:]]),v['gained'],v['lost']])
                    for author,records in z.get('origins',{}).items():
                        for m,h in records.items():
                            origins.append([key,task,author,method(m),rate(h.get('fpr')),rate(h['tpr'])])
    text('`screened` 为筛查后的主组。`unique` 另要求相应标签只有一个候选。`originalSelection` 是未作旧样本排除的对照。这里的组内跳过率从各组可进入该任务的原稿和变体数量算起，生成任务可用要求同篇两侧均通过。')
    table('组别|任务|筛查|候选负|候选正|使用负|使用正|组内负跳过|组内正跳过',availability)
    table('组别|任务|方法|设置|原稿报警|变体检出|每千词误报|AUC|仅原稿报|仅生成报',main)
    text('`cross` 减原离线方法，60 词对照为 contrast，120 词对照为 edits。按论文对每侧重采样 '+str(results['draws'])+' 次。检出差另列 98.75% 区间。新增与失去只计变体。')
    table('组别|任务|设置|原稿报警差|检出差|检出差与 98.75% 区间|新增|失去',change)
    text('**替代分母。** 同域 5% 预算不变。即便结果较好，也不会用这里的子组替代主检验。')
    table('组别|任务|筛查|方法|原稿报警|变体检出|每千词误报|AUC',aux)
    text('**物理主题原稿检查。** 使用较晚的 2022 年原稿和可部署的角色门限。差为 cross 减原离线对照。')
    rows=[]
    for key,item in results['physics'].items():
        n='120' if key.endswith('120') else '60'
        for p,z in item.items():
            for m,s in z.items():
                if m=='change':continue
                cut=ref[n]['physics'][key[:-len(n)]][m][p]
                rows.append([key,p,method(m),fmt(cut,6),rate(s),interval(z['change']) if m=='cross' else '—'])
    table('角色|预算|方法|门限|较晚原稿报警|报警差',rows)
    rows=[]
    for n,verdict in results['gate'].items():
        for task,g in verdict.get('perTask',{}).items():
            rows.append([n,task,*['通过' if g[k] else '未通过' for k in ('enough','primaryGain','noLargeLoss','controlledFP','archivedGain')],
                         '通过' if verdict['requirements']['physics'] else '未通过','通过' if verdict['ready'] else '未通过'])
    text('**事先设定的准入条件。** 主增益和归档增益须同时在至少一个任务成立，另一项限制退步。其他要求必须同时满足。详见[协议](PROTOCOL.md)。')
    if rows:table('词|任务|样本数|主增益|退步限制|误报条件|归档方向及误报|物理原稿|该长度整体',rows)
    rows=[]
    for key,labels in results['formatting'].items():
        for label,z in labels.items():
            if not z['pairs']:
                rows.append([key,label,0,*['—']*10])
                continue
            for scheme,scores in z['settings'].items():
                for m,s in scores.items():
                    rows.append([key,label,z['pairs'],z['layout'].get('real_page',0),fmt(z['medianDice']),scheme,method(m),
                                 rate(s['latex']),rate(s['text']),rate(s['flips']),s['gain'],s['loss'],interval(s['difference'])])
    text('**同篇相近段落的格式敏感性。** 仅一对一、相同来源、三词组 Dice 相似度至少 0.5 的窗口。same 用同一个归档点，separate 用两种格式各自的验证集点，均为 5%。对比提取文本减源码。即使重合很多，也可能存在文字或边界差别。')
    table('语域与词数|标签|配对数|原页提取|Dice 中位|设置|方法|LaTeX 报警|提取文本报警|翻转|新增|失去|差',rows)
    text('**上游来源分组。** 以下名称只对应已保存的数据标签。未运行这些生成器。同域 5% 主组，润色没有配对负例。小组的不确定性很大。')
    table('组别|任务|上游来源|方法|对应原稿报警|变体检出',origins)

def supplement():
    text('## 16　120 词修订用词信号在既有样本上的代价')
    text('本节复用前面已经查看过的论文，衡量上线后的实际取舍。没有用这些结果调整 cross 阈值，不能算第二次盲测。只保留刚好 120 词的可比窗口。原稿与释义来自同篇文章时并不保证逐句对应。')
    d=read('cross-results')
    q=[];s=[]
    for m,record in d['article']['methods'].items():
        for p in ('p05','p01'):
            v=record[p];loc=v['mixed']
            q.append([method(m),p,fmt(v['cutoff'],6),rate(v['fp']),rate(v['tp']),interval(record['auc']),
                      *[interval(loc[k]) for k in ('precision','strictPrecision','recall','f1')]])
            s.append([method(m),p,*[interval(loc[k]) for k in ('originalFP','synonym','paraphrase','summary','boundaryFP','boundaryRecall')],
                      fmt(loc['counts']['falseWindowsPerK'])])
    text('**DAGPap24。** 原稿与主正例率按每篇至多一个对应纯窗计算。定位在 1,200 篇混写文章内按词计算。严格精确率将同义词替换计入分母。边界列只看同时包含不同来源的窗口内的相应词。')
    table('方法|目标|通用门限|原稿报警|主正例检出|AUC|精确率|严格精确率|召回率|F1',q)
    table('方法|目标|原稿词报警|同义替换|释义|归纳|边界误报|边界召回|每千原稿词误报窗',s)
    cases=[('transfer/'+k+'/'+r,v[r]) for k,v in d['transfer'].items() for r in ('introduction','conclusion')]
    cases.extend((k+'/'+n,v) for k in ('earlier','notes','figure') for n,v in d[k].items())
    for mode in ('physics','general'):
        text('**'+('物理角色门限' if mode=='physics' else '通用门限')+'。** earlier 为此前的章节、原稿和修订样本。notes 为本次主会话依据笔记和图另写的对照。figure 为同篇不同段落中提及图的样本及其排版对照。每千词列按被测原稿窗的总词数计算。')
        rows=[]
        for key,item in cases:
            for m,record in item['methods'].items():
                for p in ('p05','p01'):
                    z=record[mode+'-'+p]
                    rows.append([key,method(m),p,fmt(z['cutoff'],6),*metric(z),interval(record.get('auc'))])
        table('样本|方法|目标|门限|原稿报警|变体检出|每千词误报|AUC',rows)

if __name__=='__main__':
    intro();editing();grouped();mixed();evidence();temporal();mentions();quarters();matched();conpara();snap();supplement()
    target=HERE/'TABLES.md'
    result='\n'.join(buf).rstrip()+'\n'
    if '--check' in sys.argv:assert target.read_text(encoding='utf8')==result
    else:target.write_bytes(result.encode('utf8'))
    print(target.name,len(buf),'lines')
