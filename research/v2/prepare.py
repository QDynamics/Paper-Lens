"""Recover exact frozen rows from two pinned public datasets. Local use only."""
import csv, json, hashlib, subprocess, sys
from pathlib import Path
import duckdb

HERE = Path(__file__).resolve().parent
def read(p):
    with (HERE/p).open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))
def stable(k):
    return hashlib.sha256(('v2-body:'+k).encode()).hexdigest()
def extract(folder):
    for key,digest in [('academic_text.parquet','fa0b656a78775069c0f24116a1d369b6c7f70caf2d180fe4b3b32f677875bf9a'),
                       ('pairs.csv','2f35d70de6d9f23c824dfef2d15917da0e17bfffc3a5e3e8d2c9f33ef0cf5fe2')]:
        with (folder/key).open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==digest
    db=duckdb.connect(config={'threads':3,'memory_limit':'1500MB'})
    db.execute('SET enable_progress_bar=false')
    known={(r['source'],r['id']):float(r['coverage']) for r in read('frozen-body.csv')}
    rows=[]
    for source,label in [('arxiv',0),('gpt-3.5-turbo',1),('gemini-2.0-flash',1)]:
        q="SELECT sha256(text) AS id,text FROM read_parquet(?) WHERE source=? AND label=? ORDER BY id LIMIT 4500"
        group=[]
        for key,text in db.execute(q,[str(folder/'academic_text.parquet'),source,label]).fetchall():
            key=key[:16]
            if (source,key) in known:
                group.append(dict(set='body',id=key,origin=source,text=text,old=known.pop((source,key))))
        assert len(group)==2000
        for i,r in enumerate(sorted(group,key=lambda r:stable(r['id']))):
            r['part']='cal' if i<1000 else 'test'
            rows.append(r)
    assert not known
    pairs=read(folder/'pairs.csv')
    for r in read('frozen-abstract.csv'):
        if r['partition']=='other':
            continue
        a=pairs[int(r['id'])-1]
        rows.append(dict(set='abstract',id=r['id'],origin=r['origin'],part=r['partition'],
                         text=a['real_abstract' if r['origin']=='original' else 'generated_abstract'],
                         old=float(r['coverage'])))
    short=json.loads((HERE/'../../test/fixtures/generated.json').read_text(encoding='utf8'))
    for r in short:
        rows.append(dict(set='stress',id=r['id'],origin='synthetic',text=r['text'],part=r['genre']))
    assert len(rows)==6000+4554+30
    payload=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)
    out=subprocess.run(['node',str(HERE/'windows.cjs')],input=payload.encode(),stdout=subprocess.PIPE,check=True)
    (folder/'windows.jsonl').write_bytes(out.stdout)
    print('Ready',len(rows),'rows')
if __name__=='__main__':
    extract(Path(sys.argv[1]).resolve())
