"""External pressure test of affected-sentence coverage on non-synthetic revisions."""
import argparse, json, subprocess, tempfile
from pathlib import Path
from collections import defaultdict
import numpy as np
from alignment import pairs
from edit_results import compare_regions,metric
from measure import HERE
from conditions_sources import DIR
from matched import save
from inspection_study import dh,read

RAW=DIR/'authored-counts.json'
SUMMARY=DIR/'authored-analysis.json'

def analyze(data):
    assert len({(r['paper'],r['version']) for r in data})==len(data)
    results={}
    for label in data[0]['result']:
        grouped=defaultdict(lambda:np.zeros(7,dtype=np.int64))
        for r in data:
            grouped[r['paper']]+=r['result'][label]
        stack=np.stack([v for k,v in sorted(grouped.items())])
        totals=stack.sum(axis=0)
        matrix=np.stack([stack[:,[0,1,2,5]],stack[:,[0,3,4,5]]],axis=1)
        entry=results[label]=dict(sentences=int(totals[6]),tokens=int(totals[5]))
        if label=='unknown':
            entry.update(word=int(totals[1]),sentence=int(totals[3]))
        elif totals[0]:
            entry.update(compare_regions(matrix))
        else:
            entry.update(word=metric(matrix[:,0].sum(axis=0)),sentence=metric(matrix[:,1].sum(axis=0)))
    for field in ('sentences','tokens'):
        assert results['all'][field]==sum(results[k][field] for k in ('manual','other','kept'))
        assert results['kept'][field]==sum(results[k][field] for k in ('near','away'))
    return dict(papers=len(grouped),versions=len(data),source=dh(RAW),metrics=results)

def run(d):
    with tempfile.TemporaryFile() as a, tempfile.TemporaryFile() as b:
        for pair in pairs(d,'test'):
            a.write(json.dumps(pair).encode()+b'\n')
        a.seek(0)
        subprocess.run(['node',str(HERE/'authored-regions.cjs')],stdin=a,stdout=b,check=True)
        b.seek(0)
        return list(map(json.loads,b))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',nargs='?',type=Path)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    if args.cache is not None:save(RAW,run(args.cache),args.check)
    out=analyze(read(RAW))
    save(SUMMARY,out,args.check)
    print('Version tests',out['papers'],out['versions'],out['metrics']['primary'],dh(SUMMARY))
