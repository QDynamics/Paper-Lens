"""Generate the change-localization and ordering report from the recorded splits."""
import argparse
from intent_eval import OUTPUT,gate,read,BASE
from intent_validation import PATH
from intent_input import SETS
REPORT=BASE.parent/'INTENT.md'
def number(v):
    return '—' if v is None else f'{v:.3f}'
def limits(ci):
    return '—' if ci is None else '–'.join(number(x) for x in ci)
def table(t,head):
    t.extend(['','| '+' | '.join(head)+' |','|'+'---|'*len(head)])
def row(t,*items):t.append('| '+' | '.join(map(str,items))+' |')
def build():
    data=read(OUTPUT);validation=read(PATH)
    test=data['test'];aux=validation['test'];c=aux['counts']
    decision=gate(test)
    assert decision==data['decision'] and not decision['enabled']
    t=['# 核对两个版本的科研改动','',
       '哪些字词改过，哪些改动涉及论文内容，分开评价。前者进入版本对照。后者未达到准入要求。两者均不计入 AI 评分。','',
       '## 样本','',
       '[arXivEdits 的编辑标注](https://github.com/chaojiang06/arXivEdits/tree/113913d68522c1c8428d8e191d5c9bed633da6ce/data/edits)及[原论文](https://aclanthology.org/2022.emnlp-main.641/)。取官方划分，三组之间论文 ID 和完整句对摘要均无交集。此前在相同来源做过句子对齐。这次保留的是独立的意图与操作标注，不能视为新论文外部复证。保存词位置、计数、匿名键和摘要，不随程序分发原句。']
    table(t,['划分','论文','句对','主标注有效','含内容','恰配成一对','空主标注','有多套标注'])
    for k in SETS:
        d=data[k];v=d['ranking']['all']
        row(t,k,d['papers'],d['n'],v['n'],v['positive'],d['ranking']['application']['n'],d['reason'].get('missing',0),
             sum(n for m,n in d['layerCount'].items() if int(m)>1))
    t+=['','主标注为 `edits-combination-0`。原始词号按空白切分，左右两侧分别按半开区间计分。替换同时计入两侧。每侧只按词号去重。占位的公式与引文不能恢复内部差异。纯插入或删除的另一侧留空。边界无效或主标注缺失时不借用其他标注。','',
        f'测试集 {c["oneKind"]} 对仅一种意图，{c["contentPlus"]} 对同时含内容和其他意图。{c["repeated"]} 对存在重复词或竞争对齐的提示，确定性路径不代表唯一可能的对应关系。','',
        '## 一、改动位置','',
        '当前单侧只标出新版词，两次单侧为旧算法交换输入后补标旧稿。逐词双侧同时在原句上对齐，保留大小写、标点、符号与精确位置。只要一个空白词与改动区间相交就标为复核。双侧微平均。每千词多标以两稿全部词为分母。区间为论文成组的 10,000 次百分位重采样，种子 20261223，95% 区间。']
    arms={'today':'当前单侧','reverse':'两次单侧','paired':'逐词双侧'}
    table(t,['输入','对数','方法','命中 / 提示 / 标注','精确率','召回','F1','F1 区间','多标 / 千词'])
    for name,d in [('给定句对',test['overlap']['all']),('恰配成功',test['overlap']['application']),
               ('纯删除',test['overlap']['deletion']),('含未配漏项¹',aux['conservative'])]:
        for key,caption in arms.items():
            v=d['methods'][key]['both']
            row(t,name,d['n'],caption,f'{v["hits"]} / {v["reviewed"]} / {v["labeled"]}',
              *(number(v[z]) for z in ('precision','recall','f1')),limits(v['ci']['f1']),f'{v["fpK"]:.2f}')
    t+=['',f'¹ 事后敏感性检查。只有产品对整段输入重建了唯一且完整的 `revised` 配对才给精细定位计分，余下 {c["unmatched"]} 对全部按无细标处理，其中 {c["unmatchedContent"]} 对含内容改动。直接比例可能偏高。此项也没有惩罚错配产生的其他多标，不能当作完整论文的端到端精确率。','',
       '当前单侧没有旧稿位置，主对照应看两次单侧。分别检查两版还可以区分恢复纯删除的收益和新增标点的代价。']
    table(t,['给定句对','稿件','命中','多标','漏标','精确率','召回','F1'])
    for key,caption in arms.items():
        for side in ('old','now'):
            v=test['overlap']['all']['methods'][key][side]
            row(t,caption,side,v['hits'],v['reviewed']-v['hits'],v['labeled']-v['hits'],*(number(v[z]) for z in ('precision','recall','f1')))
    a,b,d=aux['agreement']
    t+=['',f'另一项事后检查。与主标注有对应的 {aux["alternatives"]["n"]} 套备选标注逐套复核，原句可能重复。两套人工范围之间的词 F1 为 {2*a/(b+d):.3f}。逐词双侧对相同样本的主标注 F1 为 {aux["primaryRepeated"]["methods"]["paired"]["both"]["f1"]:.3f}，换成备选为 {aux["alternatives"]["methods"]["paired"]["both"]["f1"]:.3f}。其中有 {c["someMissingIntents"]} 套缺少至少一个意图标签，未用来评价排序。','',
       '## 二、改动复核顺序','',
       '目标是句对含至少一个人工 `Content` 标签，涵盖较大的事实或科学内容改动。阴性类仍有准确化、限定与语言修正。按预设的 20% 复核量取整，边界同分按份额计入。第一版只作开发对照。候选给新增、删除词分配权重，结合最大连续改动、整句改动量及两侧净差。详见[封存方案](PROTOCOL.md)和[步骤摘要](intent/frozen.json)。']
    methods={'cue':'显式线索','count':'改动词数','initial':'第一版','proposal':'候选'}
    table(t,['分组','方法','AUC','95% 区间','复核量','含内容命中','精确率','召回'])
    for name,d in [(k,data[k]['ranking']['all']) for k in SETS]+[('test 恰配',test['ranking']['application'])]:
        for key,cap in methods.items():
            v=d['methods'][key];top=v['top']
            row(t,name,cap,number(v['auc']),limits(v['ci']),top['n'],f'{top["hits"]:.2f}',number(top['precision']),number(top['recall']))
    diff=test['ranking']['all']['difference']['count']
    t+=['',f'候选相对改动词数的配对 AUC 差为 {diff["auc"]:+.4f}，95% 区间从 {diff["ci"][0]:+.4f} 到 {diff["ci"][1]:+.4f}。开发集上的优势未复现。单纯按词数结果高，部分来自标签口径偏向较大改动。不能据此忽略一个否定词、一个单位或一个下标。']
    table(t,['预先指定的条件','通过'])
    for k,desc in [('sample','样本量和正负类数量'),('vsCue','AUC 比显式线索至少高 0.10'),('vsCount','比改动词数至少高 0.03'),
                   ('uncertainty','差的 95% 下界大于零'),('top','相同复核量下不损失命中'),('matched','恰配至少 80 对且不落后于词数法')]:
        row(t,desc,'是' if decision['items'][k] else '否')
    t+=['','不启用候选，也不在看过结果后把词数法改成产品规则。展示原始增删和待核对的线索，保留用户查看前后文的能力。研究未控制修改者是否用了 AI。','',
       '## 复现','',
       '按[复现说明](REPRODUCE.md)获取数据并运行 `intent_input.py`、`intent_eval.py`、`intent_validation.py` 和 `intent_tables.py`。仅复核已存结果可在后两项不依赖原句的脚本 `intent_eval.py` 和 `intent_tables.py` 加 `--check`。']
    return ('\n'.join(t)+'\n').encode()
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    if args.check:assert REPORT.read_bytes()==build()
    else:
        with REPORT.open('xb') as f:f.write(build())
    print('Checked',REPORT.name)
