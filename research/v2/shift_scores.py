"""Compute diagnostic phrasing scores separately from detector runs."""
from pathlib import Path
import gzip
import hashlib
import json
import subprocess
import sys
import numpy as np
from measure import HERE,OUT,dump,load,reload,thresholds
from validation import REF
from strict_eval import read

def samples(d):
    for folder,tag in [('', 'archive'),('verified','physics'),('strict','strict'),('editing','editing'),
                      ('transfer','idm'),('extra','drafts'),('challenge','examples')]:
        for x in load(d/folder/'windows.jsonl'):
            if tag=='archive' and x['set']!='abstract':continue
            if tag in ('physics','strict') and x['origin']!='abstract':continue
            if tag=='editing' and x['set']=='mixset':continue
            if tag=='idm' and (x['set']!='idm' or x['section']!='abstract'):continue
            if tag=='drafts' and x['set'] not in ('mix','revised'):continue
            if tag=='examples' and x['part']!='abstract':continue
            yield dict(tag=tag,id=x['id']+('-'+x['origin'] if tag=='archive' else ''),hash=hashlib.sha256(x['text'].encode()).hexdigest(),text=x['text'])

def loadshift():
    with gzip.open(OUT/'phrase-scores.jsonl.gz','rt',encoding='utf8') as f:records=[json.loads(l) for l in f]
    index={(x['tag'],x['id']):x for x in records}
    assert len(index)==len(records)
    return index

def insert(rows,idx,tag,normal=None):
    for r in rows:
        s=idx[tag,r['id']+('-'+r['origin'] if tag=='archive' else '')]
        assert r['hash']==s['hash']
        r['shift']=s['shift']
        if normal:r['combined']=sum((r[k]-normal[k]['mean'])/normal[k]['sd'] for k in ('rank','shift'))*.5
    return rows

def main(d):
    cached=d=='--cached'
    if not cached:
        rows=list(samples(Path(d)))
        r=subprocess.run(['node',str(HERE/'shift_score.cjs')],input=b'\n'.join(json.dumps(x['text']).encode() for x in rows),
                         stdout=subprocess.PIPE,check=True)
        for v,line in zip(rows,r.stdout.splitlines(),strict=True):
            v.pop('text')
            v['shift']=json.loads(line)
            assert v['shift'] is not None
        b=b''.join(json.dumps(x,separators=(',',':')).encode()+b'\n' for x in rows)
        (OUT/'phrase-scores.jsonl.gz').write_bytes(gzip.compress(b,mtime=0))
    index=loadshift()
    old=[r for r in reload(OUT/'scores.csv.gz') if r['set']=='abstract']
    clipped={r['id'] for r in old if not r['complete']}
    cal=insert([r for r in old if r['part']=='cal' and r['origin']=='original' and r['id'] not in clipped],index,'archive')
    normal={}
    for name in ('rank','shift'):
        a=np.array([x[name] for x in cal])
        normal[name]=dict(mean=float(a.mean()),sd=float(a.std()))
    insert(cal,index,'archive',normal)
    assert len(cal)==REF['abstract']['rank']['n']==1862
    physics=insert([r for r in read('physics-scores.json') if r['part']=='physics1' and r['origin']=='abstract' and r['complete'] and 80<=r['n']<=360],index,'physics',normal)
    out=dict(normal=normal,base=thresholds(cal,['rank','shift','combined']),physics=thresholds(physics,['rank','shift','combined']))
    assert out['base']['rank']==REF['abstract']['rank']
    assert len(physics)==198
    print(len(index),'diagnostic scores',len(cal),'original calibration',len(physics),'role calibration')
    if cached:assert read('phrase-settings.json')==out
    else:dump(OUT/'phrase-settings.json',out)
if __name__=='__main__':main(sys.argv[1])
