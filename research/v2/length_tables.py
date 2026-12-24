"""Generate the complete table for the two explicitly separate notes-transfer analyses."""
import argparse
from pathlib import Path
import json
from length_eval import evaluate, RESULT
from notes_transfer import RESULT as NOTES
from notes_secondary import OUT as LIGHT
HERE=Path(__file__).resolve().parent
OUT=HERE/'NOTES-TRANSFER.md'
NAMES=dict(note='笔记相似性',rank='档案排名',combined='排名加措辞',amount='改动比例',
           half='两稿词表',final='仅末稿词表',luca='Lukkinen',desklib='Desklib')
SIDES=dict(light='轻改',rewrite='重写',original='自然修订',draft='变体',initial='初稿')
B=['p05','p01']
CHANNELS=['rank','combined','note']
SIX=['half','final','combined','amount','desklib','luca']

def fraction(x):
    if x is None:return '无分母'
    return f'{x[0]}/{x[1]}'
def rate(x):
    return f'{x[0]}/{x[1]} · {x[2]*100:.2f} [{x[3]*100:.2f}, {x[4]*100:.2f}]' if x else '无分母'
def ci(x):
    return f'{x[0]:.3f} [{x[1]:.3f}, {x[2]:.3f}]'
def pp(x):
    return f'{100*x[0]:+.2f} [{100*x[1]:+.2f}, {100*x[2]:+.2f}]'.replace('-','−')

