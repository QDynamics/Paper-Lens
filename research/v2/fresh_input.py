"""Use static matched triples only, without the provider's tokenizer or quality model."""
import argparse,duckdb
from pathlib import Path
from collections import Counter,defaultdict
from dual_articles import refs,PART as DUAL,overlap,records
from field_input import HERE,check,PUBLIC,read,save,clean,sha,dh,papers as field_papers,SETS as SUBJECTS
BASE=HERE/'triples'
PANEL=BASE/'cohort.json'
PART='triples'
ROOT=HERE.parents[1]
SETS=dict(train=1170,validation=390,test=390)
def source(k):return 'fresh/'+k+'.parquet'
def group(k,ident):
    if k!='train':return k
    return 'derive' if int(sha('triple-reference:'+ident)[:10],16)%2==0 else 'cal'
def codeunits(s):return len(s.encode('utf-16-le'))//2

def load(d):
    db=duckdb.connect(config={'threads':1,'memory_limit':'1500MB','autoinstall_known_extensions':False,
                              'autoload_known_extensions':False})
    db.execute('SET enable_progress_bar=false')
    for part,n in SETS.items():
        key=source(part)
        check(d/key,PUBLIC[key][1])
        cur=db.execute('''select paper_id,pair_id,target_label,conference,year,pdf_sha256,title,authors,
                    development_exposed,text,text_sha256,source_text_sha256,target_start,target_end,regions,
                    offset_unit,offset_convention,split,label,has_ai from read_parquet(?)
                    order by paper_id,pair_id,target_label''',[str(d/key)])
        count=0
        while rows:=cur.fetchmany(2):
            assert len(rows)==2
            versions=[]
            for h,row in enumerate(rows):
                paper,pid,source_id,venue,y,pdf,title,authors,pilot,text,hash_,ref,a,b,regions,unit,how,k,z,ai=row
                assert not pilot and sha(text)==hash_ and k==part and h==source_id==int(ai) and z==2*h
                assert unit=='unicode_code_points' and how=='half_open' and 0<a<b<len(text)
                assert text.count('\n\n')==2 and text[a-2:a]==text[b:b+2]=='\n\n'
                last=0;previous=0
                for item in regions:
                    assert last==item['start'] and (item['source_start'] is None or previous==item['source_start'])
                    last=item['end'];previous=item['source_end']
                    assert item['label'] in (0,1) and (item['label']==0 or (a==item['start'] and b==last))
                assert last==len(text)
                if not h:
                    assert len(regions)==1 and ref==hash_ and previous==len(text)
                    original=text;start=a;end=b
                else:
                    assert row[:2]==rows[0][:2] and row[3:9]==rows[0][3:9] and ref==sha(original)
                    assert len(regions)==3 and previous==len(original) and [r['label'] for r in regions]==[0,1,0]
                    assert a==start and text[:a]==original[:start] and text[b:]==original[end:]
                versions.append(text[a:b])
            count+=1
            texts=[original[:start-2],*versions,original[end+2:]]
            assert all(t.strip() for t in texts)
            yield dict(ident=paper,article=sha('p:'+paper),pair=sha('pair:'+pid),venue=venue,year=y,
                       pdf=pdf,title=sha(clean(title)),authors={sha(clean(s)) for s in authors if clean(s)},
                       split=part,group=group(part,paper),texts=texts,ranges=[codeunits(t) for t in texts])
        assert count==n*5
    db.close()

def older(d):
    yield from refs(d)
    for item in records(d/DUAL/'windows.jsonl'):yield dict(reference='historical',text=item['text'])

def frame(d):
    by={};names=defaultdict(set)
    ids={k:defaultdict(set) for k in ('article','pdf','title')}
    counts=Counter();seen=set()
    anchor={sha(clean(row['title'])) for g in SUBJECTS for row in field_papers(d,g).values()}
    for r in load(d):
        sid=r['split']
        item={k:r[k] for k in ('article','split','group','pdf','title','venue','year')}
        v=by.setdefault(r['article'],dict(**item,sequence=len(by)+1,records=[]))
        assert all(v[k]==x for k,x in item.items())
        for key in ids:ids[key][r[key]].add(v['sequence'])
        for name in r['authors']:names[name].add(sid)
        assert r['pair'] not in seen
        seen.add(r['pair'])
        v['records'].append(r['pair'])
        counts[sid]+=int(r['texts'][1]==r['texts'][2])
    assert dict(Counter(r['split'] for r in by.values()))==SETS and all(len(r['records'])==5 for r in by.values())
    name_count=Counter(','.join(sorted(v)) for v in names.values() if len(v)>1)
    repeats={i for k in ids.values() for owners in k.values() if len(owners)>1 for i in owners}
    for v in by.values():
        v['repeated']=v['sequence'] in repeats or v['title'] in anchor
        del v['title'];del v['pdf']
    return by,dict(names=name_count,identical=counts,repeat=len(repeats))
def select(d,checking):
    by,details=frame(d)
    print('Panel',len(by),details,flush=True)
    candidates=((by[r['article']]['sequence'],s) for r in load(d) for s in r['texts'])
    groups=overlap(candidates,older(d))
    past=set(groups['earlier']);shared=set(groups['other'])
    for r in by.values():
        r['prior']=r['sequence'] in past
        r['shared']=r['sequence'] in shared
        r['included']=not (r['prior'] or r['shared'] or r['repeated'])
    BASE.mkdir(exist_ok=True)
    result=dict(sources={k:PUBLIC[source(k)][1] for k in SETS},history=groups['previous'],candidates=groups['candidates'],
          prior=len(past),shared=len(shared),details=details,articles=list(by.values()),
          eligible=Counter(v['group'] for v in by.values() if v['included']))
    save(PANEL,result,checking)
    print('Unique by paper',result['eligible'],dh(PANEL))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    select(a.cache,a.check)
