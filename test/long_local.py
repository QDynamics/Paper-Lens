"""Select three public source records by length. Never reads personal manuscripts."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'research'/'v2'))
from speed_full import index,read,RELEASE,sha

def extract(cache,directory):
    if directory.exists(): raise FileExistsError(directory)
    rows=read(RELEASE)['trials']
    assert len(rows)==905 and all(r['edit']=='body' for r in rows)
    # First run is near the requested length. The other two are the median and maximum.
    chosen=[min(rows,key=lambda r:(abs(r['words']-goal),r['id'])) for goal in (8409,3948,22261)]
    ids={r['id'] for r in chosen}
    assert len(ids)==3
    saved={}
    n=0
    for r in index(cache):
        n+=1
        if r['owner'] in ids:
            assert r['owner'] not in saved
            saved[r['owner']]=r['text']
    assert n==len(rows) and set(saved)==ids
    for r in chosen:
        assert sha(saved[r['id']])==r['hash']
    directory.mkdir(parents=True)
    for r in chosen:
        filename=directory/(r['id']+'.txt')
        with filename.open('xb') as f:f.write(saved[r['id']].encode())
        print(r['id'][:12], r['words'],r['windows'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('empty_destination',type=Path,help='New local scratch directory')
    args=p.parse_args()
    extract(args.cache,args.empty_destination)
