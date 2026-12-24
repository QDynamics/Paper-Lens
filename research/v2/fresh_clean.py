"""Remove potential direct reference and conversion fragments before development selection."""
import argparse,json,hashlib,subprocess,tempfile
from fresh_direction import HERE,ROOT,PART,BASE,Path,WEIGHTS,SPEC,MARGINS,FRAME,records,dh,read,save,pins,install
FILTER=BASE/'clean.json'
RATINGS=BASE/'rating.jsonl.gz'
RECORD=BASE/'filter.json'
EXCLUDE=set('al et http https url www com org email e mail doi pdf ii iii iv vi vii pre re fig figs eq eqs ref refs'.split())
def filter_weights(d,verify):
    meta=read(SPEC)
    assert meta['weights']==dh(WEIGHTS) and meta['source']==pins() and meta['cohort']==dh(FRAME)
    full=read(WEIGHTS)
    kept=[];dropped=[]
    for k,v in full:
        if k.startswith('w/') and set(k[2:].split())&EXCLUDE:dropped.append(k)
        else:kept.append([k,v])
    save(FILTER,kept,verify)
    source=d/PART/'windows.jsonl'
    if verify:assert RATINGS.exists()
    seq=hashlib.sha256();changes=0
    with tempfile.TemporaryFile() as out:
        with source.open('rb') as f:
            subprocess.run(['node',str(HERE/'fresh-filter.cjs'),str(FILTER)],stdin=f,stdout=out,check=True)
        out.seek(0)
        for v,m in zip(map(json.loads,out),records(MARGINS),strict=True):
            assert m['id']==v['id'] and m['hash']==v['hash']
            assert abs(v['raw']-v['lexical']-v['grammar'])<1e-8
            seq.update((v['id']+' '+v['hash']+'\n').encode())
            changes+=int(abs(v['raw']-m['raw'])>1e-8)
        assert seq.hexdigest()==read(FRAME)['ordered']
        install(out,RATINGS,True)
    info=dict(history=dh(SPEC),raw=dh(MARGINS),dropped=dropped,keep=len(kept),definition=dh(FILTER),changed=changes,
              script=dh(HERE/'fresh-filter.cjs'),final=dh(RATINGS))
    save(RECORD,info,verify)
    print(dropped,len(kept),changes,dh(RECORD))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    filter_weights(a.cache,a.check)
