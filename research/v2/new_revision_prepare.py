"""Select by article, date, repetition, length and clear version changes before writing."""
import argparse,subprocess,json
from pathlib import Path
from collections import Counter
from new_revision_source import DEST,NAME,CAT,HERE,read,dh,save,sha,fingerprint,eligible,compact
from timeline_prepare import before,overlap,records,ROOT
from timeline_sources import file as preceding,chunks,PLAN

SCREEN=DEST/'sample.json'
def scripts():
    return {k:dh(ROOT/k) for k in ['research/v2/new_revision_source.py','research/v2/new_revision_prepare.py',
        'research/v2/new-revision-filter.cjs','research/v2/field-overlap.cjs','research/v2/field-windows.cjs',
        'lib/structure.js','lib/prose.js','lib/version-words.js','lib/signals.js']}
def earlier(d):
    yield from before(d,set())
    for r in records(d/'timeline'/'windows.jsonl'):
        yield dict(reference='historical',text=r['text'])
    for i,_ in chunks(read(PLAN)['n']):
        for group in read(d/preceding(i)).values():
            for v in group:yield dict(reference='historical',text=v['abstract'])
def screen(d,check):
    rows=list(eligible(d))
    def items():
        for i,(_,a,b,_) in enumerate(rows,1):
            yield i,a
            yield i,b
    z=overlap(items(),earlier(d))
    old=set(z['earlier']);same=set(z['other'])
    blob=b''.join(compact([a,b])+b'\n' for _,a,b,_ in rows)
    parsed=subprocess.run(['node',str(HERE/'new-revision-filter.cjs')],input=blob,
        check=True,stdout=subprocess.PIPE).stdout.splitlines()
    counts=Counter()
    materials=[]
    for i,((rec,first,last,authors),y) in enumerate(zip(rows,parsed,strict=True),1):
        y=json.loads(y)
        reason='history' if i in old else 'shared' if i in same else y.pop('skip') or 'ok'
        counts[reason]+=1
        key=rec['code']
        materials.append(dict(code=key,version=rec['version'],fingerprint=fingerprint([first,last]),reason=reason,
                  order=sha('new-draft:20261223:'+key),windows=y))
    materials.sort(key=lambda r:r['order'])
    n=0
    for r in materials:
        if r['reason']=='ok':
            n+=1;r['number']=n
    save(SCREEN,dict(source=dh(CAT),methods=scripts(),examined=z['candidates'],earlier=z['previous'],
        counts=dict(counts),eligible=n,selected=min(n,60),records=materials),check)
    print('Public quantum abstract sample',dict(counts),min(n,60),dh(SCREEN),flush=True)
def check_screen():
    v=read(SCREEN)
    assert v['source']==dh(CAT) and v['methods']==scripts()
    assert len({r['code'] for r in v['records']})==len(v['records'])==sum(v['counts'].values())
    assert v['counts']==Counter(r['reason'] for r in v['records'])
    rows=[r for r in v['records'] if r['reason']=='ok']
    assert len(rows)==v['counts']['ok']==v['eligible'] and min(len(rows),60)==v['selected']
    assert [r['number'] for r in rows]==list(range(1,len(rows)+1))
    return rows
def retained(d):
    values={r['code']:(a,b,authors) for r,a,b,authors in eligible(d)}
    for x in check_screen():
        a,b,names=values[x['code']]
        assert x['fingerprint']==fingerprint([a,b])
        yield x,a,b,names
def show(d,x,y):
    n=read(SCREEN)['selected']
    assert 1<=x<=y<=n
    for r,a,b,_ in retained(d):
        if x<=r['number']<=y:print(r['number'],a)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--show',nargs=2,type=int)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.show:show(a.cache,*a.show)
    else:
        screen(a.cache,a.check)
        check_screen()
