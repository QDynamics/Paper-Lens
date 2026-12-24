"""External evaluation of clause-to-panel navigation. No verdict about what a figure shows."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
import numpy as np
from nav_sources import figures,dh,save,read,ROOT,HERE,BASE,LEDGER
from matched import fingerprint
from fresh_input import codeunits
CODES=['lib/'+name+'.js' for name in ['typesetting','structure','prose','section-scope','figure-spans','figures']]
CODES+=['research/v2/'+name for name in ('nav-span.cjs','nav_sources.py','nav_panel.py')]
METHODS=['explicit','previous','direct','near','one','both','nearest','guarded','single','anaphora','next']
def code():return {name:dh(ROOT/name) for name in CODES}
def raw(d,part):
    for paper,rows in figures(d,part):
        ps=None;chunks=[];spans=[];at=0;skip=0;other=set()
        for idx,r in enumerate(rows):
            if not r['Headings'].strip().lower().startswith('results'):continue
            s=r['Clause Text'].strip()
            if not s:skip+=1;continue
            p=r['Paragraph']
            if ps is not None:
                gap='\n\n' if ps!=p else ' '
                chunks.append(gap);at+=len(gap)
            target=set()
            for k in (r['fig_spans'] or '').lower().split('|'):
                if not k:continue
                m=re.fullmatch(r'f?(\d+[a-z]?)',k.strip())
                if m:target.add(m[1])
                else:other.add(k)
            spans.append(dict(id=idx,start=at,end=at+codeunits(s),key=sorted(target)))
            chunks.append(s);at=spans[-1]['end'];ps=p
        yield dict(paper=paper,text=''.join(chunks),spans=spans,empty=skip,unknown=sorted(other),all=len(rows))
def assess(row,results):
    raw=row.pop('text')
    u=raw.encode('utf-16-le')
    row['source']=hashlib.sha256(raw.encode()).hexdigest()
    row['windows']=len(results)
    assert all(a['end']<=b['start'] for a,b in zip(results,results[1:]))
    for v in row['spans']:
        hits=[]
        for i,r in enumerate(results):
            a=max(v['start'],r['start']);b=min(v['end'],r['end'])
            if a>=b:continue
            common=sum(c.isalnum() for c in u[a*2:b*2].decode('utf-16-le'))
            if common:hits.append((common,i))
        ix=max(hits,key=lambda x:x[0])[1] if hits else None
        v['sentence']=ix
        v['split']=len(hits)>1
        v['methods']=[sorted(set(results[ix][k])) if ix is not None else [] for k in METHODS]
    return row
def calculate(d,part):
    records=list(raw(d,part))
    result=subprocess.run(['node',str(HERE/'nav-span.cjs')],input=b''.join((json.dumps(r['text'])+'\n').encode() for r in records),capture_output=True)
    if result.returncode:raise RuntimeError(result.stderr.decode(errors='replace')[:1600])
    return [assess(v,json.loads(q)) for v,q in zip(records,result.stdout.splitlines(),strict=True)]
def extract(tags,view):
    if view=='named':return {v for v in tags if v[-1].isalpha()}
    if view=='figures':return {v.rstrip('abcdefghijklmnopqrstuvwxyz') for v in tags}
    return set(tags)
def scores(doc,m,view):
    tp=fp=fn=empty=noRef=irrelevant=wrong=0
    for x in doc['spans']:
        a=extract(x['key'],view);b=extract(x['methods'][m],view)
        tp+=len(a&b);fp+=len(b-a);fn+=len(a-b)
        empty+=not a
        noRef+=bool(b) and not a
        irrelevant+=bool(a) and bool(b) and not a&b
        wrong+=sum(bool(extract([t],'figures')&extract(a,'figures')) for t in b-a)
    return [tp,fp,fn,empty,noRef,irrelevant,wrong]
def f1(t):
    a,b,c=t[...,0],t[...,1],t[...,2]
    return 2*a/np.maximum(1,2*a+b+c)
def metrics(x):
    tp,fp,fn,empty,extra,other,similar=x.sum(axis=0).tolist()
    return dict(tp=tp,fp=fp,fn=fn,null=empty,onNull=extra,other=other,sameNumber=similar,
                precision=tp/max(tp+fp,1),recall=tp/max(tp+fn,1),f1=float(f1(x.sum(axis=0))))
def report(rows):
    out={'articles':len(rows),'records':sum(len(r['spans']) for r in rows),
         'empty':sum(r['empty'] for r in rows),'unparsed':sum(x['sentence'] is None for r in rows for x in r['spans']),
         'split':sum(x['split'] for r in rows for x in r['spans']),'unknown':[x for r in rows for x in r['unknown']]}
    n=len(rows);rng=np.random.default_rng(23035)
    boot=rng.integers(0,n,(10000,n))
    for view in ['full','named','figures']:
        out[view]={}
        a=np.array([[scores(r,i,view) for r in rows] for i in range(len(METHODS))])
        vals=f1(a[:,boot].sum(axis=2))
        for i,k in enumerate(METHODS):
            result=metrics(a[i])
            result['byPaper']={r['paper']:arr.tolist() for arr,r in zip(a[i],rows)}
            result['ci']=np.quantile(vals[i],[.025,.975]).tolist()
            for j,ref in enumerate(METHODS[:3]):
                result['vs'+ref]=[result['f1']-float(f1(a[j].sum(axis=0))),*np.quantile(vals[i]-vals[j],[.025,.975]).tolist()]
            out[view][k]=result
    return out
def choose(stats):
    score=stats['full']
    choices=[m for m in METHODS[3:] if score[m]['precision']>=score['explicit']['precision']-.10]
    return max(choices or ['direct'],key=lambda m:score[m]['f1'])
def location(tag):return BASE/('panel-'+tag+'.json')
def shingles(rows):
    out=set()
    for r in rows:
        t=re.findall('[a-z0-9]+',r['text'].lower())
        out.update(tuple(t[i:i+18]) for i in range(len(t)-17))
    return out
def incremental(rows,ref,sel):
    correct=wrong=0
    for r in rows:
        for s in r['spans']:
            extra=set(s['methods'][METHODS.index(sel)])-set(s['methods'][METHODS.index(ref)])
            correct+=len(extra&set(s['key']))
            wrong+=len(extra-set(s['key']))
    return [correct,wrong]
def run(tag,folder=None):
    dest=location(tag)
    if tag=='test':
        dev=read(location('development'))
        assert code()==dev['code'] and dh(LEDGER)==dev['ledger']
        if folder:assert not shingles(raw(folder,'train+dev'))&shingles(raw(folder,'test'))
    if folder:rows=calculate(folder,'train+dev' if tag=='development' else 'test')
    else:rows=read(dest)['rows']
    assert len(rows)==(14 if tag=='development' else 6)
    assert all(r['spans'] for r in rows)
    if tag=='test':
        assert not {r['source'] for r in rows}&{r['source'] for r in dev['rows']}
    stats=report(rows)
    sel=choose(stats) if tag=='development' else dev['selected']
    primary=stats['full'];focus=primary[sel];base=primary['explicit']
    eligible=focus['f1']>base['f1'] and focus['precision']>=base['precision']-.10
    return dict(code=code(),ledger=dh(LEDGER),rows=rows,stats=stats,selected=sel,eligible=eligible,
                 additions={m:incremental(rows,m,sel) for m in ['explicit','previous','direct']},
                 dev=dh(location('development')) if tag=='test' else None,items=fingerprint(rows))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('part',choices=['development','test'])
    p.add_argument('cache',type=Path,nargs='?')
    p.add_argument('--check',action='store_true')
    p.add_argument('--pilot',action='store_true')
    a=p.parse_args()
    if a.pilot:assert a.part=='development'
    obj=run(a.part,a.cache)
    if not a.pilot:save(location(a.part),obj,a.check)
    print('Selected',obj['selected'],'accepted',obj['eligible'],'records',obj['stats']['records'],'unparsed',obj['stats']['unparsed'],'unknown',obj['stats']['unknown'])
    for m,x in obj['stats']['full'].items():print(m,' '.join(f'{x[k]:.4f}' for k in ['precision','recall','f1']),x['tp'],x['fp'],x['fn'])
