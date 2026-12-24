"""Independent public article set. The released index is authoritative. No text leaves this computer."""
import argparse
from pathlib import Path
import json,re,urllib.parse
from physics import HERE,digest,get
from measure import dump
from strict_eval import table
from mirror import collect
from temporal import DROP

EXTRA=HERE/'measurement'
INDEX=EXTRA/'index.csv'
QUERIES={
 'optics':'(TITLE:photonic* OR TITLE:resonator* OR TITLE:"optical cavity" OR TITLE:"optical fiber" OR TITLE:"optical fibre" OR TITLE:"nonlinear optical" OR TITLE:nanophotonic* OR TITLE:waveguide*)',
 'devices':'(TITLE:qubit* OR TITLE:"quantum dot" OR TITLE:"quantum dots" OR TITLE:"single photon" OR TITLE:"spin transport" OR TITLE:magnetomet* OR TITLE:interferomet* OR TITLE:"quantum efficiency" OR TITLE:"quantum well" OR TITLE:superconduct*)',
}
BASE=' AND (ABSTRACT:efficiency OR ABSTRACT:voltage OR ABSTRACT:frequency OR ABSTRACT:power OR ABSTRACT:loss OR ABSTRACT:temperature OR ABSTRACT:linewidth OR ABSTRACT:sensitivity OR ABSTRACT:resolution OR ABSTRACT:lifetime OR ABSTRACT:coupling) AND FIRST_PDATE:[2012-01-01 TO 2022-10-31] AND OPEN_ACCESS:Y AND IN_EPMC:Y AND HAS_FT:Y AND LANG:eng AND LICENSE:"cc by"'
def older():
    return [v for name in ('physics','strict','temporal','matched') for v in table(name+'-index.csv')]
def eligible(doc):
    return doc.get('article-type','').lower() not in DROP and doc.find('./front/article-meta/abstract//p') is not None

def build_index(d,*,history=older,queries=QUERIES,extra=EXTRA,folder='measurement',seed='instrument-paper:',limit=700):
    rows=history()
    used={r['paper'] for r in rows}
    seen={r['doi'].lower() for r in rows if r['doi']}
    records=[];meta={}
    for tag,part in queries.items():
        query=part+BASE
        cursor='*';total=0;group=[];raw_ids=set();counts=[]
        while cursor:
            search=urllib.parse.urlencode(dict(query=query,format='json',pageSize=1000,resultType='lite',cursorMark=cursor))
            result=json.loads(get('search?'+search))
            batch=result['resultList']['result']
            total+=len(batch)
            counts.append(result['hitCount'])
            for r in batch:
                raw_ids.add((r['source'],r['id']))
                key=r.get('pmcid') or '';doi=(r.get('doi') or '').lower()
                if not re.fullmatch('PMC[0-9]+',key) or key in used or doi and doi in seen:continue
                date=r.get('firstPublicationDate') or ''
                if not ('2012-01-01'<=date<='2022-10-31') or str(r.get('pubType','')).lower() in DROP:continue
                used.add(key)
                if doi:seen.add(doi)
                group.append(dict(paper=key,doi=doi,year=date[:4],split=tag,license='CC BY'))
            print(tag,total,'distinct',len(raw_ids),'of',result['hitCount'],'initial',len(group),flush=True)
            if len(raw_ids)>=result['hitCount'] or not batch:break
            nxt=result.get('nextCursorMark')
            if not nxt or nxt==cursor:break
            cursor=nxt
        assert len(set(counts))==1 and len(raw_ids)==result['hitCount'] and group
        group.sort(key=lambda r:digest((seed+r['paper']).encode()))
        selected=group[:limit]
        records.extend(selected)
        meta[tag]=dict(query=query,hits=len(raw_ids),rows=total,pageCounts=counts,eligible=len(group),chosen=len(selected),
                       selectedIds=digest(('\n'.join(r['paper'] for r in selected)).encode()))
    (d/folder).mkdir(parents=True,exist_ok=True)
    extra.mkdir(exist_ok=True)
    dump(extra/'search.json',meta)
    dump(d/folder/'index.json',records)

def validate(*,history=older,queries=QUERIES,extra=EXTRA):
    rows=table(extra/'index.csv')
    meta=json.loads((extra/'search.json').read_bytes())
    for tag,part in queries.items():
        sample=[r for r in rows if r['split']==tag]
        assert len(sample)==meta[tag]['chosen'] and meta[tag]['query']==part+BASE
        assert digest(('\n'.join(r['paper'] for r in sample)).encode())==meta[tag]['selectedIds']
    for k in ('doi','paper'):
        current=[v[k].lower() for v in rows if v[k]]
        assert len(current)==len(set(current)) and not set(current)&{v[k].lower() for v in history() if v[k]}
    for r in rows:
        if r['status']=='ok':
            assert r['license']=='CC BY' and re.fullmatch('[0-9a-f]{64}',r['sha256'])
    print('Checked',len(rows),'selected and',sum(r['status']=='ok' for r in rows),'available papers')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',nargs='?',type=Path)
    p.add_argument('--select',action='store_true')
    p.add_argument('--cached',action='store_true')
    args=p.parse_args()
    if args.cached:
        if args.path or args.select:p.error('No source path with --cached')
        validate()
    else:
        if not args.path:p.error('Provide the public cache path')
        if args.select:
            if INDEX.is_file() or (args.path/'measurement'/'index.json').exists():p.error('Selection already frozen')
            build_index(args.path)
        else:
            if not INDEX.is_file() and not (args.path/'measurement'/'index.json').exists():p.error('The fixed source list is missing')
            collect(args.path,'measurement',INDEX,eligible)
            validate()
