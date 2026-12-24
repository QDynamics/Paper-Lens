"""Retrieve versioned *public arXiv metadata* for a fixed sample, never user text."""
import argparse,hashlib,json,re,time,gzip
from collections import defaultdict,Counter
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from xml.etree import ElementTree as ET
from field_input import HERE,sha,clean,month,papers,SETS,public_ids,split,read,dh,RECEIPT
from matched import save,fingerprint
NAME='timeline'
BASE=HERE/NAME
PLAN=BASE/'plan.json'
INDEX=BASE/'versions.jsonl.gz'
RECEIPTS=BASE/'versions.json'
BATCH=64
URL='https://export.arxiv.org/api/query'
CUTOFF='2022-11-01'
ID=re.compile(r'^\d{4}\.\d{4,5}$')
def raw(t):return ' '.join(t.split())
def pick(d):
    prior,_=split(d)
    old={r['identity']:m for r,m in zip(prior,read(RECEIPT)['panel'],strict=True)}
    refs=public_ids(d);h=papers(d,'PHX')
    exclude={'1405.7693','1508.05705'}
    probe=sorted([v for v in h.values() if v['categories'].split()[0]=='quant-ph'
        and 200704<=month(v['id'])<=201812],key=lambda w:sha('preflight'+w['id']))[:56]
    exclude.update(v['id'] for v in probe)
    c=Counter();seen=defaultdict(Counter)
    for g in SETS:
        for r in (h if g=='PHX' else papers(d,g)).values():
            seen['id'][r['id'].casefold()]+=1
            for k in ('title','abstract'):seen[k][clean(r[k])]+=1
    eligible=defaultdict(list)
    for k,r in h.items():
        p=r['id']
        labels=r['categories'].split()
        g='quantum' if labels[0]=='quant-ph' else 'cross' if 'quant-ph' in labels else 'other'
        earlier=old.get(p)
        why=('probe' if p in exclude or k=='0' else 'legacy' if not ID.fullmatch(p) or month(p)<200704 else
             'known' if p in refs else 'repeated' if seen['id'][p]>1 or any(seen[a][clean(r[a])]>1 for a in ('title','abstract')) else
             'previous' if earlier and g!='quantum' else 'overlap' if earlier and (earlier['shared'] or earlier['prior']) else None)
        if why:c[g+'/'+why]+=1;continue
        u=dict(code=p,key=k,role=g,prior=bool(earlier),expected=sha(raw(r['abstract'])))
        eligible[g].append(u)
    chosen=[]
    for g in ('quantum','cross','other'):
        ordered=sorted(eligible[g],key=lambda x:sha('sequence:split:'+x['code']))
        i=0
        for j,x in enumerate(ordered):
            if g=='other':
                if j>=9600:c['other/reserve']+=1;continue
                part='fit' if j<2800 else 'cal' if j<5800 else 'test'
            elif x['prior']:
                part='fit' if i%2==0 else 'cal'
                i+=1
            else:part='test'
            c[g+'/'+part]+=1
            chosen.append({**x,'part':part})
    assert sum(c.values())==50000 and len(chosen)==len({x['code'] for x in chosen})
    return sorted(chosen,key=lambda x:sha('sequence:retrieve:'+x['code'])),dict(c)
def plan(d,verify=True):
    rows,stats=pick(d)
    meta=dict(n=len(rows),selection=stats,batch=BATCH,order=fingerprint(rows),
              excludeFrom=CUTOFF,fields=dh(RECEIPT),endpoint=URL)
    if not verify:BASE.mkdir(exist_ok=True)
    save(PLAN,meta,verify)
    print('Timeline',len(rows),stats,flush=True)
    return rows
def chunks(n):
    for i in range(0,n,BATCH):yield i//BATCH,range(i,min(n,i+BATCH))
def file(k):return Path(NAME)/'records'/f'group-{k:04}.json'
def compact(x):return json.dumps(x,ensure_ascii=True,separators=(',',':')).encode()
def issued(ids,expected):
    ask=[]
    for p in ids:
        if not ID.fullmatch(p):raise ValueError('Unexpected arXiv identifier')
        versions=expected.get(p)
        if versions is None:ask.extend([p+'v1',p])
        else:
            for v in versions:
                assert isinstance(v,int) and 0<v<1000
                ask.append(p+'v'+str(v))
    return ask
