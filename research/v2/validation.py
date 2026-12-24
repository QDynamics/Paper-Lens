"""Additional evidence with no adjustment to fitted contrasts or the operating point."""
from pathlib import Path
import collections
import json
import csv
import gzip
import io
import hashlib
import subprocess
import sys
import duckdb
import numpy as np
from expand import opai
from measure import load,dump,rate,OUT,ROOT,HERE

REF=json.loads((ROOT/'lib/budgets.json').read_text(encoding='utf8'))

def freeze(path,value):
    if path.exists() or '--cached' in sys.argv:
        assert json.loads(path.read_bytes())==value,path.name
    else:dump(path,value)

def join(directory):
    rows=load(directory/'windows.jsonl')
    for e in ('luca','desklib'):
        scores=load(directory/(e+'.jsonl'))
        for r,z in zip(rows,scores,strict=True):
            assert r['id']==z['id'] and hashlib.sha256(r['text'].encode('utf8')).hexdigest()==z['hash']
            r[e]=z['margin']
            r[e+'_clip']=z['clipped']
            r['hash']=z['hash']
    for x in rows:
        del x['text']
        x['complete']=not x['luca_clip'] and not x['desklib_clip']
    return rows

def papercis(rows):
    # Cluster the comparison by manuscript, retaining all included drafts.
    by=collections.defaultdict(lambda:[0,0,0])
    for v in rows:
        acc=by[v['paper']]
        acc[0]+=v['tp'];acc[1]+=v['fp'];acc[2]+=v['gold']
    a=np.asarray(list(by.values()),dtype=int)
    rng=np.random.default_rng(20261223)
    def pair(totals):
        tp,fp,gold=totals.T
        with np.errstate(invalid='ignore',divide='ignore'):
            return np.column_stack([tp/(tp+fp),tp/gold])
    vals=pair(a[rng.integers(len(a),size=(1000,len(a)))].sum(axis=1))
    point=pair(a.sum(axis=0,keepdims=True))
    result={}
    for j,key in enumerate(['precision','recall']):
        if np.isfinite(point[0,j]):
            result[key]=[float(point[0,j]),*np.nanquantile(vals[:,j],[.025,.975]).tolist()]
        else:result[key]=None
    return result

def revisions(d):
    dest=OUT/'revision-counts.json.gz'
    if d:
        db=duckdb.connect()
        payload=''.join(json.dumps(r,ensure_ascii=True)+'\n' for r in opai(d,db))
        raw=subprocess.run(['node',str(HERE/'change-test.cjs')],input=payload.encode(),stdout=subprocess.PIPE,check=True)
        changes=[{k:v for k,v in json.loads(x).items() if k in {'paper','version','tp','fp','gold','n'}} for x in raw.stdout.splitlines()]
        if dest.exists():assert json.loads(gzip.decompress(dest.read_bytes()))==changes
        else:dest.write_bytes(gzip.compress(json.dumps(changes).encode('utf8'),mtime=0))
    else:changes=json.loads(gzip.decompress(dest.read_bytes()))
    assert len(changes)==2394
    out={}
    for k in ['v'+str(i) for i in range(9)]+['all']:
        sample=[x for x in changes if k=='all' or x['version']==k]
        out[k]={**papercis(sample),**{field:sum(x[field] for x in sample) for field in ['n','gold','tp','fp']},
                'changedDocs':sum(x['tp']+x['fp']>0 for x in sample),'nDocs':len(sample)}
    current=OUT/'revision-accuracy-release.json'
    freeze(current,out)
    print('Version comparison v1 / v8',out['v1'],out['v8'])
    from measure import reload
    windows=[x for x in reload(OUT/'scores.csv.gz') if x['set']=='span']
    cis={}
    for part in ['all','v0','v1','v4','v8']:
        cis[part]={}
        for e in ['legacy50','rank','contrast','desklib','luca']:
            rows=[]
            for r in windows:
                if part!='all' and r['part']!=part:continue
                flagged=r['coverage']>=50 if e=='legacy50' else r[e]>REF['short'][e]['p05']
                rows.append(dict(paper=r['paper'],gold=r['y'],tp=r['y'] if flagged else 0,fp=(r['tokens']-r['y']) if flagged else 0))
            cis[part][e]=papercis(rows)
    freeze(OUT/'localization-ci.json',cis)

def challenge(d):
    old=json.loads((OUT/'challenge.json').read_bytes()) if not d else None
    rows=join(d/'challenge') if d else old['rows']
    for r in rows:
        ref=r['ref']
        r['suggestions']={e:bool(r[e]>c['p05']) for e,c in REF.get(ref,{}).items() if e!='coverage'}
    freeze(OUT/'challenge.json',dict(rows=rows,order=json.loads((d/'challenge/changes.json').read_text(encoding='utf8')) if d else old['order']))
    for role in ['abstract','introduction','interpretation','reordered','caption']:
        points=[x for x in rows if x['part']==role]
        print(role,len(points),{e:sum(r['suggestions'][e] for r in points) for e in points[0]['suggestions']})

def physics(d):
    rows=join(d/'verified') if d else json.loads((OUT/'physics-scores.json').read_bytes())
    with (OUT/'physics-index.csv').open(encoding='utf8') as f:
        papers=list(csv.DictReader(f))
    result=dict(status=dict(collections.Counter(x['status'] for x in papers)),
              papers=len(papers),windows=len(rows),partitions={})
    freeze(OUT/'physics-scores.json',rows)
    for part in ('physics1','physics2','all'):
        data=[x for x in rows if part=='all' or x['part']==part]
        report=result['partitions'][part]={}
        for kind,k in [('abstract',0),('introduction',60),('introduction',120),('figure',60),('figure',120),('caption',0)]:
            cells=[x for x in data if x['origin']==kind and x['size']==k]
            common=[x for x in cells if x['complete']]
            assert len(set(x['paper'] for x in common))==len(common)
            report[kind+str(k)]=rec=dict(n=len(cells),complete=len(common),eligible=sum(1 for x in papers if part=='all' or x['split']==part))
            if not common:continue
            panel='abstract' if kind=='abstract' else 'short' if k==60 else 'body'
            # Captions have no operating point in the product. Transfer at
            # one fixed budget is shown only as a counterfactual stress check.
            for e in ['legacy50','rank','desklib','luca']+(['contrast'] if k else []):
                tests={}
                for budget in ('p05','p01'):
                    hits=sum(1 for x in common if (x['coverage']>=50 if e=='legacy50' else x[e]>REF[panel][e][budget]))
                    tests[budget]=dict(rate=rate(hits,len(common)),fpK=1000*hits/sum(x['n'] for x in common))
                rec[e]=tests
            if part=='all':print(kind,k,len(common),{k:round(v['p05']['rate'][2],4) for k,v in rec.items() if isinstance(v,dict)})
    freeze(OUT/'physics.json',result)
if __name__=='__main__':
    for job in sys.argv[2:]:
        {'physics':physics,'revisions':revisions,'challenge':challenge}[job](None if sys.argv[1]=='--cached' else Path(sys.argv[1]))
