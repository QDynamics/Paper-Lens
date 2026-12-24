"""Short abstracts and transfer. The long-abstract denominator and gate remain independent."""
import argparse
from pathlib import Path
from brief_eval import RESULT,REF,METHODS,read,COST,SEED
from brief_input import PANEL,HERE
from trace_tables import rate,simple,table,row,interval,number,emit
from trace_rendered import RESULT as RELEASE
DEST=HERE/'SHORT-ABSTRACTS.md'
N={'rank':'归档排名','shift':'离线措辞','combined':'排名加措辞','luca':'Lukkinen','desklib':'Desklib',
   'quantum':'量子','physics':'其他物理','cs':'计算机科学','trace':'LLMTrace',
   'write':'独立起草','complete':'接写','polish':'润色','mixed':'混写','ai':'整篇生成'}
GROUPS=('physics','cs','trace','quantum')
def pairs(g):
    return ('mixed','ai') if g=='trace' else ('write','complete','polish')
def report():
    x=read(RESULT);v=x['results'];cal=read(REF);release=read(RELEASE)['brief']
    p=read(PANEL);z=read(COST)['timing']
    assert not x['passed'] and not x['eligibleQuantum']
    assert [v[g]['controls']['n'] for g in GROUPS]==[512,506,48,3]
    assert len(release['comparisons']) and not any(r['flips'] for r in release['comparisons'].values())
    out=['# 30–79 词的论文摘要能用同一条警戒线吗','',
         '[主报告](REPORT.md) · [事前规则](PROTOCOL.md) · [筛选](brief/papers.json) · [校准](brief/limits.json) · [全部结果](brief/comparison.json) · [复现](REPRODUCE.md)','',
         '**维持未校准状态。** 可比的物理润色摘要里，Lukkinen 比 Desklib 多检出 38/124 份，配对原文均误报 4/124 份。扩大到全部 512 份物理原文，报警差为 11/512，增加 2.15 个百分点，超过事前规定的 2 个百分点。另一个来源只有 48 份短原文和 79 份短混写，Lukkinen 少找到三份混写。不同领域的原稿报警率也相差很大。','',
         '## 选择和缺失','',
         f'使用第 21 节的 [GPABench2 数据](https://github.com/liuzey/CheckGPT-v2/tree/7843f674c6d167e4e7baa1dc32b62530a6fa4ee6/GPABench2)，从 PHX 和 CS 两组各 50,000 份开始。剔除既往使用的编号、无法解释年月的记录、交叉分类、规范化重名或摘要重复等情况，对 1–150 个空格词的候选作产品分词。34,625 份候选中 2,538 份为合格短原稿。把各篇七个版本与此前 {p["history"]["previous"]:,} 条参考文字及同批其他论文比较，任何一个版本重合连续 18 词时整组排除。保留 1,971 篇，按论文分组。原稿标签沿用发布者记录，不能证明历史上没有过辅助。','',
         '按事前散列为每篇每种操作选一个已有变体。接写将产品分句的前半篇和原有续写连接。只计两侧都能作为单一短摘要评分的配对。正文、图注和从长摘要截取的片段不在内。下表列各变体留在 30–79 词范围的数量。所有输入均通过两个组件的截断检查。']
    table(out,['领域','校准原稿','测试原稿','独立起草配对','接写配对','润色配对','润色相差 ≤5 词'])
    for g in ('physics','cs','quantum'):
        d=v[g];n=d['controls']['n']
        row(out,N[g],p['summary'][g+'/cal/ok'],n,*[f"{d['outcomes'][k]['positive']}/{n}" for k in (*pairs(g),'polish-5')])
    out+=['','物理的 509/512 份和计算机科学的 504/506 份起草稿离开了短区间。即使剩余的五份全都越线，也不能说明检测器擅长识别短起草稿。量子正式留出只有 3 篇，不估算适用于该领域的新阈值。','',
          '外部混写组使用[同一套 LLMTrace 主题拆分](SENTENCE-LOCATION.md)，对每条完整摘要另按本节长度筛选。测试组共 168 条、119 个主题，其中 56 个主题也有其他类别的较长摘要纳入上一节。它们在两个实验中仍属同一拆分，不能把长短两组相加当作独立论文。原训练组和开发组也分别有 222 和 42 个主题跨长度。混写中的 70 条来自填空，5 条标为人工改动，4 条来自 create。整篇生成 41 条，原文 48 条。不同类别未要求逐篇配对，按主题统计区间。','',
          '## 跨领域原稿报警','',
          '比较两个校准来源。第一组为 480 份其他物理及 463 份计算机科学原文，第二组为 216 份 LLMTrace 训练组短原文。量子论文不进入混合校准。阈值取降序第 floor((n+1)α) 个值，严格超出才提示。5% 和 1% 的校准报警分别为 46/943 和 8/943，以及 9/216 和 1/216。各方法面对同一批材料。每千词按原文报警篇数计算。']
    table(out,['组别','方法','混合线 5% [Wilson 95%]','每千词','混合线 1%','LLMTrace 线 5%','LLMTrace 线 1%'])
    for g in GROUPS:
        for m in METHODS:
            d=v[g]['controls']['rates']
            a=d['pooled'][m];b=d['trace'][m]
            row(out,N[g],N[m],rate(a['p05']['alerts']),number(a['p05']['perK']),simple(a['p01']['alerts']),
                    simple(b['p05']['alerts']),simple(b['p01']['alerts']))
    out+=['','## 在长度可比的稿件上判别','',
        'AUC 区间以论文或主题为单位重采样 4,000 次，任一类不足 15 份时只列点估计。下表的原稿与处理稿使用同一份论文清单。LLMTrace 组列出全部同来源短原文，正负样本数可以不同。有限的测试数据中分数区间和误报率有较大不确定性。']
    for g in GROUPS:
        out+=['','### '+N[g]]
        table(out,['任务','方法','混合线 5% 原稿','混合线 5% 检出','混合线 1% 检出','LLMTrace 线 5% 检出','AUC [95%]'])
        for k in pairs(g):
            q=v[g]['outcomes'][k]
            if not q['positive']:continue
            for m in METHODS:
                a=q['positiveAlerts']['pooled'][m]
                row(out,N[k],N[m],simple(q['controls']['rates']['pooled'][m]['p05']['alerts']),
                    rate(a['p05']),simple(a['p01']),simple(q['positiveAlerts']['trace'][m]['p05']),interval(q['auc'][m]))
    out+=['','## 长度和操作的影响','',
        '为检查两篇长度差异的作用，再看相差最多 5 个词的配对。仍保留同一个 5% 混合校准线，不在子组中重新定线。']
    table(out,['领域','任务','方法','原稿','检出','AUC [95%]'])
    for g in ['physics','cs']:
        for k in ['complete','polish']:
            q=v[g]['outcomes'][k+'-5']
            if q['positive']:
                for m in METHODS:
                    row(out,N[g],N[k],N[m],simple(q['controls']['rates']['pooled'][m]['p05']['alerts']),
                        simple(q['positiveAlerts']['pooled'][m]['p05']),interval(q['auc'][m]))
    out+=['','物理润色配对中，按长度收紧后，Lukkinen 检出 51/66，Desklib 为 28/66。各自配对原文误报 3 和 2 次。计算机科学接写则有相反现象，在全部可比接写中，Lukkinen 检出 83/108，Desklib 为 95/108。LLMTrace 的 5 份人工改动混写稿没有一份被这两个组件检出。','',
         '## 预设判据','',
         '以下用 Lukkinen 减去 Desklib，描述配对检出差。校正按三项比较。所有主组必须同时满足要求，量子还需要本组额外证据。计算机科学行通过自身要求，不能据此改变其他组失败后的总判定。']
    table(out,['测试','多对','少对','检出差','校正区间','未满足的要求'])
    labels=dict(original='原稿数',positive='正例数',false='原稿误报',increase='误报增量',benefit='检出提升')
    for g in GROUPS:
        name='mixed' if g=='trace' else 'polish'
        a=v[g]['outcomes'][name]['pairedGain']
        limits=', '.join(f'{e:+.1%}' for e in a['adjusted'])
        row(out,N[g]+' '+N[name],a['plus'],a['minus'],f"{a['value']:+.1%}",'['+limits+']',
            '、'.join(labels[k] for k,vv in x['admission'][g]['conditions'].items() if not vv) or '无')
    out+=['',f'按实际发布应用核对全部 3,509 条输入，31 条出现标点周围的空白差异。快速排名与适用状态一致。外接分数按应用字符串补测，保留原阈值，两档报警均无留出翻转。初次 Desklib 与 Lukkinen 在 CUDA FP16 批处理时每条平均 {z["desklib"]["ms"]:.2f} 毫秒和 {z["luca"]["ms"]:.2f} 毫秒，不含加载。','',
         '[三组静态输入的索引](brief/requests.json) · [逐条分数](brief/values.jsonl.gz) · [计时](brief/timing.json) · [程序核对](trace/runtime-portable.json) · [差异补测](trace/rendered-comparison.json)']
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true')
    emit(DEST,report(),p.parse_args().check)
