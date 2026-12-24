"""Generate the measurement supplement. All decisions come from locked data."""
import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / 'FOLLOWUP.md'
ROLES = ('abstract', 'introduction', 'figure')
LABEL = dict(abstract='摘要', introduction='引言', figure='图解读',
             introduction60='短引言', figure60='短图段', rank='连续排名', combined='摘要组合',
             shift='摘要修订', contrast='正文对照', edits='正文对照加措辞', cross='修订用词',
             desklib='Desklib', luca='Lukkinen', note='起草相似性')
PHASE = {'early':'早期校准', 'later':'较晚发表', 'extra':'光学与器件'}
BUDGET = {'p05':'5%', 'p01':'1%'}
KEY = {'common':'共同校准', 'physics':'Physics'}
MAIN = {r:'app' if r=='abstract' else 'equal' for r in ROLES}

def load(name):
    return json.loads((ROOT / (name+'.json')).read_bytes())

def point(x):
    return f'{x[0]}/{x[1]}'

def interval(x):
    return f'{point(x)} · {100*x[2]:.2f}% [{100*x[3]:.2f}, {100*x[4]:.2f}]'

def auc(x):
    return f'{x[0]:.4f}' + (f' [{x[1]:.4f}, {x[2]:.4f}]' if len(x)==3 else '')

def diff(x,ci):
    l,u = x[ci]
    return f'{100*x["value"]:+.2f} [{100*l:+.2f}, {100*u:+.2f}]'

def table(out,header,rows):
    def row(cols):
        assert len(cols)==len(header), cols
        out.append('| '+' | '.join(map(str,cols))+' |')
    out.append('')
    row(header)
    row(['---']*len(header))
    for x in rows:
        row(x)
    out.append('')

def pairs(out,z):
    out.extend(['## 1. 预先约定的同题比较','',
        '比较时两侧使用相同的可评估论文。主比较为整摘要、前 120 个可用引言词、前 120 个可用图段词。'
        '共同校准的各方法各自按同一批较早原稿取分位点。Physics 指应用的既有分位点。'
        '起草相似性只设共同校准点。它在图段上未通过准入。'])
    rows=[]
    for role in ROLES:
        for path in (MAIN[role], 'equal' if role=='abstract' else 'app'):
            f=z['comparisons'][role][path]
            title=LABEL[role]+(' · 主' if path==MAIN[role] else ' · 补充')
            assert f['possible']==f['unavailable']+f['assessed']['n']
            rows.append([title,'应用原窗' if path=='app' else '等长前缀',f['possible'],
                         f['assessed']['n'],f['unavailable'],f'{100*f["unavailable"]/f["possible"]:.2f}%'])
    table(out,['对照','取样','原始对数','可评估','跳过','跳过率'],rows)
    out.append('补充分析中的摘要前缀沿用全摘要标尺。图段原窗有 15 对角色或参考长度未匹配。空缺不算阴性。阈值显示六位有效数字，完整值在[主对照](measurement/analysis.json)内。')
    for main in (True,False):
        out.extend(['','### '+('主比较' if main else '长度和应用切窗的敏感性')])
        for b,goal in BUDGET.items():
            out.extend(['',f'#### 校准目标 {goal}'])
            data=[]
            for r in ROLES:
                p=MAIN[r] if main else 'equal' if r=='abstract' else 'app'
                for scale in KEY:
                    for k,m in z['comparisons'][r][p]['assessed']['methods'].items():
                        stat=m.get(scale+'-'+b)
                        if not stat:
                            continue
                        data.append([LABEL[r],KEY[scale],LABEL[k],f'{stat["cut"]:.6g}',
                                     interval(stat['fpr']),interval(stat['tpr']),f'{stat["fpK"]:.3f}',auc(m['auc'])])
            table(out,['角色','标尺','方法','阈值','原稿报警','新稿检出','误报窗/千词','AUC'],data)
    out.extend(['## 2. 起草相似性的去留','',
        '比较对象为相同预算下的连续排名或正文对照。变化单位为百分点，按论文重采样 10,000 次。'
        '98.33% 区间对应三项预设主比较。准入只按照 5% 预算的原协议执行。'])
    changes=[]
    by_group=[]
    for r in ROLES:
        f=z['comparisons'][r][MAIN[r]]
        for b,goal in BUDGET.items():
            m=f['assessed']['methods']['note']['common-'+b]['difference']
            changes.append([LABEL[r],goal,m['gained'],m['lost'],diff(m,'ci95'),diff(m,'ci9833'),
                            ('通过' if z['gate'][r]['ready'] else '失败 · 同题原稿超限') if b=='p05' else '仅复核'])
        for k in ('optics','devices','specialist journal','interdisciplinary physics','concise experimental report',
                  'noOverlap','noSourceIssue','bothExclusions'):
            m=f[k]['methods']['note']
            by_group.append([LABEL[r],k,auc(m['auc']),*[point(m['common-'+b][j]) for b in BUDGET for j in ('fpr','tpr')]])
    table(out,['角色','预算','多检','少检','变化与 95% 区间','变化与 98.33% 区间','结论'],changes)
    out.append('以下分层可重叠。noOverlap 排除新稿与所给材料或原稿共享连续 12 词的论文（本次为零）。9 篇材料与原稿自身重合，仍计入，noSourceIssue 排除事先记录的四件材料疑点。两项都排除列为 bothExclusions。未按结果重选样本。')
    table(out,['角色','分层','AUC','5% 原稿','5% 新稿','1% 原稿','1% 新稿'],by_group)

