"""Render §48 from fixed, validated results without opening any manuscript or loading weights."""
import argparse
import json
from batch_analysis import REPORT, HERE, SETTINGS, SIZES, CODES, CLASSIFIERS, sha
from batch_study import WIDTH, ledger

OUT=HERE/'BATCH.md'
ENGINES={'desklib':'Desklib','luca':'Lukkinen'}
COHORTS={'early':'早期','later':'较晚','revision':'四稿'}
TASKS={'single':'逐条','remove':'去首项','shuffle':'重排','standard':'原序',
       'hotReverse':'反序热缓存','hotRemove':'去首项热缓存'}
LABEL={'physics/p05':'物理 5%','physics/p01':'物理 1%','general/p05':'通用 5%','general/p01':'通用 1%'}
ROLE={'abstract0':'摘要','introduction60':'引言 60','introduction120':'引言 120',
      'figure60':'涉图 60','figure120':'涉图 120'}

def rate(x,n):
    return f'{x:,}/{n:,}'

def union(z):
    a,b=z['changed'],z['eligible']
    return [rate(a[k],b[k]) for k in ('positions','papers')]

def build():
    data=json.loads(REPORT.read_bytes())
    assert data['schema']=='paper-lens-batch-review/1'
    engines=data['engines']
    assert set(engines)==set(ENGINES)
    for key,t in engines.items():
        assert t['ledger']==sha(ledger(key).read_bytes())
    def groups():
        for e in CLASSIFIERS:
            for tag in SIZES:
                yield e,tag,engines[e]['results'][tag]
    doc=[]
    p=doc.append
    def row(*values):
        p('| '+' | '.join(map(str,values))+' |')
    def first(*values):
        p('')
        row(*values)
        row(*['---' for _ in values])
    p('# 同一段文字放进不同批次，报警会改变吗')
    p('')
    p('本页检验**相同文本能否得到相同读数**。每个输入按 UTF-8 字节核对 SHA-256，所有比较沿用交付版的阈值、严格大于关系和参考百分位。这里没有新增作者标签，也没有估计检测准确率。')
    p('')
    p('同一开源分类器在显卡上会同时处理长短不同的文本。程序根据分词长度排序，每小批最多 12 条，补齐到该小批所需的宽度，最多 512 个词元。内容未变时，重新分组仍可能改变矩阵形状和浮点计算。缓存命中则直接返回旧读数。这个试验改变了组内搭配，不能把差异归因于其中某一种运算。')
    p('')
    p('## 哪些原位置曾经跨线')
    p('')
    p(f'对固定的 {sum(SIZES.values()):,} 个不同输入执行同一套程序。以每次最多 {WIDTH} 条的原序请求为参照，与逐条、每组删除首条后清空缓存、固定散列重新分组比较。去首项只看剩下的位置。原序和三种变换共用同一个已加载的分类器，新的请求前清空缓存。')
    p('')
    p('每行在四种阈值设置和三种变化中按位置、论文分别去重。用户一次只使用当前设置，下一表给出各设置的结果。早期组部分稿件参与过阈值校准。四稿对应 55 篇量子摘要的初稿、自然修订、轻改和重写。各组不能直接相加作为论文数。')
    first('分类器','来源','任一设置翻转的位置 / 可比','涉及论文 / 可比','同一设置下的最大翻转位置数')
    for e,k,z in groups():
        row(ENGINES[e],COHORTS[k],*union(z['union']),max(a['affected'] for a in z['anyChange'].values()))
    p('')
    p('下表分别固定每个阈值。新增和消失按每个位置是否至少变化过一次统计，方向相对于原序，分母包含所有可比位置。一次改变可能同时影响多个设置。')
    first('分类器','来源','阈值设置','原序报警 / 可比','曾新增','曾消失','受影响的论文 / 可比')
    for e,k,z in groups():
        for s in SETTINGS:
            q=z['anyChange'][s]
            row(ENGINES[e],COHORTS[k],LABEL[s],rate(q['baseline'],q['n']),
                q['affected']-q['baselineAffected'],q['baselineAffected'],rate(q['affectedPapers'],q['papers']))
    p('')
    p('## 分数差异有多大')
    p('')
    p('Desklib 只有一项原始读数。Lukkinen 有三项，各减去相应组件的偏移后取最大值。下面是这项最终连续读数与原序的绝对差，未截断的位置才可比较。各列不作百分比解释。')
    first('分类器','来源','改变','分数有变 / 可比','跳过','中位数','第 95 百分位','最大')
    for e,k,z in groups():
        for v in CODES[1:]:
            q=z['runs'][v]
            row(ENGINES[e],COHORTS[k],TASKS[v],rate(q['changed'],q['n']),q['skipped'],
                *(f"{q[key]:.6f}" for key in ('median','upper','maximum')))
    p('')
    p('## 分数、排名和是否越线')
    p('')
    p('排名列给出百分位变化的位置数和最大的阶数。5% 与 1% 共用同一套百分位。其余四列是各自的新增数 / 消失数。相同的净计数可能掩盖两方面的改变。')
    first('分类器','来源','改变','可比','物理排名','通用排名',*(LABEL[s] for s in SETTINGS))
    for e,k,z in groups():
        for v in CODES[1:]:
            q=z['runs'][v]
            settings=q['settings']
            def change(s):
                return f"{s['up']} / {s['down']}"
            def ranks(u):
                x,y=[settings[u+s] for s in ('/p05','/p01')]
                assert all(x[f]==y[f] for f in ('percentileChanged','largestStep'))
                return f"{x['percentileChanged']}，最多 {x['largestStep']} 阶"
            row(ENGINES[e],COHORTS[k],TASKS[v],q['n'],ranks('physics'),ranks('general'),
                *(change(settings[s]) for s in SETTINGS))
    p('')
    p('## 回到具体输入')
    p('')
    p('涉图表示时间迁移研究中带图号的正文窗口，其中并非每一句都在解释图。60 词窗和 120 词窗有重叠。下面只列发生过翻转的位置。编号在各组内从零起算，可以在分类器的压缩记录中按 cohort 和 i 找到对应的输入指纹、原始通道和相关论文。')
    first('分类器','来源','编号','类型','改变','设置','原序','改变后','阈值')
    count=0
    for e,k,z in groups():
        for v in CODES[1:]:
            for s in SETTINGS:
                for x in z['runs'][v]['settings'][s]['positions']:
                    count+=1
                    row(ENGINES[e],COHORTS[k],x['i'],ROLE[x['role']],TASKS[v],LABEL[s],
                        *(f'{u:.8f}' for u in (*x['margins'],x['threshold'])))
    if not count:row('无','—','—','—','—','—','—','—','—')
    p('')
    p('## 运行成本与缓存')
    p('')
    p('原序和逐条的请求包含相同位置。热缓存试验在每组原序评分后立即倒序取回全部结果，再调取剔除首条后的位置。两步都要求新计算数为零并且逐条原始数据完全相同。冷请求的去首项重新计算全部保留位置。耗时由 perf_counter 在本机单次 Session.check 的前后测量并求和，排除载入、外部文件交换和界面处理，其他测试也在使用计算机。初次运行在检查请求累计秒数时停止。本机 Python 3.12 的 monotonic 分辨率为 15.625 毫秒，短缓存请求能读到零。改用分辨率为 0.1 微秒的计时器后从头重测。原计时读数保留在 sessionSeconds。')
    first('分类器','载入秒数','设备','精度','PyTorch','分类器版本')
    for e in CLASSIFIERS:
        t=engines[e]
        a=t['component']
        row(ENGINES[e],f"{t['setup']:.2f}",a['device'],a['precision'],a['torch'],a['revision'][:12])
    p('')
    first('分类器','来源','操作','调用','位置','实际重算','秒','每位置毫秒')
    for e,k,z in groups():
        for mode in (*CODES,'hotReverse','hotRemove'):
            t=z['timing'][mode]
            row(ENGINES[e],COHORTS[k],TASKS[mode],t['calls'],t['items'],t['evaluated'],
                f"{t['seconds']:.4f}",f"{t['seconds']*1000/t['items']:.4f}")
    p('')
    p('[预先确定的比较](PROTOCOL.md)第 48 节 · [计算结果](batch-results.json) · [Desklib](batch-desklib.jsonl.gz) · [Lukkinen](batch-luca.jsonl.gz) · [程序](batch_study.py) · [复算](REPRODUCE.md)')
    return ('\n'.join(doc)+'\n').encode('utf8')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    if not __debug__:parser.error('Assertions required.')
    data=build()
    if args.record:
        with OUT.open('xb') as f:f.write(data)
    assert OUT.read_bytes()==data
    print('Verified paired batch tables',sha(data))
