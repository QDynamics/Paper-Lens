"""§47. Verify input order and score-only classifier records for the supplemental experiment."""
import argparse
import gzip
import json
import math
from pathlib import Path
from length_inputs import ARMS, INPUT, HERE, ROOT, WINDOWS, verify, encode, sha
from instrument_score import append_scores
from new_revision_score import CLASSIFIERS, OFFSETS, TIME, LEDGER as ARCHIVE, read
from measure import load

SCORES=HERE/'length-scores.jsonl.gz'
RUNTIME=HERE/'length-runtime.json'
COMPONENT=('component','revision','device','precision','torch')

def methods():
    paths=[INPUT,ARCHIVE,TIME,HERE/'length_scores.py',HERE/'bench.py',HERE/'instrument-stats.cjs',
           HERE/'instrument_score.py',ROOT/'scripts'/'classify.py']
    return {x.relative_to(ROOT).as_posix():sha(x.read_bytes()) for x in paths}

def identities(rows):
    for r in rows:
        for k in ARMS:
            v=r['fields'][k]
            if 'skip' in v:continue
            for origin in (v,v.get('release')):
                if origin:
                    yield dict(id=origin['id'],hash=origin['hash'],n=v['n'],role='abstract')

def staged(folder):
    rows=verify()
    windows=[]
    for v,stored in zip(identities(rows),load(folder/WINDOWS),strict=True):
        assert v['id']==stored['id'] and v['hash']==sha(stored['text'].encode())
        windows.append(dict(**v,text=stored['text']))
    append_scores(folder.parent,folder.name,windows)
    timing={}
    for k in CLASSIFIERS:
        cfg=read(folder/(k+'-component.json'))
        assert cfg=={m:read(TIME)['components'][k][m] for m in COMPONENT}
        events=load(folder/(k+'.jsonl'))
        timing[k]=dict(**cfg,rows=len(events),initializations=sorted(set(v['setup'] for v in events)),
            totalSeconds=math.fsum(v['ms'] for v in events)/1000,
            clipped=sum(v['clipped'] for v in events))
    data=encode(dict(schema='paper-lens-length-scores/1',methods=methods()))+b''.join(map(encode,windows))
    return data,encode(dict(scores=sha(data),records=timing))

def verify_scores(data=None,clock=None):
    if data is None:data=gzip.decompress(SCORES.read_bytes())
    if clock is None:clock=RUNTIME.read_bytes()
    header,*items=map(json.loads,data.splitlines())
    assert header==dict(schema='paper-lens-length-scores/1',methods=methods())
    digest=json.loads(clock)
    assert digest['scores']==sha(data)
    ids=set()
    for item,v in zip(items,identities(verify()),strict=True):
        assert item['id'] not in ids and set(item)==set(v)|{'values',*CLASSIFIERS}
        ids.add(item['id'])
        assert all(item[k]==m for k,m in v.items())
        assert set(item['values'])=={'rank','combined','shift','note'}
        assert all(math.isfinite(x) for x in item['values'].values())
        for k in CLASSIFIERS:
            row=item[k]
            assert set(row)=={'raw','margin','clipped'} and type(row['clipped']) is bool
            assert all(math.isfinite(x) for x in row['raw'])
            assert abs(row['margin']-max(q-p for p,q in zip(OFFSETS[k],row['raw'],strict=True)))<1e-8
    for k in CLASSIFIERS:
        t=digest['records'][k]
        assert t['rows']==len(items)==224 and t['clipped']==sum(v[k]['clipped'] for v in items)
        assert min(t['initializations'])>0 and t['totalSeconds']>0
        assert all(t[m]==read(TIME)['components'][k][m] for m in COMPONENT)
    return {x['id']:x for x in items}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',type=Path)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__:p.error('Assertions required.')
    if a.record and not a.stage:p.error('Specify the local classifier output directory.')
    if a.record and (SCORES.exists() or RUNTIME.exists()):raise FileExistsError('Existing classifier record')
    if a.stage:
        payload,clock=staged(a.stage)
        verify_scores(payload,clock)
        if a.record:
            with SCORES.open('xb') as f:f.write(gzip.compress(payload,mtime=0))
            with RUNTIME.open('xb') as f:f.write(clock)
        assert gzip.decompress(SCORES.read_bytes())==payload
        print('Same run timings',RUNTIME.read_bytes()==clock)
    print('Checked local classifier records for',len(verify_scores()),'distinct input slots')
