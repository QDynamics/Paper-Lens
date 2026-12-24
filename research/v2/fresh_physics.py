"""Select an external physical-science panel before opening any new scores."""
import argparse,json,hashlib,re,subprocess,tempfile,xml.etree.ElementTree as ET
from collections import Counter,defaultdict
from conditions_sources import LIST as NEG,table
from measurement_sources import INDEX as POS
from instrument_select import packages
from physics import jats
from fresh_windows import HERE,BASE,ROOT,Path,records,read,save,extract,dh,sha,install,ordered
from fresh_score import verify,CLASSIFIERS
ROLES=['introduction','figure','body']
PART='triple-physics'
SEQUENCE=BASE/'physics.jsonl.gz'
META=BASE/'scope.json'
LEDGER=BASE/'physics-scores.jsonl.gz'
DRAFTS=HERE/'measurement'/'drafts.json'
EDIT=HERE/'conditions'/'edits-sample.json'
def order(*args):return sha('three-paragraphs:'+'/'.join(map(str,args)))
def chapters(d,group,r):
    file=d/group/'xml'/(r['paper']+'.xml')
    assert dh(file)==r['sha256']
    doc=ET.fromstring(file.read_bytes())
    for i,sec in enumerate(doc.findall('./body//sec')):
        title=jats(sec.find('title'))
        if re.search('references|acknowledg|appendix|bibliogra|supplement',title,re.I):continue
        intro=bool(re.fullmatch(r'(?:\d+\.?\s*)?(?:introduction|background|introduction and background)',title,re.I) or
                    sec.get('sec-type','') in ['intro','introduction'])
        items=sec.findall('./p')
        if not items:continue
        lines=[jats(p) for p in items]
        flags=[p.find('.//xref[@ref-type="fig"]') is not None for p in items]
        yield i,intro,lines,flags
def triple(paper,venue,scope,role,section,lines,i,new=None):
    others=sorted(sorted((j for j in range(len(lines)) if j!=i),key=lambda j:(abs(i-j),j))[:2])
    base=dict(paper=paper,venue=venue,group=scope,role=role,section=section,center=i,neighbors=others,
              pair=order(paper,role,section,i))
    if len(others)<2:return dict(**base,skip='neighbors')
    lo,hi=others
    return dict(**base,texts=[lines[lo],lines[i],new if new is not None else lines[i],lines[hi]])
def inputs(d):
    used={z['paper'] for z in read(EDIT)['items']}
    for r in table(NEG):
        key=r['paper']
        if r['status']!='ok' or key in used:continue
        pool=defaultdict(list)
        for sec,intro,lines,flags in chapters(d,'conditions',r):
            sizes=[len(v.split()) for v in lines]
            for i in range(1,len(lines)-1):
                if not all(45<=n<=360 for n in sizes[i-1:i+2]):continue
                kind='introduction' if intro else 'figure' if flags[i] else 'body'
                pool[kind].append(triple(key,r['split'],'original',kind,sec,lines,i))
        choices=[min(v,key=lambda u:u['pair']) for v in pool.values()]
        choices.sort(key=lambda u:u['pair'])
        if not choices:yield dict(paper=key,group='original',skip='no-three',main=True)
        for i,r in enumerate(choices):yield dict(**r,main=i==0)
    source={r['paper']:r for r in table(POS)}
    proposals={v['paper']:v for v in read(DRAFTS)}
    for meta,original in packages(d):
        name=meta['paper']
        if name not in proposals:continue
        choices={}
        for sec,intro,lines,flags in chapters(d,'measurement',source[name]):
            if intro and '\n\n'.join(lines)==original['introduction']:
                choices.setdefault('introduction',(sec,lines,0))
            if not intro and original['figure'] in lines:
                choices.setdefault('figure',(sec,lines,lines.index(original['figure'])))
        for role in ROLES[:2]:
            if role not in choices:yield dict(paper=name,group='draft',role=role,skip='not-found');continue
            yield triple(name,meta['part'],'draft',role,*choices[role],new=proposals[name][role])
