"""Reconcile every source hash and reconstruct both classification margins and offline statistics."""
import argparse,json,hashlib,tempfile,math
from pathlib import Path
from dual_windows import INVENTORY,WINDOWS,BASE,PART,read,dh,save,records,sha,cached as inputs,install
from paragraph_score import verify,CLASSIFIERS,prepare_stats
LEDGER=BASE/'scores.jsonl.gz'
TIME=BASE/'timing.json'
def score(d,checking=False,record_time=False):
    folder=d/PART
    if checking:assert LEDGER.exists()
    info=read(INVENTORY)
    prepare_stats(folder)
    seq=hashlib.sha256()
    metrics={k:dict(setups=set(),ms=[],clipped=0) for k in CLASSIFIERS}
    docs=records(folder/'windows.jsonl')
    stats=records(folder/'fixed.jsonl')
    local=[records(folder/(m+'.jsonl')) for m in CLASSIFIERS]
    with tempfile.TemporaryFile() as f:
        n=0
        for item,v,*margins in zip(docs,stats,*local,strict=True):
            assert sha(item['text'])==v['hash'] and item['id']==v['id'] and v['n']==120
            for key,margin in zip(CLASSIFIERS,margins,strict=True):
                assert margin['hash']==v['hash'] and margin['id']==v['id']
                v[key]={k:margin[k] for k in ('margin','raw','clipped')}
                t=metrics[key];t['setups'].add(margin['setup'])
                t['ms'].append(margin['ms']);t['clipped']+=margin['clipped']
            verify(v,seq,n);n+=1
            f.write(json.dumps(v,allow_nan=False,separators=(',',':')).encode()+b'\n')
        assert seq.hexdigest()==info['requests'] and n==info['rows']
        install(f,LEDGER,True)
    if record_time:
        assert not checking
        timings={}
        for k,z in metrics.items():
            x=read(folder/(k+'-component.json'))
            ms=math.fsum(z['ms'])
            timings[k]=dict(**x,n=n,clipped=z['clipped'],cold=sorted(z['setups']),seconds=ms/1000,perInputMs=ms/n,batch=192)
        save(TIME,dict(ledger=dh(LEDGER),input=info['requests'],readings=timings),False)
    print('Archived',n,dh(LEDGER))
def cached():
    rows=inputs()
    info=read(INVENTORY)
    t=read(TIME)
    assert t['ledger']==dh(LEDGER) and t['input']==info['requests']
    scores=list(records(LEDGER))
    digest=hashlib.sha256()
    for i,v in enumerate(scores):
        verify(v,digest,i)
        assert v['n']==120
    assert len(scores)==info['rows'] and digest.hexdigest()==info['requests']
    for k in CLASSIFIERS:
        u=t['readings'][k]
        assert u['n']==len(scores) and u['component']==k and u['clipped']==sum(c[k]['clipped'] for c in scores)
        assert u['seconds']>0 and min(u['cold'])>0 and abs(u['seconds']*1000-len(scores)*u['perInputMs'])<1e-6
    return rows,scores
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--check',action='store_true')
    g.add_argument('--record-time',action='store_true')
    a=p.parse_args()
    score(a.cache,a.check,a.record_time);cached()
