"""Produce the Chinese report using the sealed ledgers. The selected method is fixed."""
import argparse
from trace_eval import read,PICK,RESULT,NAMES,OLD
from trace_input import HERE,PANEL
from trace_errors import PATH,TAGS
from trace_runtime import DEST
from trace_strings import PLAN
from trace_rendered import RESULT as RECHECK
from trace_scores import TIMES
TARGET=HERE/'SENTENCE-LOCATION.md'
LABELS={'shift':'离线措辞','luca':'Lukkinen','desklib':'Desklib','whole':'整篇','remove':'移除差',
        'single':'单句','near':'邻句','average':'三项均值','first':'最先一句','longest':'最长一句'}
def label(k):return ' · '.join(LABELS[v] for v in k.split('-'))
def simple(v):return '—' if not v else f'{v[0]}/{v[1]}'
def rate(v):return '—' if not v else f'{simple(v)} ({v[2]:.1%}，{v[3]:.1%}–{v[4]:.1%})'
def number(v):return f'{v:.3f}' if v is not None else '—'
def interval(v):return '—' if not v else number(v[0])+(f' [{v[1]:.3f}, {v[2]:.3f}]' if v[1] is not None else '')
def table(out,heads):
    out+=['','| '+' | '.join(heads)+' |','| '+' | '.join(['---']*len(heads))+' |']
