"""Fetch the published detector tensor archive plus tokenizer data, without a generator."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'scripts'))
from fetch_classifiers import acquire,valid,ROOT
MANIFEST=json.loads((HERE/'conpara-files.json').read_bytes())
FOLDER=ROOT/'conpara'
REVISION=MANIFEST[0]['sha']
def verify():
    for m in MANIFEST:
        for r in m['files']:
            if not valid(FOLDER/r['name'],r):raise ValueError('Missing or changed data file '+r['name'])
if __name__=='__main__':
    if '--download' in sys.argv:
        for m in MANIFEST[::-1]:
            for r in m['files']:acquire(ROOT,m,r)
    verify()
    print('ConPara public detector and vocabulary verified.')
