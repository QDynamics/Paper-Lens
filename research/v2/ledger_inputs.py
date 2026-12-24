"""Build unseen offline body cohorts and within-paper frequency controls."""
from pathlib import Path
import csv,sys,hashlib,gzip,json,subprocess,tempfile,shutil,io,zipfile
import duckdb
from mixed import sha,FILES,utf16
from transfer import reference
from shift_prepare import train
from expand import verify,key
from measure import HERE,OUT

SOURCE='0e213d9ad6d7a05e919e99ae8180882bed8b8cbc92812ac1f171296a1d8bf3ff'
OOD='b8b9baedda214ae59aea5f672578f0c43847a852ed445db3ba450df8aac127ef'
def independent(d):
    seen=set()
    for name,digest in [('classifier_input.zip',SOURCE),('ood_real.zip',OOD)]:
        verify(d/name,digest)
        with zipfile.ZipFile(d/name) as z:
            files={entry.filename.split('/')[-1]:entry for entry in z.infolist()}
            if name.startswith('classifier'):
                with z.open(files['test.csv']) as f:
                    seen.update(x['id'] for x in csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')) if x['id'])
            row=files['train.csv' if name.startswith('classifier') else 'test.csv']
            assert row.file_size<71000000
            with z.open(row) as f:
                for row in csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')):
                    if row['src'] not in ('real','chatgpt','ood_real'):continue
                    source=row.get('id','')
                    part='ood' if row['src']=='ood_real' else 'unseen'
                    assert not source or source not in seen
                    if source:seen.add(source)
                    yield dict(part=part,origin='generated' if row['src']=='chatgpt' else 'original',
                        paper=part+'-'+key(source or row['']),domain='quant-ph' if 'quant-ph' in row.get('categories','') else 'other',
                        **{k:row[k] for k in ['abstract','introduction','conclusion']})

def selected(d):
    for name,digest in FILES.items():
        with (d/name).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digest
    db=duckdb.connect(config={'threads':1,'memory_limit':'2700MB','preserve_insertion_order':False})
    db.execute('SET enable_progress_bar=false')
    def file(which,labels=False):return str(d/('dag-'+which+('-labels' if labels else '')+'.parquet'))
    ids={name:dict(db.execute('select "index",sha256(text) from read_parquet(?)',[file(name)]).fetchall()) for name in ('dev','test')}
    sampled={x['paper'] for x in json.load(gzip.open(OUT/'mixed-articles.json.gz'))}
    order=lambda v:sha('ledger:'+str(v))
    rem=sorted(set(ids['dev'])-sampled,key=order)
    fresh=sorted(set(ids['test'])-set(ids['dev'])-sampled,key=order)[:1536]
    assert len(rem)>=4000 and len(fresh)==1536
    for kind,part,keys in [('dev','derive',rem[:3000]),('dev','develop',rem[3000:4000]),('test','prospective',fresh)]:
        subset=' from read_parquet(?) where "index" in ('+','.join(map(str,keys))+')'
        labels_by=dict(db.execute('select "index",token_label_ids'+subset,[file(kind,True)]).fetchall())
        texts=db.execute('select "index",text,tokens'+subset,[file(kind)]).fetchall()
        assert len(texts)==len(labels_by)==len(keys)
        for k,text,tokens in sorted(texts):
            raw=json.loads(tokens)
            labels=json.loads(labels_by[k])
            assert len(raw)==len(labels) and set(labels)<={0,1,2,3}
            yield dict(part=part,paper=k,text=text,digest=ids[kind][k],locations=utf16(text,raw),labels=labels)
        del texts,labels_by
    db.close()

def entries(d):
    for r in reference(d):yield dict(reference=r['set'],text=r['text'])
    excluded=set(json.loads((OUT/'phrase-counts.json').read_bytes())['excluded'])
    for r in train(d):
        if r['paper'] not in excluded:
            for s in r['values']:yield dict(reference='ref',text=s)
    yield from selected(d)
    yield from independent(d)
    for group in ('strict','verified','transfer'):
        with (d/group/'windows.jsonl').open('rb') as f:
            for line in f:
                r=json.loads(line)
                if r['size']!=120 or r['part']=='physics1':continue
                yield dict(sensitivity=True,id=group+':'+r['id'],text=r['text'])
def main(d):
    target=d/'body-study'
    target.mkdir(exist_ok=True)
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g:
        for i,r in enumerate(entries(d)):f.write(json.dumps(r,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
        print('Input',i+1,flush=True)
        f.seek(0)
        subprocess.run(['node','--max-old-space-size=7500',str(HERE/'ledger-input.cjs')],stdin=f,stdout=g,check=True)
        g.seek(0)
        groups={}
        for line in g:
            part=json.loads(line)['part']
            if part not in groups:groups[part]=tempfile.TemporaryFile()
            groups[part].write(line)
        for part,tmp in groups.items():
            tmp.seek(0)
            n=sum(1 for _ in tmp)
            print(part,n,flush=True)
            expected=dict(derive=3000,develop=1000,prospective=1536,unseen=10000,ood=4000)
            if part in expected:assert n==expected[part]
            path=target/(part+'.jsonl')
            tmp.seek(0)
            if path.exists():
                with path.open('rb') as old:
                    for a,b in zip(tmp,old,strict=True):assert a==b
            else:
                with path.open('xb') as new:shutil.copyfileobj(tmp,new)
            tmp.close()
if __name__=='__main__':main(Path(sys.argv[1]))