def controls(out,z,scope):
    out.extend(['## 3. 哪些原稿进入了分母','',
        '从 1,400 个固定编号得到 1,325 篇可用论文。64 篇题名不符、5 篇许可证不符、4 篇撤稿、1 篇来源不可用、1 篇 DOI 不符。'
        '先看章节是否存在所需窗口，再看长度及检测组件是否截断。移除 60 篇同题起草及 8 篇已知重用论文中符合各项标准的部分。'
        '同一篇在不同篇幅或章节中可重复出现。'])
    rows=[]
    for role,s in z['extra']['groups'].items():
        n=s['independent']['n']
        assert n+s['missing']+s['outsideLength']+s['clipped']+s['excludedOverlap']==z['extra']['available']
        rows.append([LABEL[role],s['missing'],s['outsideLength'],s['clipped'],s['excludedOverlap'],n,
                     f'{100*(1-n/z["extra"]["available"]):.2f}%',s['independent']['words']])
    table(out,['角色','无窗口','长度不符','再因截断排除','同题或重复','纳入','累计未纳入','原稿词数'],rows)
    out.append('摘要的主协议范围是 80–360 词。下表按早期校准、较晚发表、新增材料及其两个子组分别列出原稿报警和每千词报警。若两组不是同批论文，请勿相减解释为因果效应。')
    for r,s in z['extra']['groups'].items():
        out.extend(['',f'### {LABEL[r]}'])
        rows=[]
        groups={PHASE[k]:v for k,v in z['controls'].get(r,{}).items()}
        groups.update({'光学与器件':s['independent'],'其中光学':s['optics'],'其中器件':s['devices']})
        for label,f in groups.items():
            for k,m in f['methods'].items():
                for scale in KEY:
                    if scale+'-p05' not in m:
                        continue
                    data=[]
                    for b in BUDGET:
                        u=m[scale+'-'+b]
                        data.extend([interval(u['fpr']),f'{u["fpK"]:.3f}'])
                    rows.append([label,KEY[scale],LABEL[k],*data])
        table(out,['来源','标尺','方法','5% 报警','每千词','1% 报警','每千词'],rows)
    out.extend(['## 4. 实际可用长度和同时检查的代价','',
        '以下为发布前的追加核对。起草相似性的应用入口只接受 120–260 词摘要。长度分层仍沿用原校准点。'
        '两节联合统计只取摘要和引言均可用的论文，计算至少一次或两次同时报警。它们不参与定阈值或主判定。'])
    lengths=[]
    joint=[]
    for phase,x in scope['length']['groups'].items():
        for name,f in x['abstract'].items():
            m=f['methods']['note']
            lengths.append([PHASE[phase],name,f['words'],*[j for b in BUDGET
                  for j in (interval(m['common-'+b]['fpr']),f'{m["common-"+b]["fpK"]:.3f}')]])
    for phase,x in {**{k:v['joint'] for k,v in scope['length']['groups'].items()},**scope['length']['pairs']}.items():
        for b,goal in BUDGET.items():
            label=PHASE.get(phase,'同题原稿' if phase=='original' else '同题新稿')
            joint.append([label,goal,*[interval(x[b][k]) for k in ['abstract','introduction','both','either']]])
    out.append('all 为 80–360 词，eligible 为 120–260 词，outside 为余下两端。optics 和 devices 是 eligible 的两个子集。')
    table(out,['来源','摘要长度','词数','5% 报警','每千词','1% 报警','每千词'],lengths)
    table(out,['来源','预算','摘要','引言','同时','至少一次'],joint)

