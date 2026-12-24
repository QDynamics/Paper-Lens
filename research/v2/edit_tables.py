"""Make the paper-level revision and paired reading tables from frozen counts."""
import argparse
from conditions_sources import DIR
from measure import HERE
from inspection_study import read
from edit_results import OUTPUT
from authored_regions import SUMMARY

PATH=HERE/'LOCAL-EDITS.md'
DASH='—'
def fmt(x,d=3):return format(x,'.'+str(d)+'f') if x is not None else DASH
def pair(y):return '–'.join(fmt(x,3) for x in y)
def bounds(x):return fmt(x[0])+' ['+pair(x[1:])+']'
def rate(x):return f'{x[0]}/{x[1]} [{100*x[3]:.1f}–{100*x[4]:.1f}%]' if x else DASH
def percent(x):return f'{100*x:.2f}%' if x is not None else DASH
def change(x,ci):return f'{100*x:+.2f} [{ci[0]*100:+.2f}, {ci[1]*100:+.2f}]' if x is not None else DASH

def render():
    doc=[]
    def p(*s):doc.extend([*s,''])
    def row(*s):doc.append('| '+' | '.join(map(str,s))+' |')
    def title(*s):row(*s);row(*['---']*len(s))
    z=read(OUTPUT); history=read(SUMMARY)
    loc=z['location'];cells=loc['cells'];lang=z['language']
    p('# 科研论文局部编辑、真实版本和数值对照',
      '', '[实测报告](REPORT.md) · [事前方案](PROTOCOL.md) · [原始论文与修改说明](conditions/SOURCES.md) · [逐项结果](conditions/edits-analysis.json) · [作者修订](conditions/authored-analysis.json) · [成对阅读](conditions/inspection-analysis.json)')
    p('72 篇公开论文，每篇取摘要、引言和图解读各一处，且每种操作各出现一次。每次只改指定位置，三种改动分开评估。polish 改少量措辞，reorder 重排两句的信息，hybrid 把一个句子重新解释给跨领域读者。全部片段由同一个研发主会话撰写，没有独立写作者或读者参与。原文抽取可能丢失公式、上标与引用。因此这些标签描述实验中的操作，无法保证每个技术含义都丝毫未变。')
    p('所有比例区间若有标注，均为 95% Wilson 区间。AUC 区间按论文重采样 2,000 次，原稿和编辑稿配对，历史作者与新编辑独立。定位 F1 差按论文重采样 10,000 次，三处修改成组。标尺保持固定。正负差单位为百分点。— 表示分母为零或没有可用对照。各行之间可能共享论文。')
    p('## 一　只有现稿，原文混入一处编辑',
      '', '使用器件试验固定的共同早期校准标尺。使用全文摘要和各段前 120 个有效词，所有方法共用相同原稿与修订稿。每次只比较同一角色。报警位置按整个窗口计，词精确率、召回与 F1 以授权编辑的完整范围作参照。未改误圈是窗口中编辑范围外的误圈词数除以该范围外的总词数。原稿每千词为误报窗口数除以原稿词数再乘一千。详细结果另保留 Physics 阈值和两种方向的报警变化。')
    title('文本','可用 / 候选','原稿词','现稿词','覆盖编辑词 / 全部','部分覆盖数','丢弃原因')
    for name,c in z['windows'].items():
        m=c['coverage']
        row(name,f"{c['n']} / {c['offered']}",m['originalWords'],m['editedWords'],f"{m['included']}/{m['target']}",m['partial'],str(c['loss']) if c['loss'] else '无')
    for b in ('p05','p01'):
        p('', '### '+('5%' if b=='p05' else '1%')+' 校准预算')
        title('章节或操作','方法','AUC','原稿报警','改稿检出','新增 / 消失 / 两版均有','原稿每千词','词精确率','召回','F1','未改误圈')
        for name,c in z['windows'].items():
            for m,x in c['methods'].items():
                u=x['common-'+b];a=u['localized']
                row(name,m,bounds(x['auc']),rate(u['fpr']),rate(u['tpr']),
                     f"{u['draftOnly']} / {u['originalOnly']} / {u['both']}",fmt(u['fpK']),
                     fmt(a['precision']),fmt(a['recall']),fmt(a['f1']),percent(a['spill']))
    p('', '## 二　应用默认切窗',
      '', '单独载入整份摘要、整段引言或选中图解读段。对实际切窗的默认离线统计读取所有可评估窗口。一个窗口报警足以使该版本被提示，只有提示窗口与指定修订相交才计为圈中。引言长度差距大，存在多次比较。原稿每千词的分母包含未评估的词。词定位的分母扩展为这一整段。')
    title('章节','窗口数 原 / 改','可分析词 原 / 改','首窗词数有变','预算','原稿被提示','原稿每千词','改稿被提示','改稿圈中','词精确率','召回','F1')
    for name,c in z['windows'].items():
        x=c['app'];a=x['original'];d=x['edited']
        for b in ('p05','p01'):
            u=x[b];m=u['location']
            row(name,f"{a['windows']} / {d['windows']}",f"{a['analyzed']}/{a['words']} · {d['analyzed']}/{d['words']}",
                x['changedFirst'],b,rate(u['fpr']),fmt(u['fpK']),rate(u['any']),rate(u['touched']),
                fmt(m['precision']),fmt(m['recall']),fmt(m['f1']))
    p('', '## 三　给出旧稿和现稿',
      '', '整句视图只判断需要复核的文本范围。操作区包含所有保留术语。新增词按两版词序的最长公共子序列标记，另列两种处理平局的顺序。未对齐计至少有一条现稿句缺少主匹配的文段。一对一须完整恢复编辑前后的指定单句，重排采用两个原句，因此这列天然为零。')
    title('分组','文段','论文','原词','现词','其中沿用','无新增','平局影响','未对齐','完整一对一')
    for k,v in cells.items():
        row(k,v['n'],v['papers'],v['old'],v['length'],v['kept'],v['noAdditions'],v['ambiguous'],v['unaligned'],v['aligned'])
    for metric,name in [('operation','完整操作区'),('added','新增词'),('ties','新增词，另一种平局处理')]:
        p('', '### '+name)
        title('分组','词差精确率','召回','F1','误圈','整句精确率','召回','F1','误圈','F1 变化与 95% 区间')
        for k,v in cells.items():
            x=v[metric]
            out=[]
            for item in (x['word'],x['sentence']):
                out.extend([fmt(item['precision']),fmt(item['recall']),fmt(item['f1']),percent(item['spill'])])
            row(k,*out,change(x['delta'],x['ci']))
    p('', '同一轮 216 个片段对的耗时记录，单位为毫秒。两版文本已解析，计时不含文件、分类器与渲染。')
    title('处理','中位数','P95','最大值')
    for m,values in zip(('对齐与差异','整句定位'),loc['msMedianP95Max']):row(m,*[fmt(x,4) for x in values])
    p('','### 真实作者的完整版本',
      '', 'arXivEdits test 共 '+str(history['papers'])+' 篇、'+str(history['versions'])+' 个相邻版本对，使用应用分句。primary 比较人工对齐的变化句和自动匹配相同句。all 再包括其余已对齐句。direct、complex 按一对一和一对多或多对一拆开。near、away 是有或没有紧邻变化句的相同句。仅有正例或负例的分组只帮助解释覆盖和误圈。未对齐句没有已知标签。')
    title('参考','句子','词','变化词','逐词精确率','召回','F1','误圈','整句精确率','召回','F1','误圈','F1 变化与 95% 区间')
    for k,x in history['metrics'].items():
        if k=='unknown':continue
        out=[]
        for item in (x['word'],x['sentence']):
            out.extend([fmt(item['precision']),fmt(item['recall']),fmt(item['f1']) if item['gold'] else DASH,percent(item['spill'])])
        row(k,x['sentences'],x['tokens'],x['word']['gold'],*out,change(x.get('delta'),x.get('ci')))
    u=history['metrics']['unknown']
    p('',f"另有 {u['sentences']:,} 个未对齐句、{u['tokens']:,} 词。词差视图覆盖其中 {u['word']:,} 词，整句视图覆盖 {u['sentence']:,} 词，均不作对错判断。")
    p('## 四　已知改动时的语言比较',
      '', '同 344 篇 arXivEdits 校准、146 篇较早作者修改对照。每篇一个人工对齐的已修改句对，14–65 词。newOnly 只看新片段的 Revision wording 统计，paired 看两版用词的改动方向，amount 只看词序变化量。每千词为负对照中每千个现稿词的报警数。正例中的精确一对一只计自动对齐成功且完整恢复同一操作的样本。公开语料每种操作每篇最多一对，标签只说明整稿的操作。')
    title('方法','5% 实测原稿报警','1% 实测原稿报警')
    for k,v in lang['authorRates'].items():row(k,rate(v['p05']),rate(v['p01']))
    p('', '下表的配对差为 paired 减 newOnly 的检出率差，附按篇重采样 10,000 次的 98.33% 区间。公开任务的多重比较仅作压力测试。')
    groups={**lang['groups'],**lang['archive']}
    title('操作','方法','AUC','5% 检出','1% 检出','5% 每千词','1% 每千词','5% 检出差','自动一对一 5% 检出')
    for name,v in groups.items():
        for engine,m in v['methods'].items():
            exact=v.get('exact',{}).get('methods',{}).get(engine,{}).get('p05',{}).get('tpr')
            d=m['p05'].get('difference')
            row(name,engine,bounds(m['auc']),rate(m['p05']['tpr']),rate(m['p01']['tpr']),fmt(m['p05']['fpK']),
                fmt(m['p01']['fpK']),change(d['value'],d['ci9833']) if d else DASH,rate(exact))
    p('', '### 改动量和长度',
      '', '校准原稿修订的词序改动量中位数为 '+fmt(lang['changeSplit'])+'，低于或等于它视为小改。标准化一列在改动量十分区和现稿 14–25、26–40、41–65 词的每个可比层内算 AUC，以该层可用正例数加权。不含只有一侧的层。前后数字依次为 newOnly、paired。标准化不消除作者、年代或文体混淆。')
    title('操作','改幅中位数','小改检出 5%','大改检出 5%','可比正例 / 总数','历史对照','标准化 AUC','标准化误报率 5%','标准化检出率 5%')
    for name,v in groups.items():
        def strata(k):
            a=v[k]['methods']
            if not a:return DASH
            return str(a['newOnly']['p05']['tpr'][0])+' → '+str(a['paired']['p05']['tpr'][0])+' / '+str(v[k]['n'])
        x=v['byBoth']
        def weighted(fn):
            return ' → '.join(fmt(fn(x['methods'][m])) for m in ('newOnly','paired')) if x['n'] else DASH
        row(name,fmt(v['medianChange']),strata('small'),strata('large'),f"{x['n']}/{x['all']}",x['authors'],
           weighted(lambda m:m['auc']),weighted(lambda m:m['p05']['fpr']),weighted(lambda m:m['p05']['tpr']))
    p('', '## 五　跨章节数值的辅助阅读',
      '', '另选 112 篇，每篇一对摘要与正文数值。版本、段落和上面的编辑样本分开。每侧至多八个定位词。选择一对原句时使用了先前规则的判断分层，因此这里的判断分布不能推断总体发生率。主会话预先指定每侧一个有助于复核的词。只有两侧都提示到指定词才算成对命中。')
    ev=read(DIR/'inspection-analysis.json')
    title('分组','目标','最近八词','按科学语境选词','新增 / 消失','命中率变化与 95% 区间')
    for name,q in {'all':ev['all'],**ev['groups'],**ev['status']}.items():
        for metric in ('paired','abstract','body'):
            x=q[metric]
            row(name,metric,rate(x['before']),rate(x['after']),f"{x['gained']} / {x['lost']}",change(x['delta'],x['interval']))
    p('', '### 数值对照的人工判断代理',
      '', '行是主会话对选中原句的判断，列是程序状态。即使数值相等，也可能来自不同样品、物理量或参考系。这里只比较选中的两处。')
    classes=['supported','insufficient','conflict']
    title('主会话 / 程序',*classes)
    for k in classes:row(k,*[ev['all']['judgment'].get(k+'/'+j,0) for j in classes])
    p('', '本表由 [edit_tables.py](edit_tables.py) 从冻结的计数生成，可用 python -B research/v2/edit_tables.py --check 复核。')
    return '\n'.join(doc).rstrip()+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    s=render()
    if p.parse_args().check:
        assert PATH.read_text('utf8')==s
    else:
        PATH.write_text(s,encoding='utf8',newline='\n')
    print(PATH.name,len(s),'characters')
