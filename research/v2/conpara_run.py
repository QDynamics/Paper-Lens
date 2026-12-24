"""Offline score collection. Verify each original input before resuming."""
import argparse,hashlib,json,math,os,time
from pathlib import Path
from conpara_component import ConPara,normalize,REVISION
from measure import load

def fingerprint(s):
    return hashlib.sha256(s.encode()).hexdigest()

def check(r,s,dual=True):
    if r['id']!=s['id'] or s['hash']!=fingerprint(r['text']):raise ValueError('ConPara input mismatch')
    if s['revision']!=REVISION:raise ValueError('ConPara version mismatch')
    for k in (['default','preserved'] if dual else ['default']):
        w=s[k]
        if not (type(w['clipped']) is bool and len(w['raw'])==2 and
                abs(w['margin']-(w['raw'][1]-w['raw'][0]))<=1e-5):raise ValueError('Invalid classifier result')
    if dual and not s['changed'] and s['default']!=s['preserved']:raise ValueError('Score reuse differs')

def run(d,dual=True):
    path=d/'conpara.jsonl'
    rows=load(d/'windows.jsonl')
    old=load(path) if path.exists() else []
    if len(old)>len(rows):raise ValueError('Extra scores')
    for i,r in enumerate(old):check(rows[i],r,dual)
    if len(old)==len(rows):print('Reused',len(old));return
    start=time.perf_counter()
    det=ConPara()
    first=time.perf_counter()
    print('ConPara',REVISION,det.device,det.precision,'setup',round(first-start,3),flush=True)
    component=d/'conpara-component.json'
    meta=dict(revision=REVISION,precision=det.precision,device=det.device,torch=det.torch.__version__,dual=dual)
    if component.exists():
        if meta!=json.loads(component.read_bytes()):raise ValueError('Use a fresh scratch cache with a different scoring device.')
    elif old:raise ValueError('Missing metadata for a partial score file')
    else:
        with component.open('x',encoding='utf8') as f:json.dump(meta,f,indent=2)
    with path.open('a',encoding='utf8') as out:
        for a in range(len(old),len(rows),192):
            chunk=rows[a:a+192]
            texts=[r['text'] for r in chunk]
            values=det.score(texts)
            indices=[i for i,t in enumerate(texts) if normalize(t)!=' '.join(t.split())]
            other=dict(zip(indices,det.score([texts[i] for i in indices],False),strict=True)) if dual and indices else {}
            for i,(r,v) in enumerate(zip(chunk,values,strict=True)):
                rec=dict(id=r['id'],hash=fingerprint(r['text']),revision=REVISION,default=v,changed=i in indices)
                if dual:rec['preserved']=other.get(i,v)
                check(r,rec,dual)
                print(json.dumps(rec,separators=(',',':'),allow_nan=False),file=out)
            out.flush()
            print(a+len(chunk),'of',len(rows),'in',round(time.perf_counter()-first,2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--standard-only',action='store_true')
    a=p.parse_args()
    run(a.folder,not a.standard_only)
