"""Record the chosen fresh windows and all applicable historical transfers."""
from collections import Counter
from pathlib import Path
import argparse,json,hashlib,tempfile
from dual_articles import validate,PART,BASE,PANEL,extract,sha,read,save,dh,records,install,PARAGRAPHS
from paragraph_prepare import ordered,FRAME
from figure_eval import ingest,sample

INVENTORY=BASE/'inputs.json'
WINDOWS=BASE/'windows.jsonl.gz'
FORMS=['raw','spaced']
def fresh_rows(d):
    path=d/PART/'articles.jsonl'
    assert dh(path)==read(PANEL)['articles']
    for p,z in zip(validate(),records(path),strict=True):
        assert all(p[k]==z[k] for k in ['paper','part','digest','counts'])
        for x,y in zip(p['selected'],z['selected'],strict=True):
            assert x['id']==y['id'] and x['hash']==sha(y['text'])
            yield dict(group=p['part'],paper=p['paper'],origin=x['origin'],slot=x['id'],mix=x['mix'],
                       cue=x['cue'],overlap=p['earlier'] or p['shared'],order=x['order'],
                       raw=y['text'],spaced=y['spaced'],eligible=True)
def old_reference(d):
    index,_=ingest(None)
    control=sample(index,'cal','all',True)
    source={x['id']:x['text'] for x in records(d/'figure-study'/'windows.jsonl')}
    total=0
    for paper,views in control.items():
        if 'original' not in views:continue
        v=views['original']
        pair={k:source[v[120,k]['id']] for k in FORMS}
        for f in FORMS:assert sha(pair[f])==v[120,f]['hash']
        total+=1
        yield dict(group='archive',paper=paper,origin='original',slot=v[120,'raw']['id'],eligible=True,
                   **pair)
    assert total==1373

def old_panels(d):
    already=set()
    for s in ('temporal','strict','verified','measurement','transfer'):
        for x in records(d/s/'windows.jsonl'):
            if x['origin'] not in ('expert','figure') or x['n']!=120:continue
            group=x['part'] if s!='transfer' else 'expert'
            assert x['paper'] not in already
            already.add(x['paper'])
            yield dict(group=group,paper=sha('control:'+x['paper']),slot=0,origin='original',raw=x['text'])
    assert len(already)==3245
def scidet(d):
    # Use actual standalone-application 120-word components. All original
    # paragraphs and published direct/notes derivatives in the screened frame.
    folder=d/PARAGRAPHS
    frame=list(records(folder/'requested.jsonl'))
    assert ordered(frame)==read(FRAME)['sequence']
    cache={v['id']:v['text'] for v in records(folder/'windows.jsonl')}
    for r in frame:
        if r.get('skip') or r['arm']=='b' or r['arm']=='a' and r['task'] not in ('direct_rewrite','notes'):continue
        for i,t in enumerate(r['slots'][1:]):
            if t['n']!=120:continue
            origin='original' if r['arm']=='h' else r['task']
            yield dict(group='paragraphs',origin=origin,paper=r['paper'],slot=i,parent=r['human'],part=r['part'],
                       document=r['id'],raw=cache['p'+str(t['index'])],
                       order=sha('scidet-figure:'+r['id']+'-'+str(i)))
def transfer(d):
    pool=[*old_panels(d),*scidet(d)]
    results=extract(dict(id=i,text=z['raw']) for i,z in enumerate(pool))
    for i,(x,q) in enumerate(zip(pool,results,strict=True)):
        assert i==q.pop('id')
        yield {**x,**q}
def entries(d):
    yield from old_reference(d)
    yield from fresh_rows(d)
    yield from transfer(d)
def prepare(d,checking):
    journal=d/PART/'windows.jsonl'
    if checking:assert WINDOWS.exists() and INVENTORY.exists() and journal.exists()
    ordered_hash=hashlib.sha256()
    seen={}
    counts={}
    with tempfile.TemporaryFile() as raw,tempfile.TemporaryFile() as ledger:
        for idx,r in enumerate(entries(d)):
            counter=counts.setdefault(r['group'],Counter())
            counter['total']+=1
            counter['eligible']+=int(r['eligible'])
            counter['changed']+=int(r['spaced'] is not None and r['raw']!=r['spaced'])
            if r['spaced'] is None:counter['invalid']+=1
            if r.get('overlap'):counter['overlap']+=1
            for k in FORMS:
                t=r.pop(k)
                if t is None:continue
                h=sha(t)
                if h not in seen:
                    i=len(seen)
                    seen[h]=i
                    name='p'+str(i)
                    values=dict(id=name,text=t)
                    raw.write(json.dumps(values,separators=(',',':')).encode()+b'\n')
                    ordered_hash.update((name+' '+h+'\n').encode())
                r[k]=seen[h]
            r['id']=idx
            ledger.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
        install(raw,journal)
        install(ledger,WINDOWS,True)
    meta=dict(screen=dh(PANEL),windows=dh(WINDOWS),counts={k:dict(c) for k,c in counts.items()},
              requests=ordered_hash.hexdigest(),rows=len(seen))
    print(meta,flush=True)
    save(INVENTORY,meta,checking)
def cached():
    articles=validate()
    info=read(INVENTORY)
    assert info['screen']==dh(PANEL) and info['windows']==dh(WINDOWS)
    rows=list(records(WINDOWS))
    assert len(rows)==sum(q['total'] for q in info['counts'].values())
    used=set()
    for i,x in enumerate(rows):
        assert i==x['id']
        used.add(x['raw'])
        if 'spaced' in x:used.add(x['spaced'])
    assert used==set(range(info['rows']))
    windows={(r['paper'],r['slot']):r for r in rows if r['group'] in ('cal','test')}
    for p in articles:
        for x in p['selected']:
            y=windows.pop((p['paper'],x['id']))
            assert y['group']==p['part'] and y['overlap']==(p['earlier'] or p['shared'])
            assert all(x[k]==y[k] for k in ('origin','order','mix','cue'))
    assert not windows
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    prepare(a.cache,a.check)
    cached()
