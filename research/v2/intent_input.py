"""Map the independent span annotations to the prior and current texts. Store no sentences."""
import argparse,hashlib,json,subprocess
from collections import Counter
from pathlib import Path
from fetch_public import PUBLIC,check
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
BASE=HERE/'intent'
LOG=BASE/'frozen.json'
SETS=['train','dev','test']
SCRIPTS=['lib/revision.js','lib/revision-focus.js','lib/structure.js','lib/prose.js','lib/quantities.js',
         'research/v2/intent_input.py','research/v2/intent_eval.py','research/v2/intent-pairs.cjs','research/v2/intent-rank.cjs','research/v2/intent-features.cjs']
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def dossier():return {x:digest(ROOT/x) for x in SCRIPTS}
def origin(k):return 'intent/'+k+'.json'
def read(p):return json.loads(p.read_bytes())
def save(p,data,checkonly):
    payload=(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
    if checkonly:
        if not p.exists() or p.read_bytes()!=payload:raise ValueError('Changed output '+p.name)
    else:
        p.parent.mkdir(exist_ok=True)
        with p.open('xb') as f:f.write(payload)
def frozen():
    return dict(sources={k:PUBLIC[origin(k)][1] for k in SETS},scripts=dossier())
def annotations(r):
    layers=[v for k,v in r.items() if k.startswith('edits-combination-') and v]
    primary=r.get('edits-combination-0')
    if not primary:return dict(skip='missing',layers=len(layers))
    areas=[set(),set()]
    kinds=Counter();ops=Counter()
    for e in primary.values():
        kinds[e['intention']]+=1;ops[e['type']]+=1
        sides={'Substitute':(1,1),'Deletion':(1,0),'Insertion':(0,1)}[e['type']]
        for i,use in enumerate(sides):
            name='sentence-'+str(i+1)
            ix=e[name+'-token-indices']
            if not use and ix is None:continue
            if (not use or not isinstance(ix,list) or len(ix)!=2 or
                not 0<=ix[0]<ix[1]<=len(r[name].split())):
                return dict(skip='range',layers=len(layers))
            areas[i].update(range(*ix))
    return dict(labels=[sorted(x) for x in areas],content=bool(kinds['Content']),
                kinds=kinds,operations=ops,layers=len(layers),deletion=list(ops)==['Deletion'])
def prepare(d,k):
    f=d/origin(k);check(f,PUBLIC[origin(k)][1])
    data=list(read(f).values())
    assert len(data)==(600 if k=='train' else 200)
    pairs=[[v['sentence-1'],v['sentence-2']] for v in data]
    inputs=[json.dumps(p,ensure_ascii=False,separators=(',',':')).encode() for p in pairs]
    output=subprocess.run(['node',str(HERE/'intent-pairs.cjs')],input=b'\n'.join(inputs)+b'\n',
        stdout=subprocess.PIPE,check=True)
    rows=[]
    for r,texts,b,line in zip(data,pairs,inputs,output.stdout.splitlines(),strict=True):
        q=json.loads(line)
        assert q['n']==list(map(lambda t:len(t.split()),texts))
        z=annotations(r)
        if not all(q['n']):z['skip']='empty'
        if 'skip' in q:z['skip']=q['skip']
        rows.append(dict(paper=sha(r['arxiv-id'].encode()),key=sha(b),difficulty=r['easy-or-hard'],**q,annotation=z))
    return dict(origin=PUBLIC[origin(k)][1],scripts=dossier(),split=k,rows=rows)
def file(k):return BASE/(k+'-pairs.json')
def verify_groups(datasets):
    papers=set()
    digests=set()
    for k,v in zip(SETS,datasets,strict=True):
        assert v['split']==k and v['origin']==PUBLIC[origin(k)][1] and v['scripts']==dossier()
        names={x['paper'] for x in v['rows']}
        keys={x['key'] for x in v['rows']}
        assert not names&papers and not keys&digests
        papers.update(names);digests.update(keys)
def run(d,parts,checking):
    if 'test' in parts:save(LOG,frozen(),True)
    ready=[]
    for k in parts:
        out=prepare(d,k)
        save(file(k),out,checking)
        print('Verified',k,len(out['rows']),digest(file(k)),flush=True)
        ready.append(out)
    if 'test' in parts:verify_groups([read(file(k)) for k in SETS])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--split',choices=[*SETS,'all'],default='all')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    run(a.cache,SETS if a.split=='all' else [a.split],a.check)
