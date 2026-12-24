"""Independently verify the scope command on the unchanged 905-paper length/coverage panel."""
import argparse
import gzip
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LEDGER=HERE/'section-scopes.jsonl.gz'
SUMMARY=HERE/'section-review.json'
RECEIPT=HERE/'speed-release.json'
ROLES=('abstract','introduction','results','discussion')
SOURCES=['lib/section-selection.js','lib/section-scope.js','lib/manuscript.js','lib/journal.js',
         'lib/structure.js','lib/signals.js','lib/typesetting.js','lib/abstract-scan.js',
         'research/v2/section-replay.cjs','research/v2/section_replay.py','research/v2/speed_full.py']
def sha(b):return hashlib.sha256(b).hexdigest()
def line(x):return (json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n').encode()
def metadata():
    return dict(schema='paper-lens-section/1',panel=sha(RECEIPT.read_bytes()),
       sources={k:sha((ROOT/k).read_text('utf8').encode()) for k in SOURCES})
def inputs(d):
    from speed_full import index
    trials=json.loads(RECEIPT.read_bytes())['trials']
    for n,(x,r) in enumerate(zip(index(d),trials,strict=True)):
        assert x['owner']==r['id'] and sha(x['text'].encode())==r['hash']
        yield dict(owner=x['owner'],text=x['text'],crlf=n%2==0)
def extract(d):
    raw=[line(metadata())]
    batch=[]
    def emit():
        if not batch:return
        call=subprocess.run(['node',str(HERE/'section-replay.cjs')],input=b''.join(map(line,batch)),cwd=ROOT,stdout=subprocess.PIPE,check=True)
        for x,y in zip(batch,map(json.loads,call.stdout.splitlines()),strict=True):
            assert y['owner']==x['owner'] and y['source']==sha(x['text'].encode())
            raw.append(line(y))
        batch.clear()
        print(len(raw)-1,'papers checked',flush=True)
    for x in inputs(d):
        batch.append(x)
        if len(batch)>=64:emit()
    emit()
    return b''.join(raw)
def count(rows):
    out=Counter()
    budgets={p:Counter() for p in ('p05','p01')}
    for row in rows:
        out['papers']+=1
        if row.get('missing'):
            out['missing']+=1
            continue
        out['found']+=1
        if not row['recognized']:
            out['refused']+=1
            continue
        out['opened']+=1
        out['words']+=row['words']
        out['outside']+=not row['inRange']
        out['differentType']+=not row['sameType']
        out['differentTokens']+=row['before']!=row['after']
        for p,co in budgets.items():
            full,part=row[p]['full'],row[p]['part']
            for side,values in [('full',full),('part',part)]:
                assert 0<=values['above']<=values['compared']<=values['windows']
                co[side+'Windows']+=values['windows']
                co[side+'Compared']+=values['compared']
                co[side+'Above']+=values['above']
                co[side+'NoReference']+=not values['compared']
                co[side+'AnyAlert']+=bool(values['above'])
            for k in ('bounds','raw','threshold','flags'):
                co[k+'Changed']+=full[k]!=part[k]
            co['anyDifference']+=full!=part
    out['missing']+=0
    out['refused']+=0
    assert out['papers']==out['found']+out['missing']
    assert out['found']==out['opened']+out['refused']
    return dict(out,**budgets)
def summarize(raw):
    header,*rows=map(json.loads,raw.splitlines())
    assert header==metadata()
    trials=json.loads(RECEIPT.read_bytes())['trials']
    assert len(rows)==len(trials)==905 and len({r['owner'] for r in rows})==905
    for i,(r,t) in enumerate(zip(rows,trials,strict=True)):
        assert (r['owner'],r['source'],r['crlf'])==(t['id'],t['hash'],i%2==0)
        assert set(r['sections'])==set(ROLES)
    groups={}
    for role in ROLES:
        sub=[r['sections'][role] for r in rows]
        groups[role]=count(sub)
        if role in ['results','discussion']:groups[role+'WithFigure']=count(x for x in sub if x.get('figure'))
    return dict(header,observations=sha(raw),papers=len(rows),crlf=sum(r['crlf'] for r in rows),groups=groups)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__:p.error('Assertions must be enabled.')
    if a.record and (not a.source or LEDGER.exists() or SUMMARY.exists()):p.error('Recording needs fresh paths and a source.')
    raw=extract(a.source) if a.source else gzip.decompress(LEDGER.read_bytes())
    doc=summarize(raw)
    if a.record:
        with LEDGER.open('xb') as out:out.write(gzip.compress(raw,mtime=0))
        with SUMMARY.open('x',encoding='utf8',newline='\n') as out:json.dump(doc,out,indent=2);out.write('\n')
    assert gzip.decompress(LEDGER.read_bytes())==raw and json.loads(SUMMARY.read_bytes())==doc
    print('Verified',doc['papers'],'section lookup trials',doc['observations'])
if __name__=='__main__':main()
