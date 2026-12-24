"""Prepare the sealed device study. No old controls or writing prompts enter the candidate fit."""
import argparse,collections,gzip,json,math,subprocess,tempfile
from pathlib import Path
from measure import HERE,load
from instrument_lock import lock,read,LOCK,ROLES,EXTRA,PANEL,PICTURES,validate_fixed
from instrument_select import packages,fingerprint,digest
from matched_score import CLASSIFIERS

SCORES=EXTRA/'experiment.json.gz'
NAME='instrument-study'
def prepare(d,check):
    drafts=lock()
    ok={r['paper'] for r in drafts}
    cards=[(m,t) for m,t in packages(d) if m['paper'] in ok]
    inp=[]
    for (m,t),r in zip(cards,drafts,strict=True):
        assert m['paper']==r['paper'] and m['intent']==r['intent']
        inp.append(dict(material=m,original=t,generated=r))
    z=subprocess.run(['node',str(HERE/'matched-input.cjs')],input=json.dumps(inp).encode(),capture_output=True)
    if z.returncode:raise RuntimeError(z.stderr[:1400].decode('utf8','replace'))
    block=json.loads(z.stdout)
    records=[];shared={};missing=[]
    for item in block['results']:
        shared[item['paper']]=item['shared']
        assert len(item['cells'])==12
        for c in item['cells']:
            # Store application path for both roles as a sensitivity check.
            if c['status']!='ok':
                missing.append(c);continue
            records.append(dict(id=c['id'],paper=c['paper'],role=c['target'],arm=c['origin'],path=c['path'],
                       n=c['n'],words=c['words'],source=c['source'],hash=c['hash'],text=c['text']))
    assert len({v['id'] for v in records})==len(records)
    folder=d/NAME
    path=folder/'windows.jsonl'
    rows=[dict(id=r['id'],text=r['text']) for r in records]
    if path.exists() or check:
        if rows!=load(path):raise ValueError('Different instrument records')
    else:
        folder.mkdir(exist_ok=True)
        with path.open('x',encoding='utf8') as f:
            for v in rows:print(json.dumps(v),file=f)
    print(len(drafts),'sets,',len(records),'windows,',len(missing),'unavailable')
    return dict(drafts=read(LOCK)['sha256'],shared=shared,unavailable=missing,records=records)
def append_scores(d,part,rows):
    for e in CLASSIFIERS:
        for r,x in zip(rows,load(d/part/(e+'.jsonl')),strict=True):
            assert x['id']==r['id'] and x['hash']==digest(r['text'].encode())
            assert not r.get('hash') or r['hash']==x['hash']
            r['hash']=x['hash']
            r[e]={k:x[k] for k in ('margin','clipped','raw')}
    with tempfile.TemporaryFile() as f:
        for r in rows:
            if r['role']=='caption':continue
            rec={k:r[k] for k in ('id','text','role','n','hash')}
            if r.get('path')=='app' and r['role']!='abstract':rec['n']=120
            f.write(json.dumps(rec).encode()+b'\n')
        f.seek(0)
        run=subprocess.run(['node',str(HERE/'instrument-stats.cjs')],stdin=f,stdout=subprocess.PIPE,check=True)
        values=iter(map(json.loads,run.stdout.splitlines()))
        for r in rows:
            del r['text']
            if r['role']=='caption':r['values']={};continue
            z=next(values)
            assert (z['id'],z['hash'])==(r['id'],r['hash'])
            r['values']=z['values']
            if r['role']!='abstract' and r['n']!=120:
                r['values'].pop('cross',None);r['values'].pop('note',None)
        assert next(values,None) is None
def combine(d,panel,check):
    append_scores(d,NAME,panel['records'])
    controls=[]
    for r in load(d/'measurement'/'windows.jsonl'):
        controls.append(dict(id=r['id'],paper=r['paper'],part=r['part'],role=r['origin'],size=r['size'],n=r['n'],text=r['text']))
    append_scores(d,'measurement',controls)
    panel['controls']=controls
    raw=json.dumps(panel,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()
    assert b'"text":' not in raw
    if SCORES.exists() or check:
        if panel!=json.loads(gzip.decompress(SCORES.read_bytes())):raise ValueError('Instrument scores changed')
    else:
        with SCORES.open('xb') as f:f.write(gzip.compress(raw,mtime=0))
    print('Merged',len(controls),'control windows.',fingerprint(panel))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    if args.prepare:prepare(args.cache,args.check)
    else:combine(args.cache,prepare(args.cache,True),args.check)
