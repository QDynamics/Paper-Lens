"""Old development panels, unscored new questions, label seal, and blind replay."""
import argparse,csv,hashlib,json,subprocess,tempfile
from collections import Counter
from pathlib import Path
from claim_context import freeze,links,digest,CANON,KEYS
from observation_sources import DIR,LIST,check,past,table
from measurement_sources import HERE
from papers import papers
ROOT=HERE.parent.parent
METHODS=DIR/'method.json'
SAMPLE=DIR/'sample.json'
LABELS=DIR/'labels.json'
SEALED=DIR/'seal.json'
SCORES=DIR/'results.json'
UI=ROOT/'test-output'/'observation-questions.json'
COUNTS=dict(conflict=65,supported=90,insufficient=35)
PINS=['lib/observation.js','lib/structure.js','lib/science.js','lib/claims.js','lib/quantities.js','lib/claim-context.js',
      'lib/pair-reading.js','research/v2/observation-pairs.cjs','research/v2/observation_input.py',
      'research/v2/observation_eval.py','research/v2/evidence.cjs','research/v2/papers.py','research/v2/observation_sources.py']
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock(create=False):
    spec=dict(source=sha(DIR/'search.json'),n=COUNTS,hashes={n:sha(ROOT/n) for n in PINS},
           random='area-select: · area-blind:',seed=20261223,replicates=10000,
           gate=dict(minOriginal=25,minFalse=20,minBenefit=.05,minBaseline=25,minRetained=.65,minRelativeRemoval=.5),
           comparison='Check original observation links. One article per example. No changes to the score of writing origin.')
    freeze(METHODS,spec,not create)
    print('Method',sha(METHODS))
def select(d,verify):
    lock()
    check()
    data,items=links(d,'observations',True)
    assert {x['paper'] for x in data}=={v['paper'] for v in table(LIST) if v['status']=='ok'}
    priority=sorted(items,key=lambda k:digest('area-select:'+k))
    used=set();selected=[]
    for status,n in COUNTS.items():
        count=0
        for k in priority:
            v=items[k]
            if v['paper'] in used or v['after']!=status:continue
            used.add(v['paper'])
            selected.append({r:v[r] for r in ['paper','target','abstract','match','passage','key','pairHash']})
            count+=1
            if count==n:break
    selected.sort(key=lambda v:digest('area-blind:'+v['key']))
    for i,s in enumerate(selected,1):s['i']=i
    mask=[{k:b for k,b in items[z].items() if k!='quote'} for z in sorted(items)]
    frame=dict(method=sha(METHODS),index=sha(LIST),papers=len(data),eligible=len(items),
               articles=CANON([(r['paper'],r['checksum']) for r in data]),digest=CANON(mask),
               counts=dict(Counter(v['after'] for v in items.values())),selected=selected)
    freeze(SAMPLE,frame,verify)
    if not verify:
        UI.parent.mkdir(exist_ok=True)
        questions=[dict(i=x['i'],**items[x['key']]['quote'],
            left=x['target'][0]-x['abstract'][0],right=x['match'][0]-x['passage'][0]) for x in selected]
        freeze(UI,questions)
    print('Selected',len(data),len(items),len(selected),sha(SAMPLE),flush=True)
def sealed(verify):
    lock()
    records=read(SAMPLE)
    assert records['method']==sha(METHODS) and records['index']==sha(LIST)
    labels=read(LABELS)
    for i,(v,x) in enumerate(zip(labels,records['selected'],strict=True),1):
        assert v['i']==i==x['i'] and v['label'] in KEYS and len(v['why'].strip())>=10
    freeze(SEALED,dict(model='gpt-6.3-astra',n=len(labels),method=sha(METHODS),sample=sha(SAMPLE),labels=sha(LABELS),
                  scope='One developer reading the two sentences and marked values before scoring. Not independent adjudication.'),verify)
    print('Sealed',sha(SEALED),flush=True)
    return [{**x,**l} for l,x in zip(labels,records['selected'],strict=True)]
def previous(k):
    cond=k=='conditions'
    rows=read(HERE/k/('inspection-sample.json' if cond else 'claim-sample.json'))['selected']
    labels=read(HERE/k/'inspection-labels.json') if cond else read(HERE/k/'claim-comparison.json')['rows']
    return [dict(**{k:v for k,v in r.items() if k!='i'},i=s['i'],label=s['label'])
            for r,s in zip(rows,labels,strict=True)]
def score(d,k,items):
    by={x['paper']:x for x in items}
    assert len(by)==len(items)
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g:
        for paper in papers(d,True,k,chosen=set(by)):
            m=dict(paper=paper['paper'],text=paper['text'],pair=by[paper['paper']])
            f.write(json.dumps(m).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'observation-pairs.cjs')],stdin=f,stdout=g,check=True)
        g.seek(0)
        result=sorted(map(json.loads,g),key=lambda r:r['i'])
    assert [r['key'] for r in result]==[r['key'] for r in items]
    return result
def controls():
    return json.loads(subprocess.check_output(['node',str(HERE/'observation-pairs.cjs'),'--controls']))
def development(d):
    return {k:score(d,k,previous(k)) for k in ('measurement','conditions')}
def run(d,verify):
    items=sealed(True)
    result=dict(controls=controls(),development=development(d),new=score(d,'observations',items),seal=sha(SEALED))
    freeze(SCORES,result,verify)
    print('Scored',len(items),sha(SCORES))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['development','lock','select','seal','score','sources'])
    p.add_argument('folder',type=Path,nargs='?')
    args=p.parse_args();d=args.folder
    if args.action not in ('lock','seal') and not d:p.error('Supply public cache location')
    if args.action=='development':
        print('Controls',Counter(x['after'] for x in controls()))
        for k,rows in development(d).items():
            print(k,Counter((x['label'],x['after']) for x in rows if x['before']=='conflict'))
            print('stress',Counter((x['trial'].get('skip',x['trial'].get('before')),x['trial'].get('after')) for x in rows))
            for x in rows:
                if x['before']=='conflict' or x['trial'].get('before')=='conflict':
                    v=x if x['before']=='conflict' else x['trial']
                    if (x['label']=='insufficient')==(v['after']=='conflict'):
                        print(x['i'],x['label'],v['after'],v.get('reason'),v.get('same'))
    elif args.action=='lock':lock(True)
    elif args.action=='select':
        if SEALED.exists():p.error('Already sealed')
        select(d,False)
    elif args.action=='seal':sealed(False)
    elif args.action=='score':run(d,False)
    elif args.action=='sources':
        select(d,True)
        run(d,True)
