"""Public paired revisions. Preserve actual edits and categories as distinct metadata."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from apt import pairs
from expand import key
from measure import HERE, OUT, dump, load
from transfer import reference
from fetch_public import PUBLIC,check

def digest(s):return hashlib.sha256(s.encode('utf-8')).hexdigest()
def norm(s):return ' '.join(s.split())
def original(paper,source,text):
    return dict(set=source,paper=paper,origin='original',section='abstract',part='base',text=text)

def arxiv(d,meta):
    human={}
    for row in load(d/'gen-human.jsonl'):
        if row['source']!='arxiv':continue
        ident=row['prompt_id']
        assert ident not in human
        human[ident]=row['text']
        yield original('gen-'+key(str(ident)),'gen',row['text'])
    assert len(human)==1000
    gen=0
    for r in load(d/'gen-generated.jsonl'):
        if r['source']!='arxiv':continue
        assert r['prompt_id'] in human
        gen+=1
        yield dict(set='gen',paper='gen-'+key(str(r['prompt_id'])),section='abstract',
            origin='generation-'+r['model'],part='generated',stream=r['model'],text=r['text'])
    assert gen==7833
    best={}
    count=0
    with (d/'gen-edited.jsonl').open('rb') as f:
        for b in f:
            r=json.loads(b)
            if r['source']!='arxiv':continue
            count+=1
            assert norm(r['seed_text'])==norm(human[r['prompt_id']])
            k=(r['prompt_id'],r['edit_category'],r['target_ratio'],r['model'])
            score=digest(r['edit_prompt']+'\n'+r['text'])
            if k not in best or best[k][0]>score:best[k]=(score,r)
    assert count==54684 and len(best)==14112
    meta['gen']=dict(references=len(human),generated=gen,editRows=count,selected=len(best),seedCount=len({k[0] for k in best}))
    for (p,category,level,model),(score,r) in sorted(best.items()):
        yield dict(set='gen',paper='gen-'+key(str(p)),section='abstract',origin='edit-'+model+'-'+category+'-'+str(level)+'-'+score[:16],part='edited',
            operation=category,target=level,ratio=r['edit_ratio'],stream=model,text=r['text'])

def polishing(d,meta):
    hm={}
    count=exact=0
    for model,level,x in pairs(d):
        name='apt-'+key(norm(x['original']))
        if name not in hm:
            hm[name]=x['original']
            yield original(name,'apt',x['original'])
        assert x['original']==hm[name]
        count+=1
        if norm(x['original'])==norm(x['polished']):exact+=1
        yield dict(set='apt',paper=name,origin=model+'-'+level,section='abstract',part='edited',
            stream=model,operation=level,text=x['polished'],ratio=x['levenshtein_distance'])
    assert len(hm)==51 and count==2805
    meta['apt']=dict(references=len(hm),edits=count,unchanged=exact)

def mixed(d,meta):
    rows=json.loads((d/'mixset-test.json').read_bytes())
    ids=set()
    for r in rows:
        group=r['mixset_category']
        p='mixset-'+key(norm(r['original']))
        if p not in ids:
            ids.add(p)
            yield dict(set='mixset',paper=p,section='body',origin='original',part=r['category'],text=r['original'])
        yield dict(set='mixset',paper=p,section='body',origin=group,part=r['category'],operation=group,text=r['revised'])
    meta['mixset']=dict(references=len(ids),versions=len(rows))

def run(d):
    for name in ['gen-human.jsonl','gen-generated.jsonl','gen-edited.jsonl','mixset-test.json']:check(d/name,PUBLIC[name][1])
    meta={}
    records=list(arxiv(d,meta))+list(polishing(d,meta))+list(mixed(d,meta))
    targets=[dict(set='ref',text=r['text']) for r in load(d/'contexts'/'windows.jsonl') if r['set']=='cal' and r['span']==-1]
    data=list(reference(d))+targets+records
    print('Before length check',meta,flush=True)
    result=subprocess.run(['node','--max-old-space-size=4840',str(HERE/'transfer.cjs')],
        input=b'\n'.join(json.dumps(x).encode() for x in data),stdout=subprocess.PIPE,check=True)
    data.clear()
    rows=[json.loads(b) for b in result.stdout.splitlines()]
    known=defaultdict(set)
    for x in records:
        if x['origin']=='original':known[norm(x['text']).lower()].add(x['paper'])
    excluded={p for ps in known.values() if len(ps)>1 for p in ps}|{r['paper'] for r in rows if r['overlap']}
    meta['exclusions']=sorted(excluded)
    meta['lengthSkipped']=dict(Counter(r['set']+'-'+str(r['size'])+'-'+r['part'] for r in rows if r.get('skip')))
    rows=[r for r in rows if not r.get('skip')]
    for r in rows:r['clean']=r['paper'] not in excluded
    dup=Counter(r['id'] for r in rows)
    assert len(dup)==len(rows),[k for k,n in dup.items() if n>1][:6]
    meta['windows']=len(rows)
    dest=d/'editing'/'windows.jsonl'
    dest.parent.mkdir(exist_ok=True)
    content=b''.join(json.dumps(r,ensure_ascii=False).encode()+b'\n' for r in rows)
    if dest.exists() and dest.read_bytes()!=content:raise ValueError('Choose a clean cache for new preparations')
    dest.write_bytes(content)
    dump(OUT/'editing-input.json',meta)
    print('Eligible',len(rows),'overlap groups',Counter(p.split('-')[0] for p in excluded),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]))
