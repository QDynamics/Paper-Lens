"""Check already assigned draft positions for potential ambiguity without changing results."""
from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
from tempfile import TemporaryFile
import argparse
import gzip
import json
import subprocess

from natural_input import (HERE,ROOT,KS,TYPES,Draft,sha,load,enc,match,spaces,assemble,read,
                           STORE,version,origin,intent_file,check,PUBLIC,annotations,paper_files)
from alignment import pairs
from natural_collect import gold,validate

PROGRAM=HERE/'ambiguity.cjs'
RECORD=HERE/'ambiguity.jsonl.gz'
SPLITS=('test','dev')
def header():
    extra=[STORE,PROGRAM,HERE/'ambiguity.py',HERE/'ambiguity-plan.md',ROOT/'ui/ambiguity.js',intent_file('dev')]
    return dict(schema='paper-lens-alignment-notes/1',inputs=version(),dev=[paper_files['dev'],PUBLIC[origin('dev')][1]],
                files={f.relative_to(ROOT).as_posix():sha(f.read_bytes()) for f in extra})

def sources(cache):
    for split in SPLITS:
        for r in pairs(cache,split):
            a,x=assemble(r['a']);c,y=assemble(r['b'])
            yield dict(split=split,part='papers',paper=r['paper'],version=r['version'],texts=[a,c],refs=[x,y],links=r['links'])
        p=cache/origin(split)
        check(p,PUBLIC[origin(split)][1])
        for num,(r,q) in enumerate(zip(load(p).values(),load(intent_file(split))['rows'],strict=True)):
            t=[r['sentence-1'],r['sentence-2']]
            z=annotations(r)
            assert z==q['annotation'] and sha(enc(t).rstrip())==q['key'] and q['paper']==sha(r['arxiv-id'].encode())
            yield dict(split=split,part='edits',paper=q['paper'],version=num,texts=t,refs=list(map(spaces,t)),labels=z)

def distinct(d):
    index=defaultdict(list)
    for i in range(d.n-5):
        first,last=d.words[i],d.words[i+5]
        if first[2]!=last[2]:continue
        shape=tuple((x-first[0],y-first[0]) for x,y,_ in d.words[i:i+6])
        index[d.take(i,6),shape].append(i)
    return index

def alternatives(a,c):
    # For a matched index tests use the extreme offsets, never an arbitrary
    # choice between identical six-word matches in the same paragraph.
    x,y=distinct(a),distinct(c)
    pairs=[set() for _ in range(c.n)]
    for key,old in x.items():
        if key not in y:continue
        for j in y[key]:
            for t in range(6):
                pairs[j+t].update((old[0]+t,old[-1]+t))
    return pairs

def raw_words(text,d):
    ss=spaces(text)
    starts=[r[0] for r in ss]
    out=[]
    for lo,hi,_ in d.words:
        i=bisect_right(starts,lo)-1
        assert i>=0 and lo>=starts[i] and hi<=ss[i][1]
        out.append(ss[i][2])
    return out

def run(s):
    with TemporaryFile() as a,TemporaryFile() as b:
        for r in s:a.write((json.dumps(r['texts'],ensure_ascii=True,separators=(',',':'))+'\n').encode('ascii'))
        a.seek(0)
        subprocess.run(['node',str(PROGRAM)],cwd=ROOT,stdin=a,stdout=b,check=True)
        b.seek(0)
        for line in b:yield json.loads(line)

def analysis(row,app,prior):
    a,c=[Draft(*group) for group in zip(row['texts'],row['refs'],app['docs'],strict=True)]
    alt_a=alternatives(a,c)
    alt_c=alternatives(c,a)
    before,now=[raw_words(t,d) for t,d in zip(row['texts'],(a,c),strict=True)]
    linked=row['part']=='papers'
    gold_map=gold(a,c,row['links']) if linked else {}
    edges={(i,j):t for i,j,t in row.get('links',[])}
    na,nb={i for i,j in edges},{j for i,j in edges}
    usable=not linked and 'skip' not in row['labels']
    annotated=row['labels']['labels'] if usable else [[],[]]
    result=[]
    for n,(k,v) in enumerate(zip(KS,app['trials'],strict=True)):
        mapping=match(a,c,k)
        assert (mapping is None)==(v is None)
        if prior:assert (v and v['csv'])==prior['trials'][n]['csv']
        z=Counter(n=1,available=int(v is not None),labels=int(usable),missingLabel=int(not linked and not usable))
        buckets=('aligned','moved','wrong','correct','manual','linked','unknown','elsewhere','labeled','annotated','different')
        for name in buckets:
            for tag in ('','Flag','Form','Alternative'):z[name+tag]=0
        if mapping is None:mapping={}
        if v:assert mapping=={j:i for j,i in enumerate(v['old']) if i>=0}
        codes=[0]*c.n
        cases=[]
        for j,i in mapping.items():
            form=before[i]!=now[j]
            alternate=bool(alt_a[j]-{i} or alt_c[i]-{j})
            code=int(form)+2*int(alternate)
            codes[j]=code
            use=['aligned']
            if v['states'][j] in (1,2):use.append('moved')
            if linked:
                loc=(a.owner[i],c.owner[j])
                if loc in edges:
                    use.append('linked')
                    if edges[loc]==2:use.append('manual')
                elif loc[0] in na and loc[1] in nb:use.append('elsewhere')
                else:use.append('unknown')
                if j in gold_map:
                    if i==gold_map[j]:use.append('correct')
                    else:
                        use.append('wrong')
                        cases.append([j,gold_map[j],i,c.owner[j],a.owner[gold_map[j]],a.owner[i],code])
            elif usable:
                use.append('labeled')
                if form:use.append('different')
                if a.owner[i] in annotated[0] or c.owner[j] in annotated[1]:use.append('annotated')
            for label in use:
                z[label]+=1
                z[label+'Flag']+=int(code!=0)
                z[label+'Form']+=int(form)
                z[label+'Alternative']+=int(alternate)
        if v:
            assert v['codes']==codes
            assert v['counts']==[z['aligned'+name] for name in ['Form','Alternative','Flag']]
        if prior:
            previous=prior['trials'][n]
            assert previous['errors']==[r[:-1] for r in cases]
            for name in ['aligned','moved','available']:assert previous['counts'][name]==z[name]
        result.append(dict(k=k,counts=z,cases=cases,csv=v and v['csv'],codes=sha(bytes(codes))))
    return dict(split=row['split'],part=row['part'],paper=row['paper'],version=row['version'],
                inputs=[sha(x.encode()) for x in row['texts']],trials=result)

