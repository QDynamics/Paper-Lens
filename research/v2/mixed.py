"""DAGPap24, frozen sample with overlapping IDs explicitly excluded from validation."""
import gzip,hashlib,json,subprocess,tempfile,re,sys,shutil
from pathlib import Path
import duckdb
from measure import OUT,HERE,dump
from transfer import reference

FILES={'dag-dev.parquet':'b10730090ece7ca3cd5ad9fd2163d74f17c72024c6f28181b7e9f05b9312935e',
       'dag-test.parquet':'38dc1ff1aa5f47ba736fa12863b3eb4cdff8755947eae3e757beaf35698d7f94',
       'dag-dev-labels.parquet':'aa3167ed11f6651323f6ac1382fcdca8787316b60b052d472e1700d9e43e8dac',
       'dag-test-labels.parquet':'6ad83d08f9149be0edad6564bcae127d2c1ca304887aeff6b54318eba98a1351'}
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
def utf16(text,tokens):
    # Keep Python's exact Unicode split chunks, in the application's coordinates.
    extra=0
    spans=[]
    j=0
    for match in re.finditer(r'\S+',text):
        t=match.group()
        assert t==tokens[j]
        first=match.start()+extra
        extra+=len(t.encode('utf-16-le'))//2-len(t)
        spans.append([first,match.end()+extra])
        j+=1
    assert j==len(tokens)
    return spans

def records(d):
    for name,h in FILES.items():
        with (d/name).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    db=duckdb.connect(config={'threads':1,'memory_limit':'3000MB','preserve_insertion_order':False})
    db.execute('SET enable_progress_bar=false')
    def paths(k):return [str(d/('dag-'+k+tag+'.parquet')) for tag in ('','-labels')]
    tables={}
    for part,n in [('dev',5000),('test',20000)]:
        rows=db.execute('select "index",sha256(text),sha256(token_label_ids::varchar) from read_parquet(?) a join read_parquet(?) b using ("index")',paths(part)).fetchall()
        tables[part]={k:(h,t) for k,h,t in rows}
        assert len(rows)==len(tables[part])==len(set(h for _,h,t in rows))==n
    for k,(h,_) in tables['dev'].items():assert h==tables['test'][k][0]
    print('All development papers recur in the test archive. Same label hashes:',sum(x==tables['test'][k] for k,x in tables['dev'].items()),flush=True)
    for part,n in [('dev',512),('test',1536)]:
        keys=sorted(tables[part],key=lambda i:sha('paper-lens-mixed:'+str(i)))[:n]
        print('Fixed',part,n,'reused',sum(k in tables['dev'] for k in keys) if part=='test' else 0,flush=True)
        # Ordering the full joined JSON columns can require a very large
        # contiguous block. Scan each file once and sort only selected IDs.
        select=' from read_parquet(?) where "index" in ('+','.join(map(str,keys))+')'
        labels_by=dict(db.execute('select "index",token_label_ids'+select,[paths(part)[1]]).fetchall())
        texts=db.execute('select "index",text,tokens'+select,[paths(part)[0]]).fetchall()
        assert len(labels_by)==len(texts)==n
        for k,t,w in sorted(texts):
            a=labels_by[k]
            tokens=json.loads(w)
            labels=json.loads(a)
            assert len(tokens)==len(labels) and set(labels)<={0,1,2,3}
            yield dict(part=part,paper=k,text=t,labels=labels,digest=tables[part][k][0],
                       locations=utf16(t,tokens),reused=part=='test' and k in tables['dev'])
        del texts,labels_by

def run(d):
    target=d/'mixed'
    target.mkdir(exist_ok=True)
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out:
        for rows in [reference(d),records(d)]:
            for r in rows:inp.write(json.dumps(r,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
        inp.seek(0)
        print('Input prepared',flush=True)
        subprocess.run(['node','--max-old-space-size=5800',str(HERE/'mixed.cjs')],stdin=inp,stdout=out,check=True)
        out.seek(0)
        seen=set()
        excluded=[]
        articles=[]
        with tempfile.TemporaryFile() as stream:
            for line in out:
                r=json.loads(line)
                if 'proof' in r:
                    excluded.append(r['proof'])
                    continue
                if 'article' in r:
                    articles.append(r['article'])
                    continue
                assert r['id'] not in seen and sum(r['origin'])==r['n']
                seen.add(r['id'])
                stream.write(line)
            stream.seek(0)
            assert len(articles)==2048
            path=target/'windows.jsonl'
            if path.exists():
                with path.open('rb') as old:
                    for a,b in zip(stream,old,strict=True):assert a==b
            else:
                with path.open('xb') as dst:shutil.copyfileobj(stream,dst)
    raw=json.dumps(articles,separators=(',',':')).encode()
    path=OUT/'mixed-articles.json.gz'
    if path.exists():assert gzip.decompress(path.read_bytes())==raw
    else:path.write_bytes(gzip.compress(raw,mtime=0))
    print('Windows',len(seen),'documents',len(articles),flush=True)
    assert set(r['id'] for r in excluded)<=seen
    (target/'proof-windows.json').write_bytes(json.dumps(excluded,indent=1).encode())
    print('Proof windows kept in original benchmark only',len(excluded))
if __name__=='__main__':run(Path(sys.argv[1]))
