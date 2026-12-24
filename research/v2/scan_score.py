"""Check the fixed raw classifier channels, batch timing and public request hashes."""
from pathlib import Path
import argparse,hashlib,tempfile,json,math
from scan_words import SOURCE,validate_words
from scan_prepare import NAME,BASE,INPUTS,read,records,install,cached as inputs,dh,sha,save
from paragraph_score import CLASSIFIERS,OFFSETS
SCORES=BASE/'components.jsonl.gz'
COST=BASE/'cost.json'
def verify(row,word,i,h):
    assert row['id']==word['id']=='p'+str(i) and row['hash']==word['hash'] and len(row['hash'])==64
    h.update((row['id']+' '+row['hash']+'\n').encode())
    for key in CLASSIFIERS:
        val=row[key]
        assert set(val)=={'raw','margin','clipped'} and type(val['clipped']) is bool
        assert all(map(math.isfinite,val['raw']))
        assert abs(max(x-y for x,y in zip(val['raw'],OFFSETS[key],strict=True))-val['margin'])<1e-8
    assert all(math.isfinite(word[k]) for k in ('contrast','cross','paired'))
def score(d,check,timing):
    sub=d/NAME
    x=read(INPUTS);h=hashlib.sha256()
    times={k:dict(ms=[],cold=set(),clipped=0) for k in CLASSIFIERS}
    if check:assert SCORES.exists()
    n=0
    with tempfile.TemporaryFile() as out:
        for w,v,*chan in zip(records(sub/'windows.jsonl'),records(SOURCE),
            *[records(sub/(k+'.jsonl')) for k in CLASSIFIERS],strict=True):
            r=dict(id=w['id'],hash=sha(w['text']))
            for k,y in zip(CLASSIFIERS,chan,strict=True):
                assert y['id']==r['id'] and r['hash']==y['hash']
                r[k]={z:y[z] for z in ('raw','margin','clipped')}
                times[k]['ms'].append(y['ms'])
                times[k]['cold'].add(y['setup']);times[k]['clipped']+=y['clipped']
            verify(r,v,n,h)
            out.write(json.dumps(r,allow_nan=False,separators=(',',':')).encode()+b'\n')
            n+=1
        assert x['ordered']==h.hexdigest() and n==x['rows']
        install(out,SCORES,True)
    if timing:
        save(COST,dict(ordered=x['ordered'],source=dh(SCORES),words=dh(SOURCE),timings={k:dict(
            **read(sub/(k+'-component.json')),inputs=n,seconds=math.fsum(v['ms'])/1000,
            averageMs=math.fsum(v['ms'])/n,setup=sorted(v['cold']),clipped=v['clipped'],chunk=192)
            for k,v in times.items()}),False)
def cached():
    validate_words()
    rows=inputs();x=read(INPUTS);h=hashlib.sha256()
    costs=read(COST)
    assert costs['source']==dh(SCORES) and costs['words']==dh(SOURCE)
    out=[]
    for i,(r,w) in enumerate(zip(records(SCORES),records(SOURCE),strict=True)):
        verify(r,w,i,h)
        item=dict(**w,clipped=any(r[k]['clipped'] for k in CLASSIFIERS))
        item.update({k:r[k]['margin'] for k in CLASSIFIERS})
        out.append(item)
    assert costs['ordered']==x['ordered']==h.hexdigest() and len(out)==x['rows']
    for k,t in costs['timings'].items():
        assert t['inputs']==len(out) and min(t['setup'])>0 and t['component']==k
        assert abs(t['seconds']*1000/t['inputs']-t['averageMs'])<1e-8
        assert t['clipped']==sum(r[k]['clipped'] for r in records(SCORES))
    for r in rows:
        for b in r['base']+r['sliding']:assert b['n']==out[b['slot']]['n']
    return rows,out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    g=p.add_mutually_exclusive_group()
    g.add_argument('--check',action='store_true');g.add_argument('--timing',action='store_true')
    a=p.parse_args()
    if a.cache:score(a.cache,a.check,a.timing)
    print('Validated',len(cached()[1]))
