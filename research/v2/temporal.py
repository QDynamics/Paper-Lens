"""Frozen quantum-subject controls separated by date. Only open data are requested."""
import csv,json,re,sys,urllib.parse
from pathlib import Path
from physics import get,jats,digest
from mirror import collect
from strict import QUERY as STRICT,SUBJECT,TITLE
from measure import OUT,dump
from strict_eval import table

BASE=STRICT[STRICT.index('(ABSTRACT:'):]
QUERIES={'early':BASE,'later':BASE.replace('2005-01-01 TO 2021-12-31','2022-01-01 TO 2022-10-31')}
DROP={'retraction','correction','review','editorial','letter','news','obituary','review-article','abstract','research-letter','announcement','book-review','commentary','in-brief','other','case-report'}
def eligible(doc):
    if doc.get('article-type','').lower() in DROP:return False
    meta=doc.find('./front/article-meta')
    if meta is None:return False
    title=jats(meta.find('title-group/article-title'))
    abstract=' '.join(jats(p) for p in meta.findall('abstract//p'))
    return bool(TITLE.search(title+' '+abstract) and SUBJECT.search(abstract))

def index(d):
    old=table('physics-index.csv')+table('strict-index.csv')
    ids={r['paper'] for r in old};dois={r['doi'].lower() for r in old if r['doi']}
    results=[];meta={}
    for part,query in QUERIES.items():
        position='*';seen=0;group=[]
        while position:
            arg=urllib.parse.urlencode(dict(query=query,format='json',pageSize=500,resultType='lite',cursorMark=position))
            obj=json.loads(get('search?'+arg));items=obj['resultList']['result']
            seen+=len(items)
            for r in items:
                key=r.get('pmcid') or ''
                doi=(r.get('doi') or '').lower()
                if not re.fullmatch('PMC[0-9]+',key) or key in ids or doi and doi in dois:continue
                if str(r.get('pubType','')).lower() in DROP:continue
                date=r.get('firstPublicationDate','')
                if not date or not ('2005-01-01'<=date<='2021-12-31' if part=='early' else '2022-01-01'<=date<='2022-10-31'):continue
                ids.add(key)
                if doi:dois.add(doi)
                group.append(dict(paper=key,split=part,doi=doi,year=date[:4],license='CC BY'))
            print(part,seen,'of',obj['hitCount'],'eligible new',len(group),flush=True)
            if not items or seen>=obj['hitCount']:break
            next_pos=obj.get('nextCursorMark')
            if not next_pos or next_pos==position:raise RuntimeError('Search cursor did not advance')
            position=next_pos
        assert seen==obj['hitCount'] and group
        group.sort(key=lambda r:digest(('quantum-ref:'+r['paper']).encode()))
        kept=group[:1600] if part=='early' else group
        results.extend(kept)
        meta[part]=dict(query=query,hits=seen,priorIDs=len(old),eligible=len(group),selected=len(kept))
    folder=d/'temporal'
    folder.mkdir(exist_ok=True)
    dump(folder/'index.json',results)
    dump(OUT/'temporal-search.json',meta)

if __name__=='__main__':
    d=Path(sys.argv[1])
    if not (OUT/'temporal-index.csv').exists() and not (d/'temporal/index.json').exists():index(d)
    if '--list' not in sys.argv:collect(d,'temporal','temporal-index.csv',eligible)
