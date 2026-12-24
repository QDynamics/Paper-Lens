"""Disjoint paper splits for whole scientific paragraph readings. Read static Parquet only."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,json,hashlib,subprocess,tempfile,duckdb
from field_input import HERE,load,previous,public_ids,sha,read,RECEIPT,fingerprint,save,check,PUBLIC,dh
from revision_select import LIST,record,table

BASE=HERE/'paragraphs'
PANEL=BASE/'panel.json'
PART='paragraphs'
TASKS=['direct_rewrite','notes','continuation','topic']
PAIRED=TASKS[:2]
SUPPLY={'h':('human',1000),'a':('ai',31997),'b':('ai-attack',189428)}
def db_for(d):
    db=duckdb.connect(':memory:',config={'threads':1,'memory_limit':'2700MB','preserve_insertion_order':False,
                                        'autoload_known_extensions':False,'autoinstall_known_extensions':False})
    db.execute('SET enable_progress_bar=false')
    for k,(name,n) in SUPPLY.items():
        key='scidet/'+name+'.parquet'
        check(d/key,PUBLIC[key][1])
        file=str(d/key).replace("'","''")
        db.execute(f"create view {k} as select * from read_parquet('{file}')")
        assert db.execute(f'select count(*),count(distinct id),min(label),max(label),count(nullif(trim(text),\'\')) from {k}').fetchone()==(n,n,int(k!='h'),int(k!='h'),n)
    assert db.execute('select count(*) from h join a on a.human_id=h.id').fetchone()[0]==SUPPLY['a'][1]
    assert db.execute('select count(*) from a join b on a.id=b.ai_id and a.task=b.task and a.generator=b.generator').fetchone()[0]==SUPPLY['b'][1]
    assert db.execute('select count(distinct (human_id,generator,task)) from a').fetchone()[0]==SUPPLY['a'][1]
    assert db.execute('select count(distinct (ai_id,attacker)) from b').fetchone()[0]==SUPPLY['b'][1]
    assert set(TASKS)=={t for t, in db.execute('select distinct task from a').fetchall()}
    return db
def assign(db,d):
    refs=public_ids(d)
    gpa={x['paper'] for x in read(RECEIPT)['panel']}
    ids=[v for v, in db.execute('select distinct lower(paper_id) from h').fetchall()]
    ids.sort(key=lambda v:sha('paragraph-split:'+v))
    assert len(ids)==292
    return {v:dict(id=i+1,paper=sha('article:'+v),part='cal' if i<117 else 'test',
                   known=v in refs or sha('field-id:'+v) in gpa) for i,v in enumerate(ids)}

def rows(db,t):
    query={
      'h':"h.id,NULL,NULL,NULL,NULL,NULL,h.text FROM h",
      'a':"h.id,a.id,a.generator,a.task,NULL,NULL,a.text FROM h JOIN a ON h.id=a.human_id",
      'b':"""h.id,a.id,a.generator,a.task,b.id,b.attacker,b.text FROM h JOIN a ON h.id=a.human_id
             JOIN b ON b.ai_id=a.id WHERE a.task IN ('notes','direct_rewrite')"""
    }[t]
    cur=db.execute('select lower(h.paper_id),h.discipline,h.section_type,'+query+' order by 4,5,8')
    while part:=cur.fetchmany(512):
        for owner,disc,section,h,a,g,task,b,w,text in part:
            yield owner,dict(id=b or a or h,arm=t,disc=disc,section=section,human=h,original=a,group=g,task=task,second=w,text=text)

def past(d):
    yield from previous(d)
    for z in load(d/'fields'/'windows.jsonl'):yield dict(reference='historical',text=z['text'])
    for row in table(LIST):
        if row['status']!='ok':continue
        data=record(d,row)
        for v in [data['abstract'],data['introduction'],*data['figures']]:
            yield dict(reference='historical',text=v)
def overlap(stream,refs):
    n=m=0
    with tempfile.TemporaryFile() as f:
        def send(item):f.write(json.dumps(item,separators=(',',':')).encode()+b'\n')
        for owner,text in stream:
            send(dict(owner=owner,text=text));n+=1
        print(n,'records for screening',flush=True)
        for item in refs:send(item);m+=1
        print(m,'references',flush=True)
        f.seek(0)
        run=subprocess.run(['node','--max-old-space-size=5100',str(HERE/'field-overlap.cjs')],
                           stdin=f,stdout=subprocess.PIPE,check=True)
        data=json.loads(run.stdout)
    assert data['candidates']==n and data['previous']==m
    return data

def produce(d,verify):
    db=db_for(d)
    records=assign(db,d)
    pairs=((records[p]['id'],x['text']) for arm in ['h','a'] for p,x in rows(db,arm))
    old=overlap(pairs,past(d))
    early,shared=set(old['earlier']),set(old['other'])
    for v in records.values():
        v.update(prior=v['id'] in early,shared=v['id'] in shared)
        v['included']=not any(v[k] for k in ('known','prior','shared'))
    sources={p for p,r in records.items() if r['included'] and r['part']=='cal'}
    newer={p for p,r in records.items() if r['included'] and r['part']=='test'}
    # Place only the eligible test derivatives in the overlap index.
    controls=[dict(reference='ref',text=r['text']) for p,r in rows(db,'h') if p in sources]
    second=overlap(((records[p]['id'],x['text']) for p,x in rows(db,'b') if p in newer),controls)
    for v in records.values():v['secondOverlap']=v['id'] in second['earlier']
    cut=Counter()
    for p,x in rows(db,'h'):
        v=records[p]
        for k in ('total','included','known','prior','shared','secondOverlap'):
            if k=='total' or v[k]:cut[v['part']+'/'+k]+=1
    db.close()
    BASE.mkdir(exist_ok=True)
    sources={k:PUBLIC[k][1] for k in PUBLIC if k.startswith('scidet/')}
    result=dict(sources=sources,field=dh(RECEIPT),history=old,secondary=second,summary=dict(cut),
                records=list(records.values()),mapping=fingerprint(records))
    save(PANEL,result,verify)
    print('Paragraph counts',cut,'test',len(newer),'calibration',len(controls),len(sources),dh(PANEL))
def selected(db,d):
    cfg=read(PANEL)
    records=assign(db,d)
    assert cfg['field']==dh(RECEIPT)
    for initial,v in zip(records.values(),cfg['records'],strict=True):
        assert all(v[k]==val for k,val in initial.items())
        initial.update(v)
    assert fingerprint(records)==cfg['mapping']
    for arm in ('h','a','b'):
        for p,item in rows(db,arm):
            v=records[p]
            if not v['included'] or arm!='h' and v['part']=='cal' or arm=='b' and v['secondOverlap']:continue
            yield dict(**item,paper=v['paper'],part=v['part'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    produce(a.cache,a.check)
