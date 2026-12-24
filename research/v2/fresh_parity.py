"""Recompute all conference and transfer inputs with the desktop and browser implementation."""
import argparse,json,math,subprocess,tempfile
from pathlib import Path
from fresh_eval import read,DEVELOP,HERE,BASE,PART,RATINGS,records,save,dh
from fresh_physics import PART as PHYSICS,LEDGER
OUT=BASE/'parity.json'
def run(d,part,ledger):
    cut=read(DEVELOP)['thresholds']['raw']['lexical-0']
    n=links=0
    delta=0.
    with (d/part/'windows.jsonl').open('rb') as fp,tempfile.TemporaryFile() as out:
        subprocess.run(['node',str(HERE/'fresh-parity.cjs')],stdin=fp,stdout=out,check=True)
        out.seek(0)
        for x,r in zip(map(json.loads,out),records(ledger),strict=True):
            assert (x['id'],x['hash'])==(r['id'],r['hash'])
            a=x['score'];b=r['lexical']
            assert math.isfinite(a) and abs(a-b)<1e-9 and all((a>c)==(b>c) for c in cut.values())
            n+=1;links+=x['links']
            delta=max(delta,abs(a-b))
    assert n>0
    return dict(n=n,links=links,maxError=delta,decisions=n*len(cut),changed=0,reference=dh(ledger))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    data={key:run(a.cache,key,v) for key,v in [(PART,RATINGS),(PHYSICS,LEDGER)]}
    print(data)
    save(OUT,data,a.check)
