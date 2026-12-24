"""Prospective domain-only stress check. Candidates and failures are never replaced."""
from pathlib import Path
import csv
import json
import re
import sys
import urllib.parse
from physics import HERE,get,digest,jats
from mirror import collect
from measure import dump,OUT

TITLE=re.compile(r'\b(?:quantum|qubits?)\b',re.I)
SUBJECT=re.compile(r'\b(?:qubits?|entangle\w*|decoheren\w*|quantum[- ](?:sensing|control|information|simulat\w*|metrolog\w*|comput\w*|gates?|memory|memories|teleportation|coherence|optics|error correction|circuits?|interference|measurements?)|coherent control)\b',re.I)
QUERY='(TITLE:"quantum" OR TITLE:qubit*) AND (ABSTRACT:qubit* OR ABSTRACT:entangle* OR ABSTRACT:decoheren* OR ABSTRACT:"quantum sensing" OR ABSTRACT:"quantum control" OR ABSTRACT:"quantum information" OR ABSTRACT:"quantum simulation" OR ABSTRACT:"quantum metrology" OR ABSTRACT:"quantum computing" OR ABSTRACT:"quantum gate" OR ABSTRACT:"quantum memory" OR ABSTRACT:"quantum teleportation" OR ABSTRACT:"quantum coherence" OR ABSTRACT:"quantum optics" OR ABSTRACT:"quantum error correction" OR ABSTRACT:"quantum circuit" OR ABSTRACT:"quantum interference" OR ABSTRACT:"quantum measurement" OR ABSTRACT:"coherent control") AND FIRST_PDATE:[2005-01-01 TO 2021-12-31] AND OPEN_ACCESS:Y AND IN_EPMC:Y AND HAS_FT:Y AND LANG:eng AND LICENSE:"cc by"'
def qualifies(doc):
    if doc.get('article-type') in ('retraction','correction','editorial','letter','news','obituary'):return False
    meta=doc.find('./front/article-meta')
    if meta is None:return False
    title=jats(meta.find('title-group/article-title'))
    abstract=' '.join(jats(p) for p in meta.findall('abstract//p'))
    return bool(TITLE.search(title) and SUBJECT.search(abstract))

def index(root):
    with (OUT/'physics-index.csv').open(encoding='utf8') as f:old=list(csv.DictReader(f))
    skip=set(x['paper'] for x in old)
    dois=set(x['doi'].lower() for x in old if x['doi'])
    selected=[]
    cursor='*'
    count=0
    while cursor:
        query=urllib.parse.urlencode(dict(query=QUERY,format='json',pageSize=500,resultType='lite',cursorMark=cursor))
        data=json.loads(get('search?'+query))
        rows=data['resultList']['result']
        count+=len(rows)
        for r in rows:
            p,doi=r.get('pmcid',''),r.get('doi','').lower()
            if not re.fullmatch('PMC[0-9]+',p) or p in skip or doi and doi in dois:continue
            if not TITLE.search(r.get('title','')):continue
            if r.get('pubType','').lower() in ['retraction','correction']:continue
            skip.add(p)
            if doi:dois.add(doi)
            selected.append(dict(paper=p,doi=doi,year=r.get('pubYear',''),license='CC BY',split='strict'))
        print('Public search',count,'of',data['hitCount'],'eligible',len(selected),flush=True)
        if not rows or count>=data['hitCount']:break
        nxt=data.get('nextCursorMark')
        if not nxt or nxt==cursor:raise RuntimeError('Incomplete search')
        cursor=nxt
    assert count==data['hitCount'] and selected
    selected.sort(key=lambda r:digest(('strict:'+r['paper']).encode()))
    directory=root/'strict'
    directory.mkdir(exist_ok=True)
    dump(directory/'index.json',selected[:1000])
    dump(OUT/'strict-search.json',dict(query=QUERY,hits=count,eligible=len(selected),retained=min(1000,len(selected))))

if __name__=='__main__':
    d=Path(sys.argv[1])
    if not (OUT/'strict-index.csv').exists() and not (d/'strict/index.json').exists():index(d)
    if '--list' not in sys.argv:collect(d,'strict','strict-index.csv',qualifies)
