"""Rebuild every matched paragraph score from public inputs or check the minimal local ledger."""
import argparse,hashlib,json,math,subprocess,tempfile
from collections import Counter
from fresh_windows import HERE,BASE,FRAME,PART,read,validate,sha,save,dh,Path,records,install
from paragraph_score import CLASSIFIERS,OFFSETS
LEDGER=BASE/'base.jsonl.gz'
TIME=BASE/'timing.json'
def verify(r,i,digest):
    assert r['id']=='p'+str(i) and len(r['hash'])==64 and 'text' not in r
    assert 0<r['n'] and math.isfinite(r['contrast']) and math.isfinite(r['cross'])
    for k in CLASSIFIERS:
        v=r[k]
        assert set(v)=={'margin','raw','clipped'} and isinstance(v['clipped'],bool)
        delta=max(z-u for z,u in zip(v['raw'],OFFSETS[k],strict=True))
        assert abs(delta-v['margin'])<1e-8
    digest.update((r['id']+' '+r['hash']+'\n').encode())
def score(d,checking=False,timing=False):
    folder=d/PART
    info=read(FRAME)
    if checking:assert LEDGER.is_file() and not timing
    seq=hashlib.sha256()
    metrics={k:dict(cold=set(),ms=[],clipped=0) for k in CLASSIFIERS}
    inputs=records(folder/'windows.jsonl')
    margins=[records(folder/(k+'.jsonl')) for k in CLASSIFIERS]
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        with (folder/'windows.jsonl').open('rb') as src:
            subprocess.run(['node',str(HERE/'paragraph-stat.cjs')],stdin=src,stdout=f,check=True)
        f.seek(0)
        n=0
        for source,r,*predictions in zip(inputs,map(json.loads,f),*margins,strict=True):
            assert sha(source['text'])==r['hash'] and source['id']==r['id']
            for k,v in zip(CLASSIFIERS,predictions,strict=True):
                assert v['hash']==r['hash'] and v['id']==r['id']
                r[k]={field:v[field] for field in ('margin','raw','clipped')}
                t=metrics[k];t['ms'].append(v['ms']);t['clipped']+=v['clipped'];t['cold'].add(v['setup'])
            verify(r,n,seq);n+=1
            out.write(json.dumps(r,separators=(',',':'),allow_nan=False).encode()+b'\n')
        assert seq.hexdigest()==info['ordered'] and n==info['rows']
        install(out,LEDGER,True)
    if timing:
        timed={}
        for m,t in metrics.items():
            ms=math.fsum(t['ms'])
            timed[m]=dict(**read(folder/(m+'-component.json')),n=n,cold=sorted(t['cold']),
                          seconds=ms/1000,perInputMs=ms/n,batch=192,clipped=t['clipped'])
        save(TIME,dict(ordered=info['ordered'],hash=dh(LEDGER),timings=timed),False)
    print('Read',n,'inputs',dh(LEDGER))
def cached():
    rows=validate()
    info=read(FRAME)
    times=read(TIME)
    assert times['ordered']==info['ordered'] and times['hash']==dh(LEDGER)
    ledger=list(records(LEDGER))
    seq=hashlib.sha256()
    for i,r in enumerate(ledger):verify(r,i,seq)
    assert seq.hexdigest()==info['ordered'] and len(ledger)==info['rows']
    for k,v in times['timings'].items():
        assert v['component']==k and v['n']==len(ledger) and min(v['cold'])>0
        assert abs(v['seconds']*1000/v['n']-v['perInputMs'])<1e-7
        assert sum(r[k]['clipped'] for r in ledger)==v['clipped']
    for row in rows:
        for x in row['paragraphs']:
            if 'skip' not in x:assert x['n']==ledger[x['raw']]['n']
    return rows,ledger
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    a=p.add_mutually_exclusive_group()
    a.add_argument('--check',action='store_true')
    a.add_argument('--timing',action='store_true')
    args=p.parse_args()
    score(args.cache,args.check,args.timing)
    cached()
