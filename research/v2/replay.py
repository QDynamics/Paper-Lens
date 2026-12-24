"""Replay v1.1 on the fixed abstract cohort, without modifying the original reports."""
import argparse
import bisect
import collections
import csv
import hashlib
import json
from pathlib import Path
import random
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
COMMIT = '3289a3db270bd496b6116f05d4285ebc140f1939'

def read(p):
    with p.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))

def auc(h,g):
    ordered = sorted(h)
    return sum(bisect.bisect_left(ordered,x)+bisect.bisect_right(ordered,x)
               for x in g)/(2*len(h)*len(g))

def check(rows):
    pairs = collections.defaultdict(dict)
    for row in rows:
        assert 100*int(row['flagged'])/int(row['tokens']) == float(row['coverage'])
        pairs[row['id']][row['origin']] = row
    assert len(pairs)==9986 and len(rows)==19972
    for key,v in pairs.items():
        assert len(v)==2 and len({r['partition'] for r in v.values()})==1
        p=v['original']['partition']
        if p!='quantum':
            h=hashlib.sha256(('Paper-Lens-v1:'+key).encode()).hexdigest()
            assert p==('cal' if int(h,16)%5==0 else 'other')
    scores={}
    for name,col,cut in [('original_50','coverage',50),('original_100','coverage',100),
                         ('coverage_calibrated','coverage',None),('mean_rank_calibrated','mean_rank',None)]:
        def group(part,origin):
            return [float(x[col]) for x in rows if (part=='all' or x['partition']==part) and x['origin']==origin]
        ref=sorted(group('cal','original'),reverse=True)
        t=cut if cut is not None else ref[len(ref)//20]
        def k(xs):
            return sum(x>=t if cut is not None else x>t for x in xs)
        scores[name]={'threshold':t}
        for part in ['cal','quantum','other','all']:
            h,g=group(part,'original'),group(part,'gpt-3.5-0301')
            scores[name][part]=dict(n=len(h),fp=k(h),tp=k(g),auc=auc(h,g))
    quantum=[tuple(float(v[o][f]) for f in ('coverage','mean_rank') for o in ('original','gpt-3.5-0301'))
             for v in pairs.values() if v['original']['partition']=='quantum']
    def delta(q):
        a,b,c,d=zip(*q)
        return auc(c,d)-auc(a,b)
    rng=random.Random(20261223)
    ds=sorted(delta(rng.choices(quantum,k=len(quantum))) for _ in range(3000))
    scores['quantum_paired_bootstrap']=dict(n=len(quantum),replicates=len(ds),difference=delta(quantum),ci95=[ds[75],ds[-76]])
    return scores

JS = """
const {local}=require('./lib/detect');
const rl=require('node:readline').createInterface({input:process.stdin,crlfDelay:Infinity});
rl.on('line',line=>{
  const r=local(JSON.parse(line));
  const m=r.chunks.reduce((s,c)=>s+c.n*c.index,0)/r.total;
  console.log(JSON.stringify([r.total,r.marked,r.chunks.length,r.score,m]));
});
"""

def replay(data,rows,from_git=False):
    texts=[]
    if data:
        assert hashlib.sha256(data.read_bytes()).hexdigest()=='2f35d70de6d9f23c824dfef2d15917da0e17bfffc3a5e3e8d2c9f33ef0cf5fe2'
        originals=read(data)
        texts=[originals[int(r['id'])-1]['real_abstract' if r['origin']=='original' else 'generated_abstract'] for r in rows]
    else:rows=[]
    cases=json.loads((ROOT/'test/fixtures/generated.json').read_text(encoding='utf8'))
    texts.extend(x['text'] for x in cases)
    folder=HERE/'baseline'
    pinned=json.loads((folder/'files.json').read_bytes())
    for name in ['prose.js','review.js','detect.js','model.json','passage-model.json','passages.js']:
        blob=(folder/'lib'/name).read_bytes()
        assert hashlib.sha256(blob).hexdigest()==pinned[name],name
        if from_git:assert blob==subprocess.check_output(['git','show',COMMIT+':lib/'+name],cwd=ROOT),name
    raw=subprocess.run(['node','-e',JS],cwd=folder,input=''.join(json.dumps(s)+'\n' for s in texts).encode(),
                       stdout=subprocess.PIPE,check=True).stdout
    scored=list(map(json.loads,raw.splitlines()))
    assert len(scored)==len(texts)
    for ref,vals in zip(rows,scored[:len(rows)],strict=True):
        assert [float(ref[k]) for k in ['tokens','flagged','chunks','coverage','mean_rank']]==vals,ref['id']
    return [(r['id'],s[3],s[4]) for r,s in zip(cases,scored[len(rows):],strict=True)]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--pairs',type=Path)
    p.add_argument('--out',type=Path,help='Write to a new file only')
    p.add_argument('--git',action='store_true',help='Also check the six files against the original commit')
    p.add_argument('--cached',action='store_true',help='Verify archived scores and recompute the 30 available cases')
    args=p.parse_args()
    rows=read(HERE/'frozen-abstract.csv')
    scores=check(rows)
    stress=replay(args.pairs,rows,args.git)
    old=ROOT/'reports/engine-review-20261223/metrics.json'
    if old.is_file():
        previous=json.loads(old.read_text(encoding='utf8'))
        for name,v in scores.items():
            if name=='quantum_paired_bootstrap':
                assert previous[name]==v
                continue
            assert previous[name]['threshold']==v['threshold']
            for part,m in v.items():
                if part=='threshold':
                    continue
                ref=previous[name][part]
                assert (ref['fpr']['k'],ref['recall']['k'],ref['auc'],ref['fpr']['n'])==(m['fp'],m['tp'],m['auc'],m['n'])
        expected={x['id']:(x['coverage'],x['mean_rank']) for g in previous['stress'].values() for x in g}
        assert all(expected[k]==(c,m) for k,c,m in stress)
    result=dict(commit=COMMIT,rows=len(rows),metrics=scores,replayed=bool(args.pairs),historical_match=old.is_file(),stress=stress)
    if args.cached or not args.out:
        expected=json.loads((HERE/'results/replay.json').read_bytes())
        for key in ('commit','rows','metrics','stress'):
            assert expected[key]==json.loads(json.dumps(result[key])),key
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with args.out.open('x',encoding='utf8') as f:f.write(json.dumps(result,indent=2)+'\n')
    print('Verified',len(rows),len(stress),scores['mean_rank_calibrated']['quantum'],scores['quantum_paired_bootstrap'])

if __name__=='__main__':
    main()
