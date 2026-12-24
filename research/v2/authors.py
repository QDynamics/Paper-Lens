"""Historical article revisions. No upstream program or non-detector model is run."""
from pathlib import Path
import hashlib,gzip,json,re,sys,subprocess,tempfile
from collections import defaultdict,Counter
from measure import OUT,HERE,dump,rate
from transfer import reference
from validation import join,REF
import numpy as np

files={'test':'995f042d44e87c2d891429e2d30bf22c9f97a4dd9c3799854944325b31a18eb0',
       'dev':'2252147b738a52133f7617b352c7e77639b0efe951adeacb3e371a4cd6dbfadf',
       'train':'6ee44429681edb7eab39a90d9272aa28e79473458d8d5b94cb99394c173ad184'}
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
def key(x):return tuple(map(int,x.rsplit('-',3)[1:]))
def source(d,splits=('dev','train','test')):
    seen=set()
    for part in splits:
        raw=(d/('arxivedits-'+part+'.json')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==files[part]
        for paper,r in json.loads(raw).items():
            assert paper not in seen
            seen.add(paper)
            yield part,paper,r
def normalize(txt):return ' '.join(re.sub(r'\[(?:MATH|EQUATION|CITATION|REF)\]',' ',txt).split())
def manual(r):return r['manual_alignment_paragraph_alignment']+r['manual_alignment_top_k']
def values(r,x):
    table=r[str(key(x)[0])]
    ids=sorted(table,key=key)
    return [normalize(table[k]) for k in ids],ids.index(x)
def windows(d):
    yield from reference(d)
    for split,article,r in source(d):
        paper=sha('arxivedits:'+article)[:18]
        selected=None
        for x,y in sorted(manual(r),key=lambda p:sha('change:'+p[0]+'-'+p[1])):
            a=r[str(key(x)[0])][x]
            b=r[str(key(y)[0])][y]
            if normalize(a)==normalize(b):continue
            selected=[x,y]
            break
        if not selected:yield dict(paper=paper,split=split,skip='no-manual-change');continue
        for origin,label in zip(('before','after'),selected):
            sentences,center=values(r,label)
            yield dict(id=paper+'-'+origin,paper=paper,split=split,origin=origin,
                source=sha(label),sentences=sentences,center=center)
def prepare(d):
    directory=d/'authors'
    directory.mkdir(exist_ok=True)
    with tempfile.TemporaryFile() as f:
        for r in windows(d):f.write(json.dumps(r,ensure_ascii=True).encode()+b'\n')
        f.seek(0)
        raw=subprocess.run(['node','--max-old-space-size=4550',str(HERE/'authors.cjs')],stdin=f,stdout=subprocess.PIPE,check=True).stdout
    rows=[json.loads(l) for l in raw.splitlines()]
    good=[r for r in rows if 'skip' not in r]
    path=directory/'windows.jsonl'
    txt=b''.join(json.dumps(r).encode()+b'\n' for r in good)
    if path.exists():assert path.read_bytes()==txt
    else:path.write_bytes(txt)
    log=dict(total=len({r['paper'] for r in rows}),windows=len(good),
        skipped=[r for r in rows if 'skip' in r],reasons=dict(Counter(r['skip'] for r in rows if 'skip' in r)))
    assert log['total']==751
    dump(OUT/'author-input.json',log)
    print(log['total'],len(good),log['reasons'])
def delta(a,b):
    diff=np.array(b,dtype=float)-np.array(a,dtype=float)
    rng=np.random.default_rng(20261223)
    vals=diff[rng.integers(len(diff),size=(2000,len(diff)))].mean(axis=1)
    return [float(diff.mean()),*np.quantile(vals,[.025,.975]).tolist()]
def evaluate(d):
    path=OUT/'author-scores.json.gz'
    if d is None:rows=json.loads(gzip.decompress(path.read_bytes()))
    else:
        rows=join(d/'authors')
        path.write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode(),mtime=0))
    papers=defaultdict(dict)
    for r in rows:papers[r['paper']][r['origin']]=r
    result={}
    for screen in ('unfiltered','screened'):
        pairs=[(v['before'],v['after']) for v in papers.values() if len(v)==2 and all(r['complete'] and (screen=='unfiltered' or not r['overlap']) for r in v.values())]
        stats=result[screen]=dict(n=len(pairs),parts=dict(Counter(x[0]['split'] for x in pairs)),methods={})
        for metric in ['rank','contrast','desklib','luca']:
            res=stats['methods'][metric]={}
            for p in ['p05','p01']:
                t=REF['body'][metric][p]
                a,b=zip(*[(x[metric]>t,y[metric]>t) for x,y in pairs])
                n=len(a)
                res[p]=dict(cutoff=t,before=rate(sum(a),n),after=rate(sum(b),n),change=delta(a,b),
                    new=rate(sum(y and not x for x,y in zip(a,b)),n),disappeared=rate(sum(x and not y for x,y in zip(a,b)),n),
                    beforePerK=1000*sum(a)/(120*n),afterPerK=1000*sum(b)/(120*n))
            if screen=='screened':
                read=res['p05']
                print(metric,read['before'][:2],read['after'][:2],read['new'][:2],read['change'])
    dest=OUT/'author-revisions.json'
    if d is None:assert result==json.loads(dest.read_bytes())
    else:dump(dest,result)
if __name__=='__main__':
    if sys.argv[1]=='--cached':evaluate(None)
    elif '--prepare' in sys.argv:prepare(Path(sys.argv[1]))
    else:evaluate(Path(sys.argv[1]))
