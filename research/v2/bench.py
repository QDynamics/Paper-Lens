"""Run pinned score-only components on previously selected windows."""
from pathlib import Path
import json, time, sys, hashlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'scripts'))
from classify import Detector

def run(folder,engine):
    rows=[json.loads(s) for s in (folder/'windows.jsonl').read_text(encoding='utf8').splitlines()]
    start=time.monotonic()
    d=Detector(engine)
    ready=time.monotonic()
    print(engine,d.device,d.precision,'cold',ready-start,flush=True)
    dest=folder/(engine+'.jsonl')
    metadata=folder/(engine+'-component.json')
    facts=dict(component=engine,revision=d.revision,device=d.device,precision=d.precision,torch=d.torch.__version__)
    if metadata.exists():
        if json.loads(metadata.read_bytes())!=facts:
            raise ValueError('Use a separate cache when the scoring environment changes.')
    elif not dest.exists():
        with metadata.open('x',encoding='utf8') as out:json.dump(facts,out,indent=2)
    existing=dest.read_text(encoding='utf8').splitlines() if dest.exists() else []
    if len(existing)>len(rows):raise ValueError('More rows than inputs. Use a fresh cache.')
    if existing and len(existing)<len(rows) and not metadata.exists():
        raise ValueError('The previous partial run lacks a component record. Use a new cache.')
    for i,s in enumerate(existing):
        r=json.loads(s)
        assert r['hash']==hashlib.sha256(rows[i]['text'].encode()).hexdigest() and r['id']==rows[i]['id']
    with dest.open('a',encoding='utf8') as f:
        for a in range(len(existing),len(rows),192):
            chunk=rows[a:a+192]
            tick=time.monotonic()
            results=d.score([r['text'] for r in chunk])
            elapsed=time.monotonic()-tick
            for r,z in zip(chunk,results,strict=True):
                print(json.dumps(dict(id=r['id'],hash=hashlib.sha256(r['text'].encode()).hexdigest(),
                                      setup=ready-start,ms=elapsed*1000/len(chunk),**z)),file=f)
            f.flush()
            print(engine,a+len(chunk),round(elapsed,2),round(time.monotonic()-ready,2),flush=True)
if __name__=='__main__':
    for name in sys.argv[2:]:
        run(Path(sys.argv[1]),name)
