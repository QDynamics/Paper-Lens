"""Rebuild matched inputs from pinned public papers, save only scores in this repository."""
import argparse,collections,gzip,json,math,subprocess
from pathlib import Path
from measure import OUT,HERE,ROOT,load
from matched import packages,fingerprint,digest
from matched_lock import read,lock,LOCK,ROLES

SCORES=OUT/'matched-scores.json.gz'
CLASSIFIERS=('desklib','luca')
NAME='matched-study'
def prepare(d,check=False):
    inp=[]
    for (material,original),draft in zip(packages(d),lock(),strict=True):
        assert material['paper']==draft['paper']
        inp.append(dict(material=material,original=original,generated=draft))
    out=subprocess.run(['node',str(HERE/'matched-input.cjs')],input=json.dumps(inp).encode(),capture_output=True)
    if out.returncode:raise RuntimeError(out.stderr[:1800].decode('utf8','replace'))
    panel=json.loads(out.stdout)
    panel['drafts']=read(LOCK)['sha256']
    inputs=[]
    reasons=collections.Counter()
    for item in panel['results']:
        assert len(item['cells'])==len(ROLES)*4
        for c in item['cells']:
            reasons[(c['path'],c['status'])]+=1
            if c['status']!='ok':continue
            inputs.append(dict(id=c['id'],text=c.pop('text')))
            assert digest(inputs[-1]['text'].encode())==c['hash']
    assert len({v['id'] for v in inputs})==len(inputs)
    folder=d/NAME
    path=folder/'windows.jsonl'
    print('Sources',len(inp),'inputs',len(inputs),reasons)
    if path.is_file() or check:
        if inputs!=load(path):raise ValueError('The matched panel is pinned. Use a clean public cache.')
    else:
        folder.mkdir(exist_ok=True)
        with path.open('x',encoding='utf8') as f:
            for v in inputs:print(json.dumps(v),file=f)
    return panel

def merge(d,panel,check):
    for e in CLASSIFIERS:
        rows=iter(load(d/NAME/(e+'.jsonl')))
        for item in panel['results']:
            for c in item['cells']:
                if c['status']!='ok':continue
                r=next(rows)
                assert c['hash']==r['hash'] and c['id']==r['id']
                c[e]={k:r[k] for k in ('margin','clipped','raw')}
        assert next(rows,None) is None
    obj=json.dumps(panel,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()
    if SCORES.is_file() or check:
        if panel!=json.loads(gzip.decompress(SCORES.read_bytes())):raise ValueError('Matched input or score changed')
    else:
        with SCORES.open('xb') as f:f.write(gzip.compress(obj,mtime=0))
    print('Stored matched inputs',fingerprint(panel))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--prepare',action='store_true')
    mode.add_argument('--check',action='store_true')
    args=p.parse_args()
    if not args.prepare:merge(args.cache,prepare(args.cache,True),args.check)
    else:prepare(args.cache)
