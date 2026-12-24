"""New quantum-physics revision challenge. Only public identifier and date queries go online."""
import argparse,calendar,datetime,json,re,time
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from xml.etree import ElementTree as ET
from collections import Counter
from pathlib import Path
from timeline_sources import (HERE,URL,CUTOFF,compact,sha,chunks,read,dh,save,retrieve,
    clean,public,public_ids,papers,SETS,fingerprint)
NAME='quantum-revisions'
DEST=HERE/NAME
POOL=DEST/'pool.json'
CAT=DEST/'versions.json'
OMIT={'2004.00178','2004.00211','2004.00220','2004.00250','2004.00301','2004.00323','2004.00352','2004.00395'}
def months():
    for year in range(2019,2022):
        for m in (1,4,7,10):
            low=datetime.date(year,m,1)
            high=datetime.date(year,m+2,calendar.monthrange(year,m+2)[1])
            yield low,high
def period(low,high):
    q=f'cat:quant-ph AND submittedDate:[{low:%Y%m%d}0000 TO {high:%Y%m%d}2359]'
    return URL+'?'+urlencode(dict(search_query=q,start=0,max_results=120,sortBy='submittedDate',sortOrder='ascending'))
def fetch(url):
    req=Request(url,headers={'User-Agent':'PaperLens/2.0 (public metadata, abstract revision study)'})
    for i in range(4):
        try:
            with urlopen(req,timeout=65) as f:
                root=ET.fromstring(f.read(8*1024*1024))
            out=[]
            for entry in root.findall('{*}entry'):
                tag=entry.findtext('{*}id','').split('/abs/')[-1]
                m=re.fullmatch(r'(\d{4}\.\d{4,5})v(\d+)',tag)
                assert m
                out.append(dict(code=m[1],version=int(m[2]),posted=entry.findtext('{*}published','')[:10],
                    date=entry.findtext('{*}updated','')[:10],primary=entry.find('{*}primary_category').attrib['term']))
            if len(out)!=120:raise ValueError('Unexpected group size')
            return out
        except (OSError,ValueError,ET.ParseError) as e:
            if i==3:raise
            print('Retry',type(e).__name__,flush=True)
            time.sleep(180 if getattr(e,'code',0)==429 else 5*2**i)
        finally:time.sleep(3.3)
def sample(d):
    groups=[]
    for i,(low,high) in enumerate(months()):
        url=period(low,high)
        f=d/NAME/'search'/f'{i+1:02d}.json'
        if not f.exists():
            x=fetch(url)
            f.parent.mkdir(exist_ok=True,parents=True)
            with f.open('xb') as h:h.write(compact(x))
        rows=read(f)
        assert len(rows)==120 and all(low.isoformat()<=r['posted']<=high.isoformat() for r in rows)
        print('Quarter',i+1,'records',len(rows),flush=True)
        groups.append(dict(url=url,rows=rows))
    DEST.mkdir(exist_ok=True)
    save(POOL,groups,False)
def proposed(d):
    past=public_ids(d)|{r['code'] for r in public()}
    for g in SETS:past.update(r['id'] for r in papers(d,g).values())
    items=[]
    why=Counter()
    dataset=read(POOL)
    assert len(dataset)==12
    seen=set()
    for x,(low,high) in zip(dataset,months(),strict=True):
        assert x['url']==period(low,high) and len(x['rows'])==120
        for r in x['rows']:
            p=r['code']
            assert low.isoformat()<=r['posted']<=high.isoformat()
            assert p not in seen
            seen.add(p)
            k=('probe' if p in OMIT else 'already studied' if p in past else 'secondary' if r['primary']!='quant-ph'
                else 'one version' if r['version']<=1 else 'date' if r['date']>=CUTOFF else 'try')
            why[k]+=1
            if k=='try':items.append(r)
    assert {r['code'] for r in dataset[5]['rows'][:8]}==OMIT
    assert len(items)==why['try'] and len(seen)==1440 and why['probe']==len(OMIT)
    print('Query selection',dict(why),flush=True)
    return items,dict(why)
def path(i):return Path(NAME)/'records'/f'group-{i:04d}.json'
def source_files():
    for i,_ in chunks(read(CAT)['selection']['try']):yield path(i)
def metadata(d,pool,allow=False):
    for i,idx in chunks(len(pool)):
        keys=[pool[j]['code'] for j in idx]
        expected={pool[j]['code']:[1,pool[j]['version']] for j in idx}
        f=d/path(i)
        if not f.exists() and allow:
            f.parent.mkdir(exist_ok=True,parents=True)
            inputs=retrieve(keys,expected)
            with f.open('xb') as h:h.write(compact(inputs))
        raw=read(f)
        assert list(raw)==keys
        for j in idx:
            r=pool[j]
            yield r,raw[r['code']]
def stream(d):
    for f in source_files():
        yield from read(d/f).items()
TOPIC=re.compile(r'\b(?:crypt\w*|key\s+(?:agreemen\w*|distribution|exchange)|qkd|eavesdrop\w*|attack\w*|secret\w*|secure\w*|securit\w*|privacy|password\w*|factori\w*|shor|prime factor\w*|discrete log\w*|decryp\w*|encryp\w*|rsa|hardness|patient\w*|clinical\w*|therap\w*|infect\w*|viru\w*|biolog\w*|protein\w*|molecul\w* biology|medical\w*|pathogen\w*|vaccine\w*|tumo\w*|cancer|diagnos\w*|disease\w*)\b',re.I)
def receipt(r,x):
    if len(x)!=2 or [a['version'] for a in x]!=[1,r['version']]:return 'unavailable'
    a,b=x
    if not a['date']<=b['date']==r['date']<CUTOFF:return 'other date'
    if not set(a['authors'])&set(b['authors']):return 'authors'
    if any(TOPIC.search(t['abstract']) for t in x):return 'topic'
    if clean(a['abstract'])==clean(b['abstract']):return 'unchanged'
    return 'ok'
def collect(d,mode):
    if mode=='collect':sample(d)
    rows,selection=proposed(d)
    index=[]
    for r,x in metadata(d,rows,mode!='check'):
        index.append(dict(code=r['code'],version=r['version'],record=fingerprint(x),
             reason=receipt(r,x),abstracts=[sha(a['abstract']) for a in x]))
    counts=Counter(r['reason'] for r in index)
    save(CAT,dict(source=dh(POOL),selection=selection,counts=dict(counts),papers=index),mode!='collect')
    print('Acquired',len(index),counts,flush=True)
def verify():
    z=read(CAT)
    assert z['source']==dh(POOL)
    assert sum(z['selection'].values())==1440 and z['selection']['try']==len(z['papers'])
    assert Counter(r['reason'] for r in z['papers'])==z['counts']
    assert len(z['papers'])==len({r['code'] for r in z['papers']})
    return z['papers']
def eligible(d):
    for v,(p,x) in zip(verify(),stream(d),strict=True):
        assert v['code']==p and v['record']==fingerprint(x)
        if v['reason']=='ok':
            yield v,x[0]['abstract'],x[-1]['abstract'],set(x[0]['authors'])|set(x[-1]['authors'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['collect','check','download','cached'])
    p.add_argument('source',type=Path,nargs='?')
    a=p.parse_args()
    if a.action=='collect' and CAT.exists():p.error('Sample already frozen')
    if a.action!='cached':
        if not a.source:p.error('Missing public cache')
        collect(a.source,a.action)
    print('Revision metadata',len(verify()))
