"""Sample one physics continuation per historical paper before scoring."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
from collections import Counter
from nav_panel import BASE,ROOT,HERE,save,dh,read,fingerprint,location
from scan_transfer import full
from measure import rate
SELECT=BASE/'physics.json'
MARK=BASE/'physics-labels.json'
REPORT=BASE/'continuations.json'
def each(d):
    for row,v in full(d):
        if row['group']=='strict':yield row['owner'],v['text']
def emit(stream,**obj):
    stream.write(json.dumps(obj,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
def perform(f):
    f.seek(0)
    with tempfile.TemporaryFile() as out:
        subprocess.run(['node',str(HERE/'nav-physics.cjs')],stdin=f,stdout=out,check=True)
        out.seek(0)
        return list(map(json.loads,out))
def select(d,check):
    rows=[]
    with tempfile.TemporaryFile() as f:
        for article,text in each(d):
            rows.append((article,fingerprint(text)))
            emit(f,text=text)
        options=perform(f)
    assert len(set(rows))==len(rows)==905
    candidates=[]
    for (paper,body),values in zip(rows,options,strict=True):
        for pick in values:
            order=fingerprint(['nav35',paper,pick['at']['start']])
            candidates.append(dict(order=order,paper=paper,digest=body,pick=pick))
    chosen=[];seen=set()
    for panels in [True,False]:
        pool=[v for v in candidates if bool(v['pick']['panel'])==panels]
        count=0
        for v in sorted(pool,key=lambda y:y['order']):
            if v['paper'] not in seen:
                chosen.append(v);seen.add(v['paper']);count+=1
                if count==32:break
    package=dict(archive=fingerprint(rows),papers=len(rows),options=len(candidates),
        potential=len({v['paper'] for v in candidates}),picks=chosen,parser=dh(HERE/'nav-physics.cjs'),
        reference=dh(location('development')))
    save(SELECT,package,check)
    print(len(chosen),'from',package['potential'],'articles',package['options'],'choices',dh(SELECT))
def materials(d):
    texts={p:t for p,t in each(d)}
    for i,v in enumerate(read(SELECT)['picks']):
        t=texts[v['paper']]
        assert fingerprint(t)==v['digest']
        yield i+1,v['pick'],t
def label():
    a=read(MARK)
    assert a['source']==dh(SELECT)
    assert a['method']==dh(location('development'))
    assert all(c in 'YNU' for c in a['labels']) and len(a['labels'])==len(read(SELECT)['picks'])
    return a['labels']
def test(d):
    tags=label()
    plan=read(location('development'))
    assert plan['code']['lib/figure-spans.js']==dh(ROOT/'lib/figure-spans.js')
    with tempfile.TemporaryFile() as f:
        for _,pick,text in materials(d):emit(f,text=text,pick=pick,style=plan['selected'])
        return perform(f)
def report(scored,check):
    tags=label()
    count={'panel':Counter(),'figure':Counter(),'all':Counter()}
    for key,r,v in zip(tags,scored,read(SELECT)['picks'],strict=True):
        p=v['pick'];ref=p['number']+p['panel']
        for group in ['all','panel' if p['panel'] else 'figure']:
            c=count[group];c[key]+=1
            if r['links']:
                c['offers']+=1
                c['newLinks']+=sum(x!=ref for x in r['links'])
            if ref in r['links']:c['linked'+key]+=1
    for c in count.values():
        yes=c['linkedY'];no=c['linkedN'];unk=c['linkedU']
        c['recall']=rate(yes,c['Y'])
        c['false']=rate(no,c['N'])
        c['precision']=rate(yes,yes+no)
        c['low']=rate(yes,yes+no+unk)
        c['high']=rate(yes+unk,yes+no+unk)
    save(REPORT,dict(labels=dh(MARK),test=dh(location('test')),decisions=scored,counts=count),check)
    print(json.dumps(count['all']))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',nargs='?',type=Path)
    p.add_argument('--check',action='store_true')
    p.add_argument('--sample',action='store_true')
    a=p.parse_args()
    if a.cache:select(a.cache,a.check)
    if not a.sample:report(test(a.cache) if a.cache else read(REPORT)['decisions'],a.check)