def row(out,*items):out.append('| '+' | '.join(map(str,items))+' |')
def render():
    a=read(PICK);z=read(RESULT);x=z['data'];m=x['methods'];err=read(PATH)['methods']
    p=read(PANEL)['summary'];q=read(DEST)['long']['summary'];stats=read(PLAN);r=read(RECHECK)
    timings=read(TIMES)['times']
    assert a['choice']=='desklib-near' and not z['gate']['passed']
    assert x['sample']['classes']=={'human':160,'mixed':184,'ai':90}
    out=['# 摘要中有混写时，检测器能先找到那句话吗','',
         '[主报告](REPORT.md) · [事前规则](PROTOCOL.md) · [开发选择](trace/selection.json) · [逐项留出结果](trace/outcomes.json) · [误差账本](trace/errors.json) · [复现](REPRODUCE.md)','',
         '**没有达到新增报警的条件。** 开发集选中 Desklib 相邻句最高分。测试时，混写报警从 77/184 增到 91/184，原文从 10/160 降到 4/160。但越线且第一处定位命中的净增只有四篇。多找对 23 篇，同时失去 19 篇。整篇生成检出从 76/90 降到 65/90。','',
         '## 什么算命中','',
         '采用 [Tolstykh 等的 LLMTrace 检测任务](https://arxiv.org/html/2509.21269v1) 和[固定三份标注](https://huggingface.co/datasets/iitolstykh/LLMTrace_detection/tree/332053804f8798177ff2ecb1148e1839ed429ba3)。仅用英语 paper_abstract 成稿和已有标注。原文、混写和整篇生成按发布者分类。人工改稿子集含作者方标记的人工介入，无法核实读者是否认可成稿。数据内的提示、生成器与时间不进入打分。','',
         f'原始 4,836 条包含 {p["topics"]:,} 个互不跨文件的主题。与既有 {p["previous"]:,} 条文字记录有连续 18 词重复的主题 {p["prior"]} 个，同批跨主题重复 {p["common"]} 个。先整组排除，每类每个主题按事前散列只取一条。另有两条标注越界，不作修复。主题 ID 与文字比对不能排除不同主题隐含同一研究。没有办法排查两种分类器私有训练材料中的重复。','',
         '可比摘要为 80–360 个有效词。摘要中至少有两句各有 6 个有效词，完全落在计分区内，移除后还剩至少 30 词。原始测试 843 条，筛选后 723 条，最终 434 条，分属 218 个主题。排除的 289 条中，短 251 条、长 36 条、其他解析问题 2 条。两种组件均未截断。详见[主题筛查](trace/topics.json)及[语句范围](trace/units.jsonl.gz)。']
    table(out,['步骤','可比原文','混写','整篇生成','合计','不同主题'])
    for n,y in [('估计分布',a['derive']),('校准',a['calibration']),('开发选择',a['development']['sample']),('测试',x['sample'])]:
        row(out,n,y['classes']['human'],y['classes']['mixed'],y['classes']['ai'],y['abstracts'],y['topics'])
    out+=['','混写的 35,655 个可见词中，14,131 个属于公共数据标记的生成区。1,505 个可用句子包含 35,616 词，覆盖全部目标词。公开 Unicode 字符区间按左闭右开解释，转到 UTF-16。用词首判断所属区间，未见词的首尾归属不一致。首选句中至少半数词是目标才记命中。全文对照须越线，并将整篇分数减去遮去一句后的读数，取差最大的句子定位。其他方法以篇内最高的局部值定线并使用对应句。','',
          '单句、连同前后各一句的局部语境，以及整篇减去其余句子的分数差，均独立测量。三项均值使用训练原文标准化。排名并列取最早一句。原文用每份摘要的最大值校准，含选择最大值的影响。5% 档是校准目标，317 份校准原稿中各法有 14 次报警，1% 档为 2 次。单句可能很短，不能据此移用论文的阈值。','',
          '## 固定选择与结果','',
          '开发组 138 份混写中，选中方法越线且定位正确 51 份，原文误报 2/118。留出结果不用于重新选择方法。下列每类按其实际分母计算。AUC 区间按主题同步重采样 4,000 次，比率区间为 Wilson 95%。多列共享论文，不能把它们当作独立重复。']
    table(out,['方法','混写 AUC [95%]','整篇生成 AUC [95%]','开发组检出且定位 /138','测试定位 /184，已知混写时'])
    for k in NAMES:
        pos=k if k not in OLD else k.split('-')[0]+'-remove'
        row(out,label(k),interval(m[k]['aucMixed']),interval(m[k]['aucAI']),
           a['development']['methods'][k]['p05']['mixed']['located'][0],x['pure'][pos]['majority'][0])
    for budget,title in [('p05','5%'),('p01','1%')]:
        out+=['','### '+title+' 原文误报目标','',
              '每千词按原文中报警摘要数除以原文词数再乘 1,000。每篇最多标一个候选句。词元精确率分母还包含原文误报带入的词，召回率分母为全部混写目标词。整篇生成文不参与位置计算。']
        table(out,['方法','原文','每千词','整篇生成','混写','报警且定位正确','词精确率','词召回率','词 F1'])
        for k in NAMES:
            v=m[k][budget];w=v['tokens']
            row(out,label(k),rate(v['human']),number(v['perK']),simple(v['generated']),simple(v['mixed']['alert']),
                rate(v['mixed']['located']),number(w['precision']),number(w['recall']),number(w['f1']))
    out+=['','## 失败分解','',
          '取第一句或最长句，两者各命中 32/184。单纯从每篇可用句中均匀随机抽一句，期望命中率为 45.7%。在预先知道存在混写的假设下，单取离线措辞影响最大的句子，命中 133/184。若还要求整篇措辞分越线，则只有 36/184。这两种问题不能混为一谈。逐句表保持原文顺序，展示省略后的剩余分减完整窗分数，符号与研究中按降幅排序的差值相反。','',
          '下表在结果产生后按目标词份额和操作划分。每个区块的样本有重叠。相邻句方案在小于四分之一的 47 份里，越线且定位命中 6 份。大段混写的命中数不能外推给少量润色。']
    table(out,['方法','混写或条件','样本','没报警','报警但选错','报警并选对'])
    for k in TAGS:
        for key,n in [('all','合计'),('under25','低于 25%'),('under50','25% 至低于 50%'),('atLeast50','至少 50%'),
                      ('fill_gaps','填空'),('human_modification','含人工修改'),('create','create 组')]:
            v=err[k]['all'] if key=='all' else err[k]['groups'][key]
            row(out,label(k),n,v['n'],v['misses'],v['wrong'],v['success'])
    out+=['','与各整篇方法对比，净定位检出差的区间四项校正。最好的整篇对照和同引擎对照均是 Desklib，仅列一次。']
    table(out,['对照','多对','失去','差值','95% 区间','校正区间'])
    for k,w in z['gate']['paired'].items():
        fmt=lambda a:f'[{a[0]:+.2%}, {a[1]:+.2%}]'
        row(out,label(k),w['gain'],w['loss'],f"{w['delta']:+.2%}",fmt(w['interval']),fmt(w['adjusted']))
    out+=['','## 与交付输入核对','',
          f'共检查 {q["all"]:,} 份长摘要及 {q["sentences"]:,} 个逐句移除结果。实际 JSON 导出的位置与快速措辞读数全部对应。其中 {q["all"]-q["exact"]} 份整篇送分文本受 TeX 标点清理影响。逐项检查 {stats["counts"]["longTotal"]:,} 个长摘要及子区间请求，有 {stats["counts"]["longDifferent"]} 处空白差异。连同[短摘要](SHORT-ABSTRACTS.md)差异，经内容去重后另给两个外接组件补测 {len(stats["requests"])} 个输入，使用原先阈值。两档留出报警均未翻转。Desklib 各种局部方法各有一个首选位置变化，5% 档相邻句命中数保持 75。评测脚本没有执行生成任务。','',
          f'初次 54,641 个去重输入在本机 CUDA FP16 批量计算。Desklib 平均 {timings["desklib"]["ms"]:.2f} 毫秒，Lukkinen 平均 {timings["luca"]["ms"]:.2f} 毫秒，分别另有 {timings["desklib"]["setup"][0]:.2f} 和 {timings["luca"]["setup"][0]:.2f} 秒加载。包含大量短句，不能据此外推第一次打开论文的响应时间。','',
          '[计时](trace/timing.json) · [原始组件记录](trace/values.jsonl.gz) · [实际界面和命令行共用的导出核对](trace/runtime-portable.json) · [改动明细](trace/rendered-inputs.json) · [固定阈值补测](trace/rendered-comparison.json)']
    assert all(not v[p]['flips'] for v in r['long']['results'].values() for p in ('p05','p01'))
    assert r['long']['results']['desklib-near']['p05']['transfer']['mixed']['located'][0]==75
    return '\n'.join(out)+'\n'

def emit(path,body,check):
    if check or path.exists():assert path.read_text('utf8')==body,path
    else:path.write_bytes(body.encode())
    print(path.name,len(body))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true')
    emit(TARGET,render(),p.parse_args().check)
