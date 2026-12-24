"""Build disjoint development statistics and two external challenge cohorts."""
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import duckdb
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent

def verify(path,digest):
    with path.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==digest

def key(s):
    return hashlib.sha256(s.encode()).hexdigest()[:20]

def write(path,results):
    path.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf8',
                    newline='\n' if path.parent.name=='lib' else None)

def stream(rows):
    data=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)
    result=subprocess.run(['node','--max-old-space-size=4096',str(HERE/'streams.cjs')],
                          input=data.encode(),stdout=subprocess.PIPE,check=True)
    return [json.loads(s) for s in result.stdout.splitlines()]

def contrast(d,db,base,extra):
    deny=[dict(set='deny',text=x['text']) for x in base+extra]
    dev=[]
    for source in ['arxiv','gemini-2.0-flash','gpt-3.5-turbo']:
        query='SELECT sha256(text), text FROM read_parquet(?) WHERE source=? ORDER BY 1 LIMIT 6600 OFFSET 4500'
        for ident,t in db.execute(query,[str(d/'academic_text.parquet'),source]).fetchall():
            dev.append(dict(set='dev',id=ident[:16],origin=source,text=t))
    assert not set(r['id'] for r in base).intersection(r['id'] for r in dev)
    stats=stream(deny+dev)
    counts=collections.Counter(r['origin'] for r in stats)
    print('Independent development',counts,flush=True)
    assert min(counts.values())>=3000
    profiles={}
    for n in ['60','120']:
        names=list(stats[0]['features'][n])
        X=np.array([[r['features'][n][k] for k in names] for r in stats],dtype='float64')
        w=np.array([(.5 if r['origin']=='arxiv' else .25)/counts[r['origin']] for r in stats])
        center=w@X
        scale=np.maximum(np.sqrt(w@(X-center)**2),1e-6)
        Z=np.clip((X-center)/scale,-4,4)
        human=np.array([r['origin']=='arxiv' for r in stats])
        delta=2*w[~human]@Z[~human]-2*w[human]@Z[human]
        # Regularized, pooled linear contrast. One fixed penalty, no search.
        axis=np.linalg.solve((Z.T*w)@Z+.35*np.eye(len(names)),delta)
        profiles[n]=dict(names=names,center=center.tolist(),scale=scale.tolist(),axis=axis.tolist())
    write(ROOT/'lib/body-statistics.json',profiles)
    write(d/'development.json',dict(counts=counts,ids=[r['id'] for r in stats]))

def scihra(d):
    z=d/'scihra_detect.csv.zip'
    verify(z,'c72ff4376c53263885aa97f11a827cf4c9c33285f8d689c2f298f6098a9fff51')
    csv.field_size_limit(16000000)
    with ZipFile(z) as bundle:
        assert bundle.getinfo('scihra_detect.csv').file_size < 500_000_000
        f=io.TextIOWrapper(bundle.open('scihra_detect.csv'),encoding='utf8',newline='')
        seen=set()
        for r in csv.DictReader(f):
            paper=key(r['source']+' '+r['article_id'])
            assert paper not in seen
            seen.add(paper)
            for tag in ['hgt','art','agt']:
                yield dict(set='revised',id=paper+'-'+tag,paper=paper,origin=tag,part='test',
                           domain=r['category'],text=r[tag])
        assert len(seen)==3000

def opai(d,db):
    p=d/'opai-test.parquet'
    verify(p,'bbc13be5fcb8c162bc07a753959577feb596e49f9784b931c94f583abd356884')
    q='SELECT document_hash_id,version,text,ai_spans_char,edit_operation,ai_char_ratio FROM read_parquet(?) ORDER BY 1,2'
    groups=collections.Counter()
    for paper,version,t,raw,op,ratio in db.execute(q,[str(p)]).fetchall():
        gold=json.loads(raw) if isinstance(raw,str) else raw
        assert all(0<=a<b<=len(t) for a,b in gold)
        assert all(gold[j][0]>=gold[j-1][1] for j in range(1,len(gold)))
        groups[paper]+=1
        yield dict(set='mix',id=key(paper)+'-'+version,paper=key(paper),origin=op,part=version,text=t,gold=gold,ratio=ratio)
    assert len(groups)==266 and set(groups.values())=={9}

def run(d):
    db=duckdb.connect(config={'threads':3,'memory_limit':'1700MB'})
    db.execute('SET enable_progress_bar=false')
    base=[json.loads(s) for s in (d/'windows.jsonl').read_text(encoding='utf8').splitlines()]
    docs=[dict({k:x[k] for k in ('id','part','origin','text')},set='short') for x in base if x['set']=='body']
    additional=list(scihra(d))+list(opai(d,db))
    short=json.loads((ROOT/'test/fixtures/generated.json').read_text(encoding='utf8'))
    for c in 'ABCDE':
        docs.append(dict(set='combo',id=c+'0',part='combo',origin='synthetic',
                         text='\n\n'.join(x['text'] for x in short if x['id'].startswith(c))))
    expanded=stream(docs+additional)
    directory=d/'extra'
    directory.mkdir(exist_ok=True)
    payload=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in expanded)
    dest=directory/'windows.jsonl'
    if dest.exists():
        assert dest.read_text(encoding='utf8')==payload
    else:
        dest.write_text(payload,encoding='utf8')
    print('New panels',collections.Counter(x['set'] for x in expanded),flush=True)
    if '--prepare-only' not in sys.argv:
        contrast(d,db,base,additional)

if __name__=='__main__':
    run(Path(sys.argv[1]))
