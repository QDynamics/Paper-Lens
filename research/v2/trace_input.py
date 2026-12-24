"""Filter static English abstract annotations by topic and overlap before scoring."""
import argparse,collections,xml.etree.ElementTree as ET
from pathlib import Path
import trace_sources as ts,nav_sources as ns
from scan_input import previous,load,save,dh,read,overlap,ROOT,HERE,fingerprint,sha
from fresh_input import codeunits
from paragraph_score import records
NAME='trace'
BASE=HERE/NAME
PANEL=BASE/'topics.json'
FILES=['research/v2/'+s for s in ['trace_sources.py','trace_input.py','field-overlap.cjs','ledger-input.cjs']]
def signature():return {k:dh(ROOT/k) for k in FILES+['lib/prose.js']}
def group(s,t):return s if s!='train' else ('derive' if int(sha('trace:split:'+t)[0],16)<8 else 'cal')
def old(d):
    yield from previous(d)
    for r in load(d):
        for v in r['views'].values():
            for k in ('original','mixed'):yield dict(reference='historical',text=v[k])
    for r in records(d/'layout-check'/'windows.jsonl'):yield dict(reference='historical',text=r['text'])
    for part in sorted({k.split('/')[1] for k in ns.FILES if k.startswith('data/')}):
        for _,rows in ns.figures(d,part):
            yield dict(reference='historical',text=' '.join(r['Clause Text'].strip() for r in rows))
    with ns.corpus(d) as z:
        for r in ns.meta(z):
            data=z.read('mulms_corpus/xmi/'+r['name']+'.xmi')
            assert len(data)<12_000_000 and b'<!DOCTYPE' not in data
            txt=[x.attrib['sofaString'] for x in ET.fromstring(data) if 'sofaString' in x.attrib]
            assert txt
            for t in txt:yield dict(reference='historical',text=t)
def validity(x):
    t=x['text'];y=x['label'];a=x['ai_char_intervals']
    if not all(0<=i<j<=len(t) for i,j in a):return 'bounds'
    if any(i[1]>j[0] for i,j in zip(a,a[1:])):return 'order'
    if not ((y=='human' and not a) or (y=='mixed' and 0<sum(j-i for i,j in a)<len(t))
            or (y=='ai' and a==[[0,len(t)]])):return 'label'
    return None
def rows(d):
    for part in ts.FILES:
        for i,v in ts.entries(d,part):
            key=part+':'+str(i)
            t=sha('trace:topic:'+v['topic_id'])
            label=v['label']
            yield dict(key=key,part=group(part,t),label=label,condition=v['prompt_type'] or 'original',topic=t,
                  hash=sha(v['text']),order=sha('trace:order:'+key),invalid=validity(v)),v
def prepare(d,check):
    ts.get(d,'check')
    t={};items=list(rows(d));c=collections.Counter()
    for v,_ in items:
        o=t.setdefault(v['topic'],dict(id=len(t)+1,part=v['part'],first={}))
        assert o['part']==v['part']
        key=v['label']
        o['first'][key]=min(o['first'].get(key,v['order']),v['order'])
    assert len(t)==1786 and len(items)==4836
    z=overlap(((t[r['topic']]['id'],x['text']) for r,x in items),old(d))
    prior=set(z['earlier']);dup=set(z['other'])
    for meta,_ in items:
        a=t[meta['topic']]
        k=a['id']
        meta['owner']=k
        meta['reason']=('prior' if k in prior else 'shared' if k in dup else
                        'variant' if meta['order']!=a['first'][meta['label']] else meta['invalid'] or 'ok')
        c[meta['part']+'/'+meta['reason']]+=1
    summary=dict(topics=len(t),previous=z['previous'],prior=len(prior),common=len(dup),counts=dict(c))
    BASE.mkdir(exist_ok=True)
    save(PANEL,dict(sources=fingerprint(ts.FILES),code=signature(),screen=z,summary=summary,rows=[r for r,_ in items]),check)
    print(summary,dh(PANEL),flush=True)
def panel():
    a=read(PANEL)
    assert a['sources']==fingerprint(ts.FILES) and a['code']==signature()
    assert len(a['rows'])==4836 and len({r['key'] for r in a['rows']})==4836
    t={};selections=set()
    for r in a['rows']:
        assert t.setdefault(r['owner'],(r['topic'],r['part']))==(r['topic'],r['part'])
        if r['reason']=='ok':
            assert not r['invalid'] and (r['owner'],r['label']) not in selections
            selections.add((r['owner'],r['label']))
    assert len(t)==len({x[0] for x in t.values()})==1786
    return a['rows']
def included(d):
    for (meta,v),k in zip(rows(d),panel(),strict=True):
        assert all(k[b]==h for b,h in meta.items())
        if k['reason']!='ok':continue
        t=v['text'];bounds=[[codeunits(t[:i]),codeunits(t[:j])] for i,j in v['ai_char_intervals']]
        yield {p:k[p] for p in ('key','owner','part','label','condition','hash')},t,bounds
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('--check',action='store_true')
    a=p.parse_args()
    prepare(a.root,a.check)
    panel()