def retrieve(ids,expected):
    names=issued(ids,expected)
    if not names:return {k:[] for k in ids}
    url=URL+'?id_list='+','.join(names)+'&max_results='+str(len(names))
    request=Request(url,headers={'User-Agent':'PaperLens/2.0 (scientific abstract provenance study, public metadata)'})
    # Single connection. Delay after every request, including errors.
    for attempt in range(4):
        try:
            with urlopen(request,timeout=70) as response:
                body=response.read(8*1024*1024)
            root=ET.fromstring(body)
            if root.tag!='{http://www.w3.org/2005/Atom}feed':raise ValueError('Unexpected Atom feed')
            out={k:{} for k in ids}
            for r in root.findall('{*}entry'):
                identifier=r.findtext('{*}id','').split('/abs/')[-1]
                m=re.fullmatch(r'(\d{4}\.\d{4,5})v(\d+)',identifier)
                if not m or m.group(1) not in out:raise ValueError('API did not return the requested identifiers')
                p=m.group(1);k=int(m.group(2))
                authors=sorted(set(sha('timeline-name:'+clean(a.findtext('{*}name','')))
                  for a in r.findall('{*}author') if clean(a.findtext('{*}name',''))))
                record=dict(version=k,date=r.findtext('{*}updated','')[:10],authors=authors,abstract=raw(r.findtext('{*}summary','')))
                if not record['date'] or not record['abstract']:raise ValueError('Incomplete metadata '+p)
                if k in out[p]:assert record==out[p][k]
                out[p][k]=record
            if not any(out.values()):raise ValueError('Empty metadata group')
            return {p:[v[k] for k in sorted(v)] for p,v in out.items()}
        except (OSError,ValueError,ET.ParseError) as e:
            print('Public metadata retry',attempt+1,type(e).__name__,getattr(e,'code',''),flush=True)
            if isinstance(e,HTTPError) and e.code==429:time.sleep(180)
            if attempt==3:raise
            time.sleep(5*2**attempt)
        finally:time.sleep(3.3)
def reason(row,records):
    if not records or records[0]['version']!=1:return 'no first version'
    if len(records)==1:return 'one version'
    a,b=records
    if not a['date']<=b['date']<CUTOFF:return 'date'
    if row['expected']!=sha(b['abstract']):return 'final abstract differs'
    if not a['authors'] or not b['authors']:return 'no authors'
    if not set(a['authors'])&set(b['authors']):return 'no common author'
    if clean(a['abstract'])==clean(b['abstract']):return 'unchanged'
    return 'ok'
def masked(row,versions):
    assert len(versions)<=2 and [r['version'] for r in versions]==sorted(set(r['version'] for r in versions))
    versions_public=[dict(version=r['version'],date=r['date'],abstract=sha(r['abstract']),
                          authors=sha('|'.join(r['authors']))) for r in versions]
    return {**row,'versions':versions_public,'status':reason(row,versions)}
def stream(d,rows,mode):
    expected={}
    if mode=='download':
        expected={x['code']:[v['version'] for v in x['versions']] for x in public()}
    for i,idx in chunks(len(rows)):
        f=d/file(i)
        keys=[rows[k]['code'] for k in idx]
        if not f.exists() and mode in ('download','collect'):
            f.parent.mkdir(exist_ok=True,parents=True)
            values=retrieve(keys,expected)
            with f.open('xb') as out:out.write(compact(values))
        data=read(f)
        assert list(data)==keys
        for k in idx:
            r=rows[k]
            yield r,data[r['code']]
        if mode in ('download','collect') and (i+1)%10==0:print('Public groups',i+1,flush=True)
def public():
    with gzip.open(INDEX,'rb') as f:yield from map(json.loads,f)
def acq(d,mode):
    rows=plan(d)
    result=[masked(r,u) for r,u in stream(d,rows,mode)]
    check=mode!='collect'
    rawdata=b''.join(compact(x)+b'\n' for x in result)
    if check or INDEX.exists():assert gzip.decompress(INDEX.read_bytes())==rawdata
    else:
        with INDEX.open('xb') as f:f.write(gzip.compress(rawdata,mtime=0))
    counts=Counter(r['status'] for r in result)
    pool=Counter(r['role']+'/'+r['part'] for r in result if r['status']=='ok')
    save(RECEIPTS,dict(plan=dh(PLAN),index=dh(INDEX),n=len(result),status=dict(counts),use=dict(pool)),check)
    print('Metadata',counts,pool,flush=True)
def cached():
    m=read(RECEIPTS)
    assert m['plan']==dh(PLAN) and m['index']==dh(INDEX)
    values=list(public())
    assert m['n']==len(values)==len({r['code'] for r in values})==read(PLAN)['n']
    assert Counter(r['status'] for r in values)==m['status']
    assert Counter(r['role']+'/'+r['part'] for r in values if r['status']=='ok')==m['use']
    assert not any(r['part']=='test' and r['prior'] for r in values)
    print('Version metadata',m['n'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('plan','collect','download','check','cached'))
    p.add_argument('cache',type=Path,nargs='?')
    a=p.parse_args()
    if a.action=='cached':cached()
    elif not a.cache:p.error('Expected local public inputs path')
    elif a.action=='plan':plan(a.cache,False)
    elif a.action=='collect' and RECEIPTS.exists():p.error('The table is already frozen')
    else:
        acq(a.cache,a.action)
        cached()
