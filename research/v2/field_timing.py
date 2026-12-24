"""Audit the hardware timings of only the original run. Replays may differ."""
from pathlib import Path
import argparse,math,json
from field_input import BASE,save,read,fingerprint
from field_run import CLASSIFIERS,cached,load

OUT=BASE/'timing.json'

def collect(cache):
    folder=cache/'fields'
    result={}
    for key in CLASSIFIERS:
        m=read(folder/(key+'-component.json'))
        rows=load(folder/(key+'.jsonl'))
        total=math.fsum(x['ms'] for x in rows)
        unique=sorted(set(x['setup'] for x in rows))
        result[key]=dict(**m,count=len(rows),batchLimit=192,setupSeconds=unique,
                         scoreSeconds=total/1000,perInputMs=total/len(rows),
                         clipped=sum(x['clipped'] for x in rows),
                         fingerprint=fingerprint([[x['id'],x['hash']] for x in rows]))
    return result

def verify(data):
    rows=cached()['rows']
    code=fingerprint([[x['id'],x['hash']] for x in rows])
    assert set(data)==set(CLASSIFIERS)
    for key,r in data.items():
        assert key==r['component'] and code==r['fingerprint']
        assert r['count']==len(rows) and r['clipped']==sum(x[key]['clipped'] for x in rows)
        assert len(r['setupSeconds'])==1 and all(t>0 for t in r['setupSeconds']) and r['scoreSeconds']>0
        assert abs(r['perInputMs']*len(rows)-1000*r['scoreSeconds'])<1e-6
        print(key,r['count'],r['clipped'],r['scoreSeconds'],r['perInputMs'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if not a.cache and not a.check:p.error('Supply the score cache, or --check.')
    values=collect(a.cache) if a.cache else read(OUT)
    verify(values)
    save(OUT,values,a.check)
