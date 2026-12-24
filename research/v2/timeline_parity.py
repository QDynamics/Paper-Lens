"""Reparse original sources, verify prior and current offsets and both report cutoffs."""
from timeline_prepare import chosen,BASE,ROOT,HERE,compact,dh,save
from timeline_score import cached
from timeline_reference import DEST
from pathlib import Path
import argparse,json,subprocess,tempfile
OUT=BASE/'parity.json'
def check_product(d,check):
    ordered=cached()
    passed=direct=0
    with tempfile.TemporaryFile() as f:
        for r,(x,source) in zip(ordered,chosen(d),strict=True):
            assert x['paper']==r['paper']
            tests=[]
            for k,v in r['changes'].items():
                name=k.removeprefix('direct-')
                direct+=int(name!=k)
                tests.append(dict(body=source[name],completion=name.startswith('complete'),direct=name!=k,expected=v))
            passed+=len(tests)
            f.write(compact(dict(first=source['initial'],original=source['original'],tests=tests))+b'\n')
        f.seek(0)
        summary=json.loads(subprocess.run(['node',str(HERE/'timeline-parity.cjs')],stdin=f,
                        check=True,stdout=subprocess.PIPE).stdout)
    assert summary['papers']==len(ordered) and summary['pairs']+summary['unchanged']==passed
    assert summary['budgets']==summary['pairs']*2
    assert summary['ranges']>=summary['terms']>summary['pairs']>0
    print('Abstract revision application',summary,'direct comparisons',direct)
    save(OUT,dict(reference=dh(DEST),compared=summary,direct=direct),check)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    check_product(a.source,a.check)
