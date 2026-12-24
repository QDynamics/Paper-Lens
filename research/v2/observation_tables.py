"""Publish frozen original, intervention and abstention comparisons."""
import argparse,json
from collections import Counter
from observation_eval import RESULT,KEYS,SCORES,SAMPLE,SEALED,METHODS,LIST,table,read,sha,gate
from observation_input import HERE,ROOT,LABELS
REPORT=HERE/'OBSERVATIONS.md'
POLICY=ROOT/'lib/observation-policy.js'
def cell(t,*items):t.append('| '+' | '.join(map(str,items))+' |')
def ratio(r):return f'{r[0]}/{r[1]}' if r else '无分母'
def create(check):
    z=read(RESULT);sample=read(SAMPLE);data=read(SCORES)
    assert z['scores']==sha(SCORES) and z['check']==sha(SEALED) and z['sample']==sha(SAMPLE)
    assert sample['method']==sha(METHODS) and read(SEALED)['labels']==sha(LABELS)
    d=z['new'];trial=d['trial'];x=d['difference']
    assert z['decision']==gate(d,data['controls'])
    v=table(LIST)
    one=Counter(r['status'] for r in v)
    assert one['ok']==sample['papers']
    policy=dict(enabled=z['decision']['enabled'],study=sha(RESULT),pairs=d['n'],
        before=d['full']['before']['predicted'],after=d['full']['after']['predicted'],
        confirmed=d['full']['after']['predicted']-d['full']['after']['false'],
        recall=d['full']['after']['recall'],synthetic={m:trial['results'][m]['all'][:2] for m in ['before','after']},
        scope='One developer, stratified sample of abstract and body values. No known real contradiction in these pairs.')
    script="// Generated with research/v2/observation_tables.py\n'use strict';\nmodule.exports="+json.dumps(policy,separators=(',',':'))+";\n"
    assert policy['enabled']
    t=['# 摘要和正文的两个数字指向同一观察吗','',
       '确认读数属于同一器件、样品、方法、处理组和统计量需要上下文。仅复核原有的摘要数值冲突候选。若有其他读数、不同标识、未匹配条件或缺少同一观察的线索，保留比较与证据，状态转为材料不足。','',
       '## 采样和标注','',
       '通过 [Europe PMC](https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=TITLE%3Aqubit&format=json) 的[固定检索](observations/search.json)取得 2012 年初至 2022 年 10 月的光学、器件、发光与电子研究。依 [PMC 公开服务](https://pmc.ncbi.nlm.nih.gov/tools/cloud/)核对第一版公开 JATS、CC BY、撤稿状态和正文可读性。按 PMC 编号和 DOI 排除之前各组。每个检索按固定散列取至多 850 篇。','',
       f'[来源表](observations/index.csv)共 {len(v):,} 篇，主题不符 {one["topic unmatched"]}、许可不符 {one["license mismatch"]}、撤稿 {one["retracted"]}，可用 {sample["papers"]:,} 篇。只评两侧均能定位的 {sample["eligible"]:,} 个数值对，尚未回答有多少主张根本没有正确找到正文。','',
       '| 原有判断 | 可用数值对 | 计划上限 | 不重复论文 |','|---|---|---|---|']
    for k,name in [('conflict','冲突候选'),('supported','数值支持'),('insufficient','材料不足')]:
        cell(t,name,sample['counts'][k],read(METHODS)['n'][k],sum(r['before']==k for r in data['new']))
    t+=['','按照表中顺序抽样，每篇至多一对。由唯一开发主会话在[方法封存](observations/method.json)后、候选计分前，只看每题中的两个句子和标出的读数，[记录判断及理由](observations/labels.json)并[封存](observations/seal.json)。两句在每题中仍按摘要、正文展示，打乱的是题序。出现样品、处理、量纲、精度、计数方式或区间不清时保留判断。对照标签只覆盖所选读数，不能核实论文事实。没有独立专家参与。','',
        '## 保留组','',
        '| 判定 | 与开发者同判 | 提醒 | 未确认提醒 | 确认比例 | 真实冲突召回 | 模拟命中 |','|---|---|---|---|---|---|---|']
    for title,method in [('原判定','before'),('观察对象复核','after'),('全部冲突改为不足','drop')]:
        r=d['full'][method]
        cell(t,title,ratio(r['correct']),r['predicted'],r['false'],ratio(r['precision']),ratio(r['recall']),
                  ratio(trial['results'][method]['all']))
    t+=['',f'三分类同判率提高 {x["delta"]*100:.1f} 个百分点，按旧判断分层、每篇一题的 10,000 次配对重抽样区间为 {x["ci"][0]*100:.1f} 至 {x["ci"][1]*100:.1f}。改对 {x["better"]}，改错 {x["worse"]}，不变 {x["same"]}。题目刻意过采原报警，这个比例不能用来推算整库表现。没有可确认的真实冲突，全部撤回在原文的同判率最高，却会漏掉全部模拟改数。','',
        '| 人工标签 | 原判冲突 | 原判支持 | 原判不足 | 复核冲突 | 复核支持 | 复核不足 |','|---|---|---|---|---|---|---|']
    for k,label in [('conflict','冲突'),('supported','支持'),('insufficient','不足')]:
        cell(t,label,*(d['full'][m]['matrix'][k][q] for m in ['before','after'] for q in ['conflict','supported','insufficient']))
    t+=['','## 模拟改数','',
        '两侧均判支持且读数形式完全一致时，仅允许单个正数，排除可辨认的约数、界限和范围。替换摘要中第一个非零数字，原为 1 则改为 2，其余减 1。重新跑全文配对，找到同一正文原句、同一个数且触发冲突才得分。没有修改原始资料。','',
        f'排除项为未共同支持 {trial["skipped"]["support"]}、写法不同 {trial["skipped"]["notation"]}、含限定词 {trial["skipped"]["qualifier"]}、形式不符 {trial["skipped"]["form"]}。{trial["keptLink"]}/{trial["n"]} 个模拟样本仍指向原位置。保住原来认出的 {ratio(trial["retained"])}。原文与模拟两组检查到 {d["bad"]} 个新链接超出原句范围。','',
        '## 逐例核对','',
        '题号对应[抽样位置](observations/sample.json)，以 UTF-16 计数。[全部输出](observations/results.json)与[统计表](observations/analysis.json)可追溯到同一组文章。下面包括所有仍报冲突的原文、全部被撤回的原文，以及复核丢失的模拟例。','',
        '| 题号 | 论文 | 结果 | 规则或标注理由 |','|---|---|---|---|']
    for r,p,l in zip(data['new'],sample['selected'],read(LABELS),strict=True):
        assert r['key']==p['key'] and r['label']==l['label']
        a=r['trial'];pmc=p['paper']
        if r['before']=='conflict':
            action='仍提示' if r['after']=='conflict' else '改为不足'
            why=r.get('reason',l['why'])
        elif a.get('before')=='conflict' and a.get('after')!='conflict':
            action='模拟漏检';why=a['reason']
        else:continue
        cell(t,r['i'],f'[{pmc}](https://pmc.ncbi.nlm.nih.gov/articles/{pmc}/)',action,why)
    t+=['','第 122 题两边所选保留率一致，另有未选的起始效率不同。核实一个读数不意味着整句通过。第 60 和 119 题还说明数字与单位解析容易把轨道或器件名称误当作量值。','',
        '## 开发集与准入','',
        '| 旧组 | 原冲突 | 原误报 | 复核后误报 | 原改数命中 | 复核后改数命中 |','|---|---|---|---|---|---|']
    for k,r in z['development'].items():
        cell(t,k,r['full']['before']['predicted'],r['full']['before']['false'],r['full']['after']['false'],
             ratio(r['trial']['results']['before']['all']),ratio(r['trial']['results']['after']['all']))
    t+=['',f'旧组已用于开发，不并入保留组。{z["controls"]} 个构造冲突均保留。按[预设条件](PROTOCOL.md)，新增核对通过准入。真实冲突召回仍未知，产品没有自动纠正或改写，只提示需要复查的观察对象。','',
        '本地复查依次运行 `python -B research/v2/observation_eval.py --check` 和 `python -B research/v2/observation_tables.py --check`。公开原文复查见[重建指令](REPRODUCE.md)。']
    for p,v in [(REPORT,'\n'.join(t)+'\n'),(POLICY,script)]:
        if check:assert p.read_bytes()==v.encode()
        else:
            with p.open('xb') as f:f.write(v.encode())
        print(p.name,sha(p))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    create(p.parse_args().check)