def transfer(out,scope):
    data=load('measurement/transfer-analysis')
    out.extend(['## 5. 来源迁移','',
        '独立于 60 对的公开语料压力测试。只用普通正文首 120 词，标签取自上游 SnapJudge。'
        '生成两侧按文章配对，润色分开两组文章。用该语料的验证部分另行设点，AUC 按篇重采样 1,000 次。'
        '引言方向和图段方向都只作迁移诊断。普通正文不一定含有引言或图。'])
    names={'contrast':'正文对照','cross':'修订用词','figure':'起草 · 图段方向','introduction':'起草 · 引言方向'}
    for b,goal in BUDGET.items():
        out.extend(['',f'### 验证原稿预算 {goal}'])
        rows=[]
        for key,s in scope['transfer'].items():
            form,task=key.split('/')
            prev=data['panels'][form]
            for method,m in s['methods'].items():
                old=prev['tasks'][task]['methods'][method]
                v=m[b]
                assert old['validation'][b]['tpr']==v['tpr']
                rows.append([key,names[method],f'{prev["cuts"][method][b]:.6g}',
                             point(old['validation'][b]['fpr']),interval(v['fpr']),interval(v['tpr']),auc(m['auc'])])
        table(out,['格式与任务','方法','阈值','先筛词数的原稿','先分论文的原稿','正例','先分论文的 AUC'],rows)
    out.append('润色任务先按论文隔离会再去掉 52 份 LaTeX 原稿和 62 份提取文本原稿。正例及已定阈值均不动。表中 text 指提取文本。下面沿用原物理起草标尺，分母为首次压力测试先筛词数时的可用样本。')
    rows=[]
    for form,s in data['panels'].items():
        for task,t in s['tasks'].items():
            for k in ('introduction','figure'):
                v=t['methods'][k]
                rows.append([form+'/'+task,names[k],auc(v['auc']),*[point(v['originalScale'][b][j]) for b in BUDGET for j in ('fpr','tpr')]])
    table(out,['格式与任务','方向','AUC','5% 原稿','5% 正例','1% 原稿','1% 正例'],rows)

def app(out):
    raw=load('measurement/product-replay')
    tex=load('measurement/escaped-replay')
    assert raw['verified']==tex['verified']==240
    out.extend(['## 6. 应用回放与算力','',
        '逐项比对 60 篇的原稿和新稿，摘要和引言共 240 个输入。原样回放检查分数、位置、门限及决策。'
        '下表的字符串比较限于实际送去评分的可用文本。决策翻转仅统计仍可评分的窗口。'])
    rows=[]
    for title,s in [('Markdown',raw['formats']['markdown']),('TeX 含未转义百分号',raw['formats']['latex']),
                    ('TeX 已转义',tex['formats']['latex'])]:
        assert s['same']+s['different']+sum(s['skipped'].values())==240
        rows.append([title,s['same'],s['different'],sum(s['skipped'].values()),s['rawDiff'],
                     s['decisions']['p05'],s['decisions']['p01']])
    table(out,['封装','同字符串','不同','跳过','改分','5% 翻转','1% 翻转'],rows)
    out.append('另在两侧同时只保留字母词，或将实词换为同类占位词。该项检查保留未扰动时的门限，无重新校准。报警数和翻转数均为原稿 / 新稿。')
    rows=[]
    for r,tests in raw['statistics'].items():
        for key,m in tests.items():
            rows.append([LABEL[r],key,f'{m["auc"]:.4f}',*[point(m[b][k]) for b in BUDGET for k in ('above','flips')]])
    table(out,['角色','变换','AUC','5% 报警','5% 翻转','1% 报警','1% 翻转'],rows)
    out.append('独立本地分类器的设备用时不含下载。不同角色或长度可来自同一篇论文，计数按模型输入。每窗毫秒是批处理耗时除以输入数。')
    rows=[]
    for k,v in load('measurement/timing').items():
        rows.append([k,v['device']+' '+v['precision'],v['batch'],v['count'],v['clipped'],
                     *[f'{v[j]:.3f}' for j in ('setupSeconds','scoreSeconds','perInputMs')]])
    table(out,['批次 / 组件','运行','批量','输入','截断','装载秒','评分秒','毫秒/窗'],rows)

