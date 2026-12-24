"""Fresh CC BY candidates for a modern, matched-input scientific writing stress test."""
import argparse
import csv
import json
import re
import urllib.parse
from pathlib import Path
from measure import OUT,dump
from physics import get,digest
from mirror import collect
from temporal import DROP,eligible,QUERIES
from strict_eval import table

FOLDER='matched'
SEARCH=OUT/'matched-search.json'
INDEX=OUT/'matched-index.csv'

def search(folder):
    query=QUERIES['early']
    prior=sum((table(s+'-index.csv') for s in ['physics','strict','temporal']),[])
    pmc={r['paper'] for r in prior}
    doi={r['doi'].casefold() for r in prior if r['doi']}
    results=[]
    position='*'
    seen=0
    while position:
        url=urllib.parse.urlencode(dict(query=query,format='json',pageSize=500,resultType='lite',cursorMark=position))
        obj=json.loads(get('search?'+url));items=obj['resultList']['result']
        seen+=len(items)
        for r in items:
            key=r.get('pmcid') or ''
            number=(r.get('doi') or '').casefold()
            date=r.get('firstPublicationDate','')
            if not re.fullmatch('PMC[0-9]+',key) or key in pmc or number and number in doi:continue
            if not '2005-01-01'<=date<='2021-12-31' or str(r.get('pubType','')).lower() in DROP:continue
            pmc.add(key)
            if number:doi.add(number)
            results.append(dict(paper=key,doi=number,year=date[:4],license='CC BY',split='matched'))
        print('Retrieved candidates',seen,'of',obj['hitCount'],len(results),'new',flush=True)
        if not items or seen>=obj['hitCount']:break
        previous=position
        position=obj.get('nextCursorMark')
        if position==previous:raise RuntimeError('Repeated cursor')
    if seen!=obj['hitCount'] or not results:raise ValueError('Incomplete source search')
    results.sort(key=lambda z:digest(('notes-v1:'+z['paper']).encode()))
    kept=results[:320]
    folder.mkdir(exist_ok=True,parents=True)
    dump(folder/'index.json',kept)
    stats=dict(query=query,returned=seen,previous=len(prior),eligible=len(results),fixed=len(kept))
    if SEARCH.exists():assert stats==json.loads(SEARCH.read_bytes())
    else:dump(SEARCH,stats)

def materialize(d):
    if not INDEX.exists() and not (d/FOLDER/'index.json').exists():search(d/FOLDER)
    collect(d,FOLDER,INDEX.name,eligible)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    args=p.parse_args()
    materialize(args.cache)