def report():
    assert RESULT.read_bytes()==evaluate()
    older=json.loads(NOTES.read_bytes())
    short=json.loads(LIGHT.read_bytes())['results']
    z=json.loads(RESULT.read_bytes())
    panels=older['panels']
    fail=panels['quantum']
    assert fail['n']==0 and fail['skipped']==60
    notes=z['notes']
    main=notes['all']
    available=main['n']
    out=[]
    put=out.append
    def line(*items):
        put('| '+' | '.join(str(x) for x in items)+' |')
    def headings(*titles):
        line(*titles)
        line('---',*(['---:']*(len(titles)-1)))
    put('# 读过笔记起草、轻改和重写，分别能发现多少')
    put('')
    put('[实测总览](REPORT.md) · [分析预案](PROTOCOL.md) · [写作记录](length-plan.md) · [复算命令](REPRODUCE.md) · [应用入口](../../docs/USAGE.md)')
    put('')
    put('**使用建议**　已经知道某份摘要由笔记扩写时，可以用 Physics 的 **Compare with drafts from notes** 找出与本次起草习惯相似的语法词组合。它对本会话完成的整段重写有反应，轻改和历史语法修订却很难区分。看不到此读数时先核对篇幅、章节和完整性。')
    put('')
    put('本次主会话既参与写作也参与开发。没有对作者身份、其他模型或真实投稿过程做盲评。以下均为原有程序的读数，保留原参考线。实际原稿报警率可能高于或低于设定的 5% 和 1%。每行的计数以稿件为单位，每个配对组内每篇论文只算一次。各组来自不同实验，不可相加。')
    put('')
    put('## 先保留失败的比较')
    put('')
    put('在此前锁定的 60 篇量子论文中，要求自然修订、轻改和重写都能使用笔记对照时，一篇也不符合要求。重写仅 88–117 词，中位 99 词。该功能只接受 120–260 词的完整摘要。**这次没有得到重写检出率。** 第 29 节两稿词表可以使用更短的摘要，因此有 58 篇可比较。')
    put('')
    headings('第 46 节 · 原 60 篇','笔记功能可用','5% 档报警 / 可用','1% 档报警 / 可用')
    for name in ('original','light','rewrite'):
        data=fail['population'][name]
        line(SIDES[name],f"{data['eligible']}/{data['offered']}",*(fraction(data['hits'][b]) for b in B))
    put('')
    put('事后只要求自然修订与轻改可比，剩下 34 对。5% 档笔记对照各报 5 篇，轻改 AUC 为 '+ci(short['joint']['light']['auc']['note'])+'。在初稿与自然修订都可评分的 '+str(panels['versions']['n'])+' 篇中，初稿与自然修订分别报 7 和 8 篇。单独检查全部 115 篇自然修订，可用 94 篇，其中报警 9 篇。')
    put('')
    put('## 另一次写作测试')
    put('')
    put('第 47 节使用第 61 至 115 篇，每篇另作轻改和结构重写。这些论文的自然修订曾作为负对照。开发会话读第一版完成两个版本，所有 110 份新稿在评分前统一锁定。在此前生成的稿件以外单列这组结果。新稿比第一组长，任务、题目也变了，不能把两组之间的差异归因于长度。')
    put('')
    headings('稿件','有效词范围','中位词数','可用 / 总数','5% 档报警 / 可用','1% 档报警 / 可用')
    for arm in ('initial','original','light','rewrite'):
        size=z['length'][arm]
        if arm=='initial':
            line('初稿',str(size['min'])+'–'+str(size['max']),int(size['median']),'只作版本基准','—','—')
            continue
        data=main['population'][arm]
        line(SIDES[arm],str(size['min'])+'–'+str(size['max']),int(size['median']),
             f"{data['eligible']}/{data['offered']}",*(fraction(data['hits'][b]) for b in B))
    put('')
    put('### 笔记对照和两种主检测读数')
    put('')
    put(f'逐篇取三种稿件都具有同一完整可评文字的交集，共 {available}/55 篇，跳过 {main["skipped"]} 篇。每格为越线分子/分母、率与 Wilson 95% 区间，率以百分数表示。原稿千词数指自然修订摘要的每千词报警次数。')
    put('')
    headings('方法与校准档','自然修订','轻改','重写','原稿每千词')
    for b in B:
        for m in CHANNELS:
            data=[main['joint'][arm][b][m] for arm in ('original','light','rewrite')]
            line(NAMES[m]+(' 5%' if b=='p05' else ' 1%'),*(rate(x['rate']) for x in data),f"{data[0]['perK']:.3f}")
    put('')
    put('AUC 用自然修订作参考，0.5 对应无方向性的排序。AUC 与下表的差值使用按论文重采样 2,000 次的 95% 分位区间。区间未经多重比较校正，没有计入生成器分布、校准材料或专业方向的变化。')
    put('')
    headings('排序','轻改 AUC','重写 AUC')
    for m in CHANNELS:
        line(NAMES[m],*(ci(main['joint'][k]['auc'][m]) for k in ('light','rewrite')))
    put('')
    put('### 同样的报警数可以对应不同的论文')
    put('')
    put('5% 档，笔记相似性减去排名加措辞。差值用百分点。两项都看时，任一触发的计数用于说明重复提示的代价。应用不合并这两项。')
    put('')
    headings('版本','仅笔记','仅排名加措辞','两者都报','任一触发','率差')
    for k in ('original','light','rewrite'):
        d=main['joint'][k]['p05']['combined']
        line(SIDES[k],d['onlyNote'],d['onlyMain'],d['both'],d['onlyNote']+d['onlyMain']+d['both'],pp(d['delta']))
    put('')
    put('两种读数各提示了 3 篇自然修订，涉及 6 篇不同的论文。直接取并集会在 34 篇自然修订中报出 6 篇。两种方法的实际误报相同只发生在这批样本中，差值的区间仍然很宽。')
    put('')
    headings('笔记功能 · 5% 档','符合配对 / 候选','自然修订','重写','重写 AUC')
    for name,key in [('主比较','all'),('仅要求自然修订与重写可比','two'),('两者词数差不超过 10','within10'),
                     ('初稿在 120–260 词 · 三稿','initialIn'),('初稿在范围外 · 三稿','initialOut'),
                     ('初稿在 120–260 词 · 两稿','initialInTwo'),('初稿在范围外 · 两稿','initialOutTwo')]:
        panel=notes[key]
        amount=f"{panel['n']}/{panel['n']+panel['skipped']}"
        if panel['n']==0:
            line(name,amount,'—','—','—')
            continue
        row=panel['joint']
        line(name,amount,*(fraction(row[k]['p05']['note']['rate']) for k in ('original','rewrite')),ci(row['rewrite']['auc']['note']))
    put('')
    put('### 同一信号换到其他组织方式和来源')
    put('')
    put('GEN 沿用第 43 节锁定的原样输入。每组只保留双方均能比较的论文。两列主方法与笔记对照使用完全相同的可比位置。每格依次列原稿和变体的报警数。最后一组重放本主会话此前依笔记起草的摘要，用于核实接口。')
    put('')
    headings('5% 档','可配对 / 候选',*(NAMES[k] for k in CHANNELS),'笔记 AUC')
    for name,k in [('GEN 生成','gen-generated'),('GEN 组织调整','gen-structure_and_organization'),
                   ('GEN 语法和标点','gen-grammar_and_mechanics'),('同题笔记起草','same-session')]:
        row=panels[k]
        def alerts(m):
            return ' / '.join(str(row['joint'][arm]['p05'][m]['rate'][0]) for arm in ('original','draft'))
        line(name,f"{row['n']}/{row['n']+row['skipped']}",*(alerts(m) for m in CHANNELS),ci(row['joint']['draft']['auc']['note']))
    put('')
    put('GEN 的三项结果限制了可外推范围。笔记功能在同题起草组找出 54/60，换到 GEN 的历史生成组只有 83/506，同时原稿报 48/506。个别同题新稿的高检出不能代替跨来源验证。')

    put('')
    put('## 按第 29 节的修订阈值重新比较')
    put('')
    put('两稿法把后稿的用词得分减去一半初稿得分。这里六种读数各自采用第 29 节的修订校准线，其中的排名加措辞和普通 Physics 界面使用不同阈值。适用范围为 80–360 词、初稿和三个版本都可读且没有截断。两款分类器仅在本地返回分类与原始分数。')
    put('')
    for name,key in [('完整比较','revision'),('与笔记主比较的交集','intersection')]:
        row=z[key]
        put('### '+name+' · '+str(row['cohort']['available'])+' 篇')
        put('')
        put('计数依次为自然修订报警、轻改检出、重写检出。AUC 用前述自然修订作对照。')
        put('')
        headings('方法','5% 档','1% 档','轻改 AUC','重写 AUC')
        for method in SIX:
            a,r=[row['comparisons'][k]['methods'][method] for k in ('light','rewrite')]
            def counts(b):
                return ' / '.join(str(x['rate'][0]) for x in (a[b]['old'],a[b]['detected'],r[b]['detected']))
            line(NAMES[method],counts(B[0]),counts(B[1]),*(ci([x['auc'],*x['interval']]) for x in (a,r)))
        put('')
        med='、'.join(f"{row['changes'][k]['quartiles'][1]*100:.2f}%" for k in ('original','light','rewrite'))
        put(f'自然修订、轻改、重写的改动比例中位数依次是 {med}。改动比例只反映文字变化多少。大幅度的作者改稿也会得到高值。')
        put('')
    put('## 可复核范围')
    put('')
    put('第 46 节共 2,854 个去重输入位置，来自 1,172 个分组编号。第 47 节在 55 个原有编号上使用 110 份另行撰写的文本。所有输入与笔记相似性的 240 份开发输入和 2,131 份校准记录复核，未发现已知编号、完整散列或连续 18 个英文字母词匹配。不同数据库的论文标识未必可以互认，字符匹配也不能排除同义复述、未登记重用或模型预训练接触。')
    put('')
    put('### 同一份文字进入两个路径')
    put('')
    put('首次要求原实验与应用输入完全一致时失败。方法记录单独保留 [历史提取](field-windows.cjs) 和 [当前提取](length-field.cjs)。220 个正文输入有 4 个不同，共 5 个标点前空格。逐字符核对后，两个版本均交给两款分类器实测。下表给出当前应用减去历史提取的原始分差及 UTF-16 空格位置，位置从零起算。')
    put('')
    headings('输入编号','历史位置','Desklib 分差','Lukkinen 分差','两档判定翻转')
    for rid,v in z['repeated']['punctuation'].items():
        def drift(m):return f"{v['scores'][m]['difference']:+.5f}"
        flips=sum(int(a!=b) for t in v['scores'].values() for a,b in t['flags'].values())
        line(rid,'，'.join(map(str,v['offsets'])),drift('desklib'),drift('luca'),flips)
    put('')
    put('按第 29 节线，4 处的两档越线判断都没有改变。排序会略变。按应用输入重新计算时，在 55 篇中 Desklib 对重写的 AUC 为 '+f"{z['app']['comparisons']['rewrite']['methods']['desklib']['auc']:.4f}"+'。笔记对照和主检测的比较全部使用当前应用的正文。')
    put('')
    put('### 批次与复跑')
    put('')
    put('另有 110 个初稿和自然修订位置，输入与旧记录逐字相同，批次构成不同。最大分差取两次判别边际差的绝对值。各档只检查这种配置的既定阈值。')
    put('')
    headings('组件','分值变化 / 位置','最大分差','5% 翻转','1% 翻转')
    for k,v in z['repeated']['differentBatches'].items():
        line(NAMES[k],str(v['changed'])+'/110',f"{v['largest']:.6f}",*(len(v['flips'][b]) for b in B))
    put('')
    put('保持输入顺序和批次不变后，在两个独立目录冷启动。两款组件各处理 224 个输入，224 个位置的原始分、边际、截断状态逐项相同，共 448 份对应结果。CUDA，FP16。以下单位为秒，初始化不计入单独评分的时间。')
    put('')
    headings('组件','第一次初始化','第一次评分','第二次初始化','第二次评分','截断')
    for k in ('desklib','luca'):
        x,y=(json.loads((HERE/('length-'+suffix+'.json')).read_bytes())['records'][k] for suffix in ('runtime','repeat'))
        line(NAMES[k],*(f'{f:.3f}' for row in (x,y) for f in (row['initializations'][0],row['totalSeconds'])),x['clipped']+y['clipped'])
    put('')
    put('### 文件位置')
    put('')
    put('- 第 46 节的[输入读数](notes-transfer.jsonl.gz)、[分组](notes-results.json)、[轻改补充](notes-light-only.json)和[入口代码](notes-transfer.cjs)。')
    put('- 第 47 节的[原始编号与版本](quantum-revisions/inputs.json)、[英文修改](length-drafts.jsonl)、[封存记录](length-lock.json)、[输入位置与判定](length-inputs.jsonl.gz)、[独立分类记录](length-scores.jsonl.gz)及[配对统计和区间](length-results.json)。')
    put('- 第 47 节中 `notes.all` 是笔记对照主比较，`revision` 是旧修订参考线，`intersection` 是两者共同样本，`app` 保留应用版文字的敏感性复算。`repeated` 给出逐项分差。`papers` 可回到原始编号。')
    return ('\n'.join(out)+'\n').encode('utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__:p.error('Assertions required.')
    doc=report()
    if a.record:
        with OUT.open('xb') as f:f.write(doc)
    assert OUT.read_bytes()==doc
    print('Checked two studies and all follow-up comparison tables.')