def reading(out):
    info=load('measurement/reading-comparison')
    out.extend(['## 7. 读者问题定位','',
        '单一开发会话在算法封存后、揭示结果前标注的句子定位题。开发集 30 篇，留出 20 篇。'
        '有答案题检查第一句和前三句，无答案题检查是否留空。合计把留空正确也算一题。'
        '按论文重采样 10,000 次。每题可以有几个允许的句子。区间以百分点表示。'])
    measures={'first':'首条','top3':'前三条','abstain':'正确留空','any':'首条或留空','review':'前三条或留空'}
    data=[]
    for split in ('development','held'):
        v=info[split]
        title='开发' if split=='development' else '留出'
        for k,s in [('整体',v['overall']),*[(LABEL[k],w) for k,w in v['roles'].items()]]:
            for key,lab in measures.items():
                m=s[key]
                if not m['n']:continue
                assert m['after']-m['before']==m['gained']-m['lost']
                change=diff({**m,'value':m['delta']},'interval') if m.get('interval') else f'{100*m["delta"]:+.2f}'
                data.append([title,k,lab,m['n'],m['before'],m['after'],m['gained'],m['lost'],change])
    table(out,['集','角色','问题','总数','旧','新','改对','改错','变化及可用的 95% 区间'],data)
    rows=[]
    def display(m):
        return f'{m["before"]} → {m["after"]} / {m["n"]}' if m['n'] else '—'
    for k,item in info['held']['questions'].items():
        m=item['first']
        rows.append([k,display(m),display(item['top3']),display(item['abstain']),
                     m.get('gained',0),m.get('lost',0),diff({**m,'value':m['delta']},'interval') if m.get('interval') else '—'])
    table(out,['留出问题','首条','前三条','正确留空','首条改对','首条改错','首条变化与 95% 区间'],rows)
    p=info['held']['pointers']
    assert p['short']+p['sentence']==p['total']
    out.append(f'前三条共 {p["total"]} 条定位。{p["short"]} 条到短语，{p["sentence"]} 条到整句，{p["wrong"]} 处偏移错误。定位到算法选中的句子与该句是否回答问题分别验收。')

def claims(out):
    info=load('measurement/claim-comparison')
    out.extend(['','## 8. 有意富集的数值链接','',
        '从论文中各取一对含数值的句子，在看分类结果前给出内部标签。只有一例被标为冲突。以下分母仅适用于这次抽样。'
        '确定判断包含支持和冲突，材料不足会保留判断。误断为给了确定判断且与内部标签不同。'])
    ids={'before':'原始','initial':'第一轮修订','after':'保守修订'}
    names={'supported':'支持','conflict':'冲突','insufficient':'材料不足'}
    s=info['summary']
    rows=[]; matrix=[]
    for key,title in ids.items():
        n=Counter((r['label'],r[key]) for r in info['rows'])
        for truth,label in names.items():
            matrix.append([title,label,*[n[truth,p] for p in names],s['labels'][truth]])
            if key in s:
                assert all(s[key]['matrix'][truth][p]==n[truth,p] for p in names)
        fixed=sum(r['before']!=r['label']==r[key] for r in info['rows'])
        lost=sum(r['before']==r['label']!=r[key] for r in info['rows'])
        rows.append([title,interval(s[key+'Exact']),interval(s[key+'Definite']),interval(s[key+'Wrong']),fixed,lost])
    table(out,['版本','三类一致','给出确定判断','误断/全部','改对','改错'],rows)
    out.append('行是事先标注的类别，列是应用的结果。改对和改错均以原始版本为基准。')
    table(out,['版本','内部标签','支持','冲突','材料不足','总数'],matrix)

def build():
    z=load('measurement/analysis')
    scope=load('coverage/deployment')
    out=['# Paper Lens 2.0 · 光学与器件补充对照','',
         '本页由 [followup_tables.py](followup_tables.py) 生成。[研究结论](REPORT.md) · [前 16 组基准](TABLES.md) · [预先约定及追加分析](PROTOCOL.md) · [来源](measurement/SOURCES.md) · [重现](REPRODUCE.md)','',
         '报警和检出列显示计数、百分比和 Wilson 95% 区间。每千词指每千个可评估原稿词中的报警窗数。'
         'AUC 衡量区分排序，主比较按论文配对重采样 2,000 次。行内同一批新稿均由同一个 GPT-6.3 Astra 主会话撰写。'
         '公开原稿是近似负对照。区间不含起草者之间的差异。','']
    pairs(out,z)
    extra=[]
    out.append('另算事后材料敏感性。noShared 排除材料和原稿自身重合的 9 篇，noSharedOrSuspect 再排除已知材料疑点。原方案保留。只看共同校准点。')
    for role,sets in load('coverage/materials').items():
        for k,item in sets.items():
            for alg,record in item['methods'].items():
                extra.append([LABEL[role],k,LABEL[alg],auc(record['auc']),
                             *[point(record['common-'+b][j]) for b in BUDGET for j in ('fpr','tpr')]])
    table(out,['角色','分组','方法','AUC','5% 原稿','5% 新稿','1% 原稿','1% 新稿'],extra)
    controls(out,z,scope)
    transfer(out,scope)
    app(out)
    reading(out)
    claims(out)
    return ('\n'.join(out).strip()+'\n').encode('utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    output=build()
    if p.parse_args().check:
        if REPORT.read_bytes()!=output:
            raise ValueError('Rebuild FOLLOWUP.md')
    else:
        REPORT.write_bytes(output)
    print(REPORT.name,len(output),'bytes')
