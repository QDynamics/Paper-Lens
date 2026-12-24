"""Check actual application inputs, base decisions, word coordinates and references."""
import argparse,subprocess,tempfile,json
from pathlib import Path
from collections import Counter
from layout_input import documents,BASE,HERE,save,dh
from layout_scores import cache,value,PHYS,BASELINE,REPORT
OUT=BASE/'product.json'
def run(d,check):
    units,ledger=cache()
    with tempfile.TemporaryFile() as f:
        for r,v in zip(documents(d,True,Counter()),units,strict=True):
            assert r['code']==v['code']
            expected={}
            for k,t in v['variants'].items():
                if k!='plain' and not k.startswith('new-'):continue
                m=k.removeprefix('new-')
                if t.get('skip'):expected[m]=t;continue
                x=ledger[t['slot']]
                engine='rank' if t['ref']=='abstract' else 'contrast'
                point=max(BASELINE[t['ref']][engine]['p05'],PHYS[t['role']][engine]['p05'])
                expected[m]=dict(raw=x[engine],rank=x['rank'],cutoff=point,n=t['n'],hash=x['hash'])
            f.write(json.dumps(dict(text=r['text'],role=r['kind'],methods=expected),separators=(',',':')).encode()+b'\n')
        f.seek(0)
        data=json.loads(subprocess.run(['node',str(HERE/'layout-app.cjs')],stdin=f,stdout=subprocess.PIPE,check=True).stdout)
    save(OUT,dict(report=dh(REPORT),**data),check)
    print(data,dh(OUT))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args();run(a.cache,a.check)
