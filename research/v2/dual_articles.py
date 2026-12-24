"""Last unassigned article IDs. Select real application figure windows before any scoring."""
import argparse,collections,gzip,hashlib,json,subprocess,tempfile,duckdb
from pathlib import Path
from mixed import FILES,utf16
from measure import OUT,load
from paragraph_source import sha,HERE,save,past,overlap,check,dh,read,PART as PARAGRAPHS
from paragraph_prepare import ROOT,FRAME
from paragraph_score import records
from quarters import install
PART='dual-figures'
BASE=HERE/'dual'
PANEL=BASE/'screening.json'
INDEX=BASE/'papers.jsonl.gz'
SCRIPT=HERE/'dual-figure.cjs'
PUB=['lib/structure.js','lib/prose.js','lib/signals.js','research/v2/dual-figure.cjs',
     'research/v2/field-overlap.cjs','research/v2/ledger-input.cjs','research/v2/paragraph_source.py']
def code():return {k:dh(ROOT/k) for k in PUB}
def fresh(d):
    for k,h in FILES.items():check(d/k,h)
    db=duckdb.connect(config={'threads':1,'memory_limit':'2600MB','preserve_insertion_order':False,
                     'autoload_known_extensions':False,'autoinstall_known_extensions':False})
    db.execute('SET enable_progress_bar=false')
    q='SELECT "index",sha256(text) FROM read_parquet(?)'
    pool=dict(db.execute(q,[str(d/'dag-test.parquet')]).fetchall())
    dev=dict(db.execute(q,[str(d/'dag-dev.parquet')]).fetchall())
    used=set(dev)
    assert len(used)==5000 and len(pool)==len(set(pool.values()))==20000
    # Every development ID recurs in test. Remove the whole development file.
    assert all(pool[i]==h for i,h in dev.items())
    def consume(items):
        for item in items:
            i=item['paper']
            if i in pool:
                assert not item.get('digest') or item['digest']==pool[i]
            used.add(i)
    for name in ('mixed-articles','fig-study-index'):
        with gzip.open(OUT/(name+'.json.gz')) as stream:consume(json.load(stream))
    for name in ('derive','develop','prospective'):consume(records(d/'body-study'/(name+'.jsonl')))
    consume(records(OUT/'quarter-index.jsonl.gz'))
    pool_ids=sorted(set(pool)-used,key=lambda i:sha('dual-figure:'+str(i)))
    assert len(pool_ids)==4899
    for arm,ids in [('cal',pool_ids[:1280]),('test',pool_ids[1280:])]:
        for start in range(0,len(ids),512):
            keys=ids[start:start+512]
            select=' FROM read_parquet(?) WHERE "index" IN ('+','.join(map(str,keys))+')'
            val=dict(db.execute('SELECT "index",token_label_ids'+select,[str(d/'dag-test-labels.parquet')]).fetchall())
            rows=db.execute('SELECT "index",text,tokens'+select,[str(d/'dag-test.parquet')]).fetchall()
            assert len(rows)==len(val)==len(keys)
            for k,text,raw in sorted(rows):
                t=json.loads(raw);y=json.loads(val[k])
                assert len(t)==len(y) and set(y)<={0,1,2,3} and sha(text)==pool[k]
                yield dict(paper=k,part=arm,digest=pool[k],text=text,locations=utf16(text,t),labels=y)
            del val,rows
    db.close()
def extract(rows):
    with tempfile.TemporaryFile() as a,tempfile.TemporaryFile() as b:
        for x in rows:a.write(json.dumps(x,separators=(',',':')).encode()+b'\n')
        a.seek(0)
        subprocess.run(['node','--max-old-space-size=3400',str(SCRIPT)],stdin=a,stdout=b,check=True)
        b.seek(0)
        yield from map(json.loads,b)
def refs(d):
    yield from past(d)
    for z in records(d/PARAGRAPHS/'windows.jsonl'):
        yield dict(reference='historical',text=z['text'])
def source(d,checking=False):
    folder=d/PART
    folder.mkdir(exist_ok=True)
    BASE.mkdir(exist_ok=True)
    path=folder/'articles.jsonl'
    if checking:assert path.exists() and INDEX.exists() and PANEL.exists()
    print('Extracting held-out papers',flush=True)
    with tempfile.TemporaryFile() as tmp:
        for item in extract(fresh(d)):
            tmp.write(json.dumps(item,separators=(',',':')).encode()+b'\n')
        install(tmp,path)
    papers=list(records(path))
    assert len(papers)==len({v['paper'] for v in papers})==4899
    stream=((i,x['text']) for i,r in enumerate(papers,1) for x in r['selected'])
    history=overlap(stream,refs(d))
    remove1=set(history['earlier']);remove2=set(history['other'])
    counts=collections.defaultdict(collections.Counter)
    with tempfile.TemporaryFile() as tmp:
        for i,r in enumerate(papers,1):
            r['earlier']=i in remove1;r['shared']=i in remove2
            c=counts[r['part']]
            c['papers']+=1;c.update(r['counts'])
            if r['earlier']:c['early']+=1
            if r['shared']:c['other']+=1
            good=not (r['earlier'] or r['shared'])
            if good:c['clean']+=1
            if not r['selected']:c['noFigure']+=1
            for x in r['selected']:
                u=x.pop('text');s=x.pop('spaced')
                x['hash']=sha(u)
                x['normalized']=None if s is None else sha(s)
                if good and s is not None:
                    c[x['origin']]+=1;c['changed']+=int(u!=s)
            tmp.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
        install(tmp,INDEX,True)
    result=dict(inputs=FILES,figures=code(),history=history,counts={k:dict(v) for k,v in counts.items()},
                articles=dh(path),unit=dh(FRAME),ledger=dh(INDEX))
    save(PANEL,result,checking)
    print(result['counts'],'hash',dh(PANEL),flush=True)
def validate():
    z=read(PANEL)
    assert z['inputs']==FILES and z['figures']==code() and z['unit']==dh(FRAME) and z['ledger']==dh(INDEX)
    rows=list(records(INDEX))
    assert len(rows)==len({r['paper'] for r in rows})==4899
    pool=sorted(rows,key=lambda v:sha('dual-figure:'+str(v['paper'])))
    for i,r in enumerate(pool):
        assert r['part']==('cal' if i<1280 else 'test')
        assert len(r['selected'])==r['counts']['numbered']
        for x in r['selected']:
            assert sum(x['mix'])==120 and x['order']==sha('evidence:'+str(r['paper'])+'-'+str(x['id']))
            assert x['origin']==('original' if x['mix'][0]==120 else 'paraphrase' if x['mix'][2]==120 else 'mixed')
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    source(a.cache,a.check);validate()
