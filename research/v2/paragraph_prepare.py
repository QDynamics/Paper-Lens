"""Assemble local inference inputs and opaque paper records. No plaintext in the release panel."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,json,hashlib,subprocess,tempfile
from paragraph_source import BASE,PANEL,PART,db_for,selected,read,sha,save,HERE,dh
ROOT=HERE.parent.parent
FRAME=BASE/'inputs.json'
FIXED=['lib/structure.js','lib/prose.js','lib/signals.js','lib/contrast.js','lib/body-statistics.json',
       'lib/abstract-language.json','lib/body-language.json','lib/cross-reference.json','lib/phrasing.js',
       'research/v2/paragraph-units.cjs','research/v2/paragraph_source.py','research/v2/paragraph-stat.cjs']

def codes():return {p:dh(ROOT/p) for p in FIXED}
def ordered(items):
    mac=hashlib.sha256()
    for r in items:mac.update((json.dumps(r,sort_keys=True,separators=(',',':'))+'\n').encode())
    return mac.hexdigest()

def prepare(d,verify=False):
    folder=d/PART
    folder.mkdir(exist_ok=True)
    path=folder/'windows.jsonl'
    summary=folder/'requested.jsonl'
    mode='rb' if path.exists() or verify else 'xb'
    ledger='rb' if summary.exists() or verify else 'xb'
    counts=defaultdict(Counter)
    position={};seen=set()
    compare=hashlib.sha256();ident=hashlib.sha256()
    def submit(f,r,match):
        line=(json.dumps(r,separators=(',',':'))+'\n').encode()
        if match:
            if f.readline()!=line:raise ValueError('Prepared record or order changed')
        else:f.write(line)
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        db=db_for(d);panel=[]
        for x in selected(db,d):
            raw=x.pop('text')
            x['digest']=sha(raw)
            f.write(json.dumps(dict(id=x['id'],text=raw),separators=(',',':')).encode()+b'\n')
            panel.append(x)
        db.close()
        print('Selected',len(panel),Counter(y['arm'] for y in panel),flush=True)
        f.seek(0)
        subprocess.run(['node',str(HERE/'paragraph-units.cjs')],stdin=f,stdout=out,check=True)
        out.seek(0)
        with path.open(mode) as stream,summary.open(ledger) as audit:
            for r,y in zip(panel,map(json.loads,out),strict=True):
                assert y.pop('id')==r['id'] and r['id'] not in seen
                seen.add(r['id'])
                inputs=y.pop('inputs',[])
                r.update(y)
                bucket=r['part']+'/'+r['arm']
                status=r.get('skip','eligible')
                if r['section']=='abstract':
                    status=r['skip']='abstract'
                    inputs=[]
                counts[bucket][status]+=1
                if inputs:
                    assert inputs[0]['n']==sum(z['n'] for z in inputs[1:])==r['n']
                    for z in inputs:
                        text=z.pop('text');h=sha(text)
                        if h not in position:
                            index=len(position);position[h]=(index,z['n'])
                            record=dict(id='p'+str(index),text=text)
                            submit(stream,record,mode=='rb')
                            ident.update((record['id']+' '+h+'\n').encode())
                        i,n=position[h]
                        assert n==z['n']
                        z['index']=i
                    r['slots']=inputs
                    if len(inputs)==2:counts[bucket]['oneWindow']+=1
                    if r['figure']:counts[bucket]['withFigure']+=1
                    if r['cue']:counts[bucket]['figureCue']+=1
                submit(audit,r,ledger=='rb')
            if mode=='rb':assert not stream.readline()
            if ledger=='rb':assert not audit.readline()
    v=dict(selection=dh(PANEL),algorithms=codes(),groups={k:dict(values) for k,values in counts.items()},
           candidates=len(panel),rows=len(position),requests=ident.hexdigest(),sequence=ordered(panel))
    print(v['groups'],v['rows'],v['requests'],flush=True)
    save(FRAME,v,verify)

def validate():
    info=read(FRAME)
    assert info['selection']==dh(PANEL) and info['algorithms']==codes()
    return info
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    prepare(a.cache,a.check)
