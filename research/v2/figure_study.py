"""Independent labeled figure prose. Stage source data privately before any score is opened."""
from pathlib import Path
import json,sys,hashlib,collections,tempfile,subprocess,gzip,shutil
import duckdb
from mixed import utf16,sha,FILES
from measure import ROOT,HERE,OUT,load
from temporal_eval import known

def papers(d,quarters=False):
    for name,h in FILES.items():
        with (d/name).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    db=duckdb.connect(config={'threads':1,'memory_limit':'3000MB','preserve_insertion_order':False})
    db.execute('SET enable_progress_bar=false')
    def path(split,suffix=''):return str(d/('dag-'+split+suffix+'.parquet'))
    def docs(which):
        return dict(db.execute('SELECT "index",sha256(text) FROM read_parquet(?)',[path(which)]).fetchall())
    ids=docs('test');used=set(docs('dev'))
    used.update(x['paper'] for x in json.load(gzip.open(OUT/'mixed-articles.json.gz')))
    for phase in ('derive','develop','prospective'):
        with (d/'body-study'/(phase+'.jsonl')).open('rb') as f:
            for line in f:
                r=json.loads(line)
                assert ids[r['paper']]==r['digest']
                used.add(r['paper'])
    assert len(ids)==20000 and len(set(ids.values()))==len(ids)
    if quarters:
        prior=json.load(gzip.open(OUT/'fig-study-index.json.gz'))
        assert all(ids[x['paper']]==x['digest'] and x['paper'] not in used for x in prior)
        used.update(x['paper'] for x in prior)
    prefix,cal,total=('quarters:',768,1792) if quarters else ('figure-audit:',1536,5632)
    keys=sorted(set(ids)-used,key=lambda x:sha(prefix+str(x)))
    assert len(keys)>=total and not used.intersection(keys)
    print('Reserved',len(used),'fresh',len(keys),'selected',total,flush=True)
    for part,selected in [('cal',keys[:cal]),('test',keys[cal:total])]:
        for start in range(0,len(selected),1024):
            sub=selected[start:start+1024]
            query=' FROM read_parquet(?) WHERE "index" IN ('+','.join(map(str,sub))+')'
            labels=dict(db.execute('SELECT "index",token_label_ids'+query,[path('test','-labels')]).fetchall())
            documents=db.execute('SELECT "index",text,tokens'+query,[path('test')]).fetchall()
            assert len(labels)==len(documents)==len(sub)
            for paper,text,tokens in sorted(documents):
                y=json.loads(labels[paper]);seq=json.loads(tokens)
                assert len(seq)==len(y) and set(y)<={0,1,2,3} and ids[paper]==sha(text)
                yield dict(paper=paper,part=part,text=text,labels=y,locations=utf16(text,seq),digest=ids[paper])
            del labels,documents
    db.close()

def save(path,blob):
    if path.exists():
        assert path.read_bytes()==blob,path.name
    else:
        with path.open('xb') as f:f.write(blob)
def store(path,rows):
    if path.exists():assert json.load(gzip.open(path))==rows,path.name
    else:save(path,gzip.compress(json.dumps(rows,separators=(',',':')).encode('utf8'),mtime=0))
def read_unlabeled(path):
    with path.open('rb') as f:yield from (json.loads(l) for l in f)
def store_jsonl(path,rows):
    data=b''.join(json.dumps(r,ensure_ascii=True,separators=(',',':')).encode()+b'\n' for r in rows)
    save(path,data)

def prepare(d):
    project=d/'figure-study'
    project.mkdir(exist_ok=True)
    selected=project/'selected.jsonl'
    if not selected.exists() or '--rebuild' in sys.argv:
        with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out:
            def emit(r):src.write(json.dumps(r,separators=(',',':'),ensure_ascii=True).encode()+b'\n')
            for r in known(d):emit(r)
            for r in load(d/'temporal'/'windows.jsonl'):
                if r['part']=='early' and r['origin']!='caption':emit(dict(reference='ref',text=r['text']))
            for r in papers(d):emit(r)
            src.seek(0)
            subprocess.run(['node','--max-old-space-size=5400',str(HERE/'figure-extract.cjs')],stdin=src,stdout=out,check=True)
            out.seek(0)
            if selected.exists():
                with selected.open('rb') as prev:
                    for a,b in zip(out,prev,strict=True):assert a==b
            else:
                with selected.open('xb') as new:shutil.copyfileobj(out,new)
    opened=list(read_unlabeled(selected))
    assert len(opened)==len({a['paper'] for a in opened})==5632
    ordered=sorted([r for r in opened if r['part']=='test' and not r['seen'] and not r['fitted']],
        key=lambda r:sha('figure-reading:'+str(r['paper'])))
    used=set();blind=[]
    for bucket in ('mention','cue'):
        n=0
        for row in ordered:
            if row['paper'] in used:continue
            item=next((r for r in row['inspect'] if r['bucket']==bucket),None)
            if not item:continue
            used.add(row['paper'])
            blind.append(dict(paper=row['paper'],slot=item['slot'],text=item['text'],bucket=bucket,hash=sha(item['text'])))
            n+=1
            if n==20:break
        assert n==20
    blind.sort(key=lambda r:sha('blind-reading:'+r['hash']))
    preview=ROOT/'test-output'/'figure-blind.json'
    preview.parent.mkdir(exist_ok=True)
    save(preview,(json.dumps([dict(id=i+1,text=r['text']) for i,r in enumerate(blind)],ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    store(OUT/'fig-reading-index.json.gz',[{k:v for k,v in r.items() if k!='text'} for r in blind])
    rows=[];index=[]
    count=collections.Counter()
    for a in opened:
        r={k:v for k,v in a.items() if k not in ('inspect','records')}
        r['choices']=[]
        for record in a['records']:
            choices=[]
            for j,(n,form) in enumerate([(120,'raw'),(120,'spaced'),(60,'raw'),(60,'spaced')]):
                text=record['views'][j]
                name=str(a['paper'])+'-'+str(record['slot'])+'-'+str(n)+'-'+form
                choices.append(name)
                rows.append(dict(id=name,paper=a['paper'],n=n,form=form,text=text))
            r['choices'].append(dict(slot=record['slot'],views=choices,arm=record['arm'],reading=record['reading'],groups=record['groups']))
            count[(r['part'],record['arm'])]+=1
        index.append(r)
    assert len(rows)==len({x['id'] for x in rows})
    store_jsonl(project/'windows.jsonl',rows)
    store(OUT/'fig-study-index.json.gz',index)
    print(count,'inputs',len(rows),'blind review',len(blind),flush=True)

if __name__=='__main__':prepare(Path(sys.argv[1]))
