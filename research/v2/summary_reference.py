"""Transfer record for expert figure summaries. Never calibrate on these error counts."""
import json,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
OUT=HERE/'results'
FILE=HERE.parents[1]/'lib'/'references'/'figure-summary.json'
def read(s):return json.loads((OUT/(s+'.json')).read_bytes())
def build():
    old=read('transfer')['screened']
    new=read('cross-results')['earlier']['expert']['methods']
    out={}
    for n in (60,120):
        data=old['ana-figure'+str(n)]
        methods=out['figure'+str(n)]={}
        for m in ['contrast','desklib','luca',*(['edits','cross'] if n==120 else [])]:
            block=methods[m]={}
            for k in ('physics-p05','physics-p01','general-p05','general-p01'):
                if m in ['contrast','desklib','luca']:
                    y=data['methods'][m][k]
                    threshold=y['t'];rate=y['fpr']
                    if m=='contrast' and n==120:
                        assert new[m][k]['fp']==rate and new[m][k]['cutoff']==threshold
                else:
                    y=new[m][k];threshold=y['cutoff'];rate=y['fp']
                assert data['h']==rate[1] and rate[0]/rate[1]==rate[2]
                block[k]={'threshold':threshold,'rate':rate}
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    text=json.dumps(build(),allow_nan=False,separators=(',',':'))+'\n'
    if p.parse_args().check:assert FILE.read_bytes()==text.encode()
    else:FILE.write_bytes(text.encode())
    print('Checked expert figure summary reference counts')
