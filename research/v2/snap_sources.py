"""Screen fixed public LaTeX and extracted-paper passages. No model calls or scores."""
import argparse,collections,csv,gzip,hashlib,io,json,re,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile
import duckdb
from fetch_public import PUBLIC,check
from measure import HERE,OUT,load
from matched import earlier,save,fingerprint
from quarters import install
from mixed import sha

PARTS=('validation','test')
FORMS=('latex','text')
INDEX=OUT/'snap-index.jsonl.gz'
SCREEN=OUT/'snap-screen.json'
def old_ids(d):
    ids=set()
    def record(key):
        if not key:return
        m=re.fullmatch(r'(\d{4}\.\d{4,5})(?:v[0-9]+)?',key)
        if m:ids.add(m[1])
    for name in ['classifier_input.zip','ood_real.zip','test-cc.zip']:
        check(d/name,PUBLIC[name][1])
        with ZipFile(d/name) as z:
            for entry in z.infolist():
                if not entry.filename.endswith('.csv'):continue
                with z.open(entry) as f:
                    for r in csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')):record(r.get('id',''))
    for tag in ['dev','train','test']:
        name='arxivedits-'+tag+'.json'
        check(d/name,PUBLIC[name][1])
        for key in json.loads((d/name).read_bytes()):record(key)
    return ids

def selected(d,meta):
    con=duckdb.connect(':memory:',config={'threads':2,'memory_limit':'1600MB',
                    'autoload_known_extensions':False,'autoinstall_known_extensions':False})
    con.execute('SET enable_progress_bar=false')
    papers={k:set() for k in PARTS}
    ids=set()
    for part in PARTS:
        for form in FORMS:
            name='snap-'+form+'-'+part+'.parquet'
            check(d/name,PUBLIC[name][1])
            layout='rendering' if form=='text' else "'source'"
            q=f'SELECT id, arxiv_id,label,register,model,{layout},text FROM read_parquet(?) ORDER BY id'
            rows=con.execute(q,[str(d/name)]).fetchall()
            count=collections.Counter()
            missing=collections.Counter()
            missing_ids=[]
            choices={}
            for ident,paper,label,register,model,rendering,text in rows:
                assert ident not in ids
                ids.add(ident)
                assert label in [0,1,2] and register in ['prose','proof','table'] and text
                if not paper:
                    missing[register+'-'+str(label)+'-'+rendering]+=1
                    missing_ids.append(ident)
                    continue
                assert re.fullmatch(r'\d{4}\.\d{4,5}',paper),paper
                papers[part].add(paper)
                key=paper,register,label
                count[key]+=1
                if register=='table':continue
                order=sha('snap-v1:'+ident)
                if key not in choices or choices[key][0]>order:
                    choices[key]=(order,dict(id=ident,part=part,form=form,paper=paper,register=register,label=label,
                                              model=model,layout=rendering,text=text))
            table=sum(n for (_,reg,_),n in count.items() if reg=='table')
            info=dict(rows=len(rows),tables=table,retained=len(choices),multiple=sum(v>1 for k,v in count.items() if k[1]!='table'),
                      missingIds=len(missing_ids),missing=dict(missing),missingHash=fingerprint(missing_ids))
            meta[form+'-'+part]=info
            print(form,part,info,flush=True)
            for key,(_,rec) in sorted(choices.items()):yield dict(**rec,multiplicity=count[key])
    assert not papers['validation'].intersection(papers['test'])
    con.close()

def history(d):
    yield from earlier(d)
    for path in ['matched-study','matched-app','matched']:
        for r in load(d/path/'windows.jsonl'):yield dict(reference='historical',text=r['text'])
    from matched import packages
    from matched_lock import ROLES,lock
    for (_,original),draft in zip(packages(d),lock(),strict=True):
        for key in ROLES:
            for table in (original,draft):yield dict(reference='historical',text=table[key])

def windows(d,part):
    folder=d/('snap-'+part)
    return folder/'windows.jsonl'
def prepare(d,compare=False):
    if compare and not (INDEX.is_file() and SCREEN.is_file()):raise FileNotFoundError('Missing archived results')
    prior=old_ids(d)
    counts={}
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        def emit(r):f.write(json.dumps(r,separators=(',',':'),ensure_ascii=True).encode()+b'\n')
        for r in selected(d,counts):emit(r)
        n=0
        for r in history(d):
            emit(r);n+=1
        print('History',n,flush=True)
        f.seek(0)
        subprocess.run(['node','--max-old-space-size=7500',str(HERE/'snap-select.cjs')],stdin=f,stdout=out,check=True)
        out.seek(0)
        samples=[];links=[];stats=None;storage={k:{} for k in PARTS}
        for raw in out:
            rec=json.loads(raw)
            if 'link' in rec:links.append(rec);continue
            if 'count' in rec:stats=rec;continue
            for item in rec['cells']:
                if 'hash' not in item:continue
                t=item.pop('text')
                assert sha(t)==item['hash']
                storage[rec['part']][item['hash']]=t
            samples.append(rec)
    assert stats and stats['count']==len(samples) and stats['history']==n
    papers={r['paper'] for r in samples}
    stats.update(byFile=counts,historyIds=len(prior),exact=sorted(prior&papers),
                 registered=len(papers),numLinks=len(links))
    flags={k:set(stats[k]) for k in ('earlier','within','exact')}
    index={s['id']:s for s in samples}
    assert len(index)==len(samples)
    for link in links:
        i,j=link['link']
        a,b=index[i],index[j]
        assert all(a[k]==b[k] for k in ['label','paper','register','model','part'])
        assert a['form']=='latex' and b['form']=='text' and 'other' not in a and 'other' not in b
        a.update(other=j,dice=link['dice']);b.update(other=i,dice=link['dice'])
    for s in samples:s['excluded']=[k for k,v in flags.items() if s['paper'] in v]
    stats['split']={}
    for part in PARTS:
        group=[s for s in samples if s['part']==part]
        meta=stats['split'][part]=dict(selected=len(group),papers=len({r['paper'] for r in group}),
                clean=sum(not r['excluded'] for r in group),cleanPapers=len({r['paper'] for r in group if not r['excluded']}),
                excluded={k:len({r['paper'] for r in group if k in r['excluded']}) for k in flags},inputs=len(storage[part]))
        path=windows(d,part)
        if not compare:path.parent.mkdir(exist_ok=True)
        elif not path.is_file():raise FileNotFoundError(path)
        with tempfile.TemporaryFile() as tmp:
            for h,t in storage[part].items():
                tmp.write(json.dumps(dict(id=h,text=t),separators=(',',':')).encode()+b'\n')
            install(tmp,path)
        print(part,meta,flush=True)
    save(SCREEN,stats,compare)
    with tempfile.TemporaryFile() as temp:
        for s in samples:temp.write(json.dumps(s,separators=(',',':'),ensure_ascii=True).encode()+b'\n')
        install(temp,INDEX,True)
    print('Source index',fingerprint(samples))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='Verify frozen records and existing local inputs')
    mode.add_argument('--prepare',action='store_true',help='Rebuild local inputs and compare with the pinned index')
    a=p.parse_args()
    if a.prepare and not (INDEX.is_file() and SCREEN.is_file()):
        p.error('The frozen source index and screening totals are required for replay')
    prepare(a.cache,a.check)