def audit(data):
    initial=validate(read())
    assert len(data)==721
    assert Counter((r['split'],r['part']) for r in data)==Counter({
        ('test','papers'):208,('dev','papers'):113,('test','edits'):200,('dev','edits'):200})
    for part,total in [('papers',[150,75]),('edits',[69,46])]:
        groups=[{r['paper'] for r in data if r['part']==part and r['split']==s} for s in SPLITS]
        assert [len(g) for g in groups]==total and not groups[0]&groups[1]
    assert len({(r['split'],r['part'],r['paper'],r['version']) for r in data})==len(data)
    for i,r in enumerate(data):
        if i<408:
            assert r['split']=='test'
            for key in ('part','paper','version','inputs'):assert r[key]==initial[i][key]
        else:assert r['split']=='dev'
        for j,(k,v) in enumerate(zip(KS,r['trials'],strict=True)):
            assert v['k']==k and len(v['codes'])==64
            z=v['counts']
            assert all(type(t)==int and t>=0 for t in z.values())
            if i<408:
                old=initial[i]['trials'][j]
                assert v['csv']==old['csv'] and old['errors']==[x[:6] for x in v['cases']]
                assert z['aligned']==old['counts']['aligned'] and z['moved']==old['counts']['moved']
            assert z['wrong']==len(v['cases']) and z['wrongFlag']==sum(x[6]>0 for x in v['cases'])
            for name in ('aligned','moved','wrong','correct','manual','linked','unknown','elsewhere','labeled','annotated','different'):
                assert z[name+'Form']<=z[name+'Flag']<=z[name]<=z['aligned']
                assert z[name+'Alternative']<=z[name+'Flag']<=z[name+'Form']+z[name+'Alternative']
            if r['part']=='papers':
                for tag in ('','Flag','Form','Alternative'):
                    assert z['aligned'+tag]==z['unknown'+tag]+z['elsewhere'+tag]+z['linked'+tag]
                    assert z['manual'+tag]<=z['linked'+tag]
                    assert z['wrong'+tag]+z['correct'+tag]<=z['aligned'+tag]
                assert z['missingLabel']==z['labels']==0
            else:
                assert z['missingLabel']+z['labels']==1
                assert z['different']==z['differentForm']==z['labeledForm']
                assert z['annotated']<=z['labeled']
    assert sum(r['trials'][0]['counts']['missingLabel'] for r in data)==2
    return data

def retained():
    with gzip.open(RECORD,'rb') as f:
        assert json.loads(next(f))==header()
        return audit(list(map(json.loads,f)))

def main(cache,record):
    if cache:
        items=list(sources(cache))
        known=validate(read())
        data=audit([analysis(r,x,known[i] if i<len(known) else None)
                    for i,(r,x) in enumerate(zip(items,run(items),strict=True))])
        if record:
            raw=enc(header())+b''.join(map(enc,data))
            with RECORD.open('xb') as f:f.write(gzip.compress(raw,compresslevel=6,mtime=0))
        assert retained()==data
    data=retained()
    print('Checked',len(data),'rows, 3 lengths',sha(RECORD.read_bytes()))
    for split in SPLITS:
        for name in ['papers','edits']:
            total=Counter()
            for r in data:
                if (r['split'],r['part'])==(split,name):total.update(r['trials'][1]['counts'])
            print(split,name,{k:total[k] for k in ('aligned','alignedFlag','wrong','wrongFlag','different','annotated')})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path)
    p.add_argument('--record',action='store_true')
    opt=p.parse_args()
    if not __debug__ or opt.record and (not opt.cache or RECORD.exists()):p.error('Enable assertions, use original data and record to a fresh file only.')
    main(opt.cache,opt.record)
