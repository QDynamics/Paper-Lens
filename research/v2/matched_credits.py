"""Build the attribution index for generated, explicitly non-author material."""
import argparse
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from measure import HERE,OUT
from physics import jats,digest
from strict_eval import table

def plain(x):
    return re.sub(r'\s+',' ',x).strip().replace('|',r'\|').replace('[',r'\[').replace(']',r'\]').replace('<','&lt;').replace('>','&gt;')
def render(d,instrument=False,edits=False):
    frozen=json.loads((OUT/'matched-selection.json').read_bytes())
    sources={r['paper']:r for r in table('matched-index.csv')}
    records={r['paper']:r for r in frozen['selection']}
    if instrument:
        folder=HERE/'measurement'
        study=json.loads((folder/'assignment.json').read_bytes())
        frozen={'reserved':[z['paper'] for z in json.loads((folder/'drafts.json').read_bytes())]}
        sources={r['paper']:r for r in table(folder/'index.csv')}
        records={r['paper']:r for r in study['items']}
    lines=['# 同题写作测试的公开文献来源','',
        '后续英文样本是 Paper Lens 的合成测试文本，由本次主会话依据指定题名、正文中的另一段材料、图注和所示科研图另写。文字经过重新组织、缩写与解释，可能包含误读。原作者没有撰写、审核或背书这些新稿。请依据所列原始论文核对研究结论。','',
        '文献依据 [Europe PMC](https://europepmc.org/RestfulWebService) 索引和 [NLM PMC Open Data 第一版](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) 筛选。纳入依据包括开放状态、CC BY 许可、无撤稿标记、DOI 和原始文件校验。版本和文件摘要见 [候选记录](results/matched-index.csv)、[材料选择](results/matched-selection.json) 和 [公开图索引](results/matched-media.json)。图像和原文留在研究缓存。许可条款和第三方素材例外请查原文。','',
        '| 编号 | 原文出处和原作者 | 文献题名 | 原图 | 许可 |','| --- | --- | --- | --- | --- |']
    if edits:
        from matched import sample
        folder=HERE/'conditions'
        samples=json.loads((folder/'edits-sample.json').read_bytes())['items']
        sources={r['paper']:r for r in table(folder/'index.csv')}
        frozen={'reserved':[t['paper'] for t in samples]}
        records={t['paper']:{'figure':sample(d,sources[t['paper']],'conditions')['figures'][t['f']]['label']}
                 for t in samples}
        lines[:6]=['# 局部科研修订的来源与许可','',
            '本次主会话将原论文的摘要、引言和图段中指定的一两句分别作少量语言修改、信息重组或局部重写。[修订文字](edits.json) 是对下列开放文献的修改。作者名单只对应原始论文。作者没有参加标注或审阅合成版本。修改可能产生错误，核对科学结论请以原文为准。','',
            '来源为 [Europe PMC](https://europepmc.org/RestfulWebService) 检索与 [NLM PMC Open Data](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) 第一版文件。[固定索引](index.csv) · [任务和位置](edits-sample.json)。图号用于确认目标段落的上下文。这次修订未重新读取图像。','']
    for i,k in enumerate(frozen['reserved'],1):
        r=sources[k];fig=records[k]['figure']
        raw=(d/('conditions' if edits else 'measurement' if instrument else 'matched')/'xml'/(k+'.xml')).read_bytes()
        assert digest(raw)==r['sha256']
        doc=ET.fromstring(raw)
        art=doc.find('./front/article-meta')
        names=[]
        for member in art.findall('.//contrib[@contrib-type="author"]'):
            name=member.find('name')
            if name is None:name=member.find('string-name')
            if name is not None:
                label=' '.join(filter(None,[jats(name.find('given-names')),jats(name.find('surname'))])) or jats(name)
            else:label=jats(member.find('collab'))
            if label:names.append(plain(label))
        authors=', '.join(names) or ('[完整作者名单](https://pmc.ncbi.nlm.nih.gov/articles/'+k+'/)')
        title=plain(jats(art.find('title-group/article-title')))
        license='CC BY'
        for elem in art.findall('./permissions/license'):
            dest=elem.get('{http://www.w3.org/1999/xlink}href') or ''
            m=re.fullmatch(r'https?://creativecommons.org/licenses/by/(\d\.\d)/?',dest)
            if m:
                license=f'[CC BY {m[1]}](https://creativecommons.org/licenses/by/{m[1]}/)'
                break
        doi=r['doi']
        location=f'[{title}](https://doi.org/{doi})' if doi else title
        lines.append(f"| {i} | [{k}](https://pmc.ncbi.nlm.nih.gov/articles/{k}/) · {authors} ({r['year']}) | {location} | {plain(fig)} | {license} |")
    text='\n'.join(lines)+'\n'
    if instrument:
        text=text.replace('同题写作测试','第二轮同题写作测试').replace('results/matched-index.csv','index.csv').replace('results/matched-selection.json','assignment.json').replace('results/matched-media.json','figures.json')
    return text

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--check',action='store_true')
    source=parser.add_mutually_exclusive_group()
    source.add_argument('--instrument',action='store_true')
    source.add_argument('--edits',action='store_true')
    args=parser.parse_args()
    out=HERE/('conditions/SOURCES.md' if args.edits else 'measurement/SOURCES.md' if args.instrument else 'MATCHED-SOURCES.md')
    content=render(args.cache,args.instrument,args.edits)
    if args.check:assert out.read_text('utf8')==content
    else:out.write_bytes(content.encode('utf8'))
    print('Attribution index checked.')