def prepare(d,check):
    store=d/PART;store.mkdir(exist_ok=True)
    journal=store/'windows.jsonl'
    if check:assert SEQUENCE.exists() and journal.exists()
    records_=list(inputs(d))
    assert sum(v['group']=='draft' for v in records_)==120
    assert sum(v.get('main',False) for v in records_)==1872
    unique={sha(t):t for r in records_ for t in r.get('texts',[])}
    ordered_text=sorted(unique)
    result=extract(unique[h] for h in ordered_text)
    by={};scores={}
    for h,v in zip(ordered_text,result,strict=True):
        if 'skip' not in v:
            v.pop('tidy')
            t=v.pop('raw');slot=sha(t)
            v['raw']=v['tidy']=slot;scores[slot]=t
        by[h]=v
    index={h:i for i,h in enumerate(sorted(scores))}
    for v in by.values():
        if 'skip' not in v:v['raw']=v['tidy']=index[v['raw']]
    seq=hashlib.sha256()
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as u:
        for h,i in index.items():
            ident='p'+str(i)
            seq.update((ident+' '+h+'\n').encode())
            f.write(json.dumps(dict(id=ident,text=scores[h]),separators=(',',':')).encode()+b'\n')
        for r in records_:
            if 'texts' in r:
                texts=r.pop('texts')
                r['paragraphs']=[by[sha(t)] for t in texts]
                r['lengths']=[len(t.encode('utf-16-le'))//2 for t in texts]
                assert all(v['length']==n for n,v in zip(r['lengths'],r['paragraphs'],strict=True))
            u.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
        install(f,journal);install(u,SEQUENCE,True)
    files=[NEG,POS,DRAFTS,EDIT,HERE/'fresh_physics.py',HERE/'fresh-units.cjs']
    info=dict(hashes={x.relative_to(ROOT).as_posix():dh(x) for x in files},
         rows=len(scores),entries=len(records_),ordered=seq.hexdigest(),requested=ordered(records_))
    save(META,info,check)
    print('Three-paragraph physical science inputs',len(records_),len(scores),dh(META),flush=True)
def score(d,check):
    from fresh_clean import FILTER
    folder=d/PART
    if check:assert LEDGER.is_file()
    local=[records(folder/(m+'.jsonl')) for m in CLASSIFIERS]
    with tempfile.TemporaryFile() as before,tempfile.TemporaryFile() as after,tempfile.TemporaryFile() as f:
        for output,cmd in [(before,['node',str(HERE/'paragraph-stat.cjs')]),
             (after,['node',str(HERE/'fresh-filter.cjs'),str(FILTER)])]:
            with (folder/'windows.jsonl').open('rb') as raw:subprocess.run(cmd,stdin=raw,stdout=output,check=True)
            output.seek(0)
        sig=hashlib.sha256();n=0
        for entry,fixed,proposed,*actual in zip(records(folder/'windows.jsonl'),map(json.loads,before),map(json.loads,after),*local,strict=True):
            assert entry['id']==fixed['id']==proposed['id'] and sha(entry['text'])==fixed['hash']==proposed['hash']
            fixed.update(proposed)
            for k,z in zip(CLASSIFIERS,actual,strict=True):
                assert z['id']==fixed['id'] and z['hash']==fixed['hash']
                fixed[k]={a:z[a] for a in ('margin','raw','clipped')}
            verify(fixed,n,sig);n+=1
            f.write(json.dumps(fixed,separators=(',',':'),allow_nan=False).encode()+b'\n')
        assert sig.hexdigest()==read(META)['ordered'] and n==read(META)['rows']
        install(f,LEDGER,True)
    print('Checked physical-science replay',n,dh(LEDGER))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    (prepare if a.prepare else score)(a.cache,a.check)
