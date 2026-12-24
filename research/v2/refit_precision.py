"""Diagnose exact refit differences. Never replace a reference or treat a close fit as exact."""
from pathlib import Path
from hashlib import sha256
import argparse,csv,gzip,json,math

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PROBE=HERE/'refit-scores.jsonl.gz'
REPORT=HERE/'refit-review.json'
PRE='research/v2/results/'
def read(path):return json.loads(path.read_bytes())
def fingerprint(path):return sha256(path.read_bytes()).hexdigest()
def stream(path):
    with gzip.open(path,'rt',encoding='utf8',newline='') as f:yield from csv.DictReader(f)
def line(x):return (json.dumps(x,separators=(',',':'),sort_keys=True,allow_nan=False)+'\n').encode()

def extract(default,single):
    keyFiles=['lib/contrast.js','research/v2/expand.py','research/v2/measure.py','research/v2/challenge.cjs',
              'research/v2/portable.cjs','test/fixtures/physics-notes.json']
    anchors={name:fingerprint(ROOT/name) for name in keyFiles}
    for path in [default,single]:
        for name,digest in anchors.items():assert fingerprint(path/'source'/name)==digest,name
    for name in ['lib/body-statistics.json','lib/budgets.json',PRE+'scores.csv.gz']:
        assert fingerprint(default/'source'/name)==fingerprint(ROOT/name),name
    inputs=['extra/windows.jsonl','development.json','challenge/changes.json']
    for name in inputs:assert fingerprint(default/'inputs'/name)==fingerprint(single/'inputs'/name),name
    # The per-item preparation time is observational and changes on each run.
    # Verify every other key and value in order before comparing the fits.
    original=sha256()
    with (default/'inputs/windows.jsonl').open('rb') as f,(single/'inputs/windows.jsonl').open('rb') as g:
        for a,b in zip(map(json.loads,f),map(json.loads,g),strict=True):
            for item in [a,b]:
                time=item.pop('ms')
                assert math.isfinite(time) and time>=0
            assert a==b
            original.update(line(a))
    changed=single/'source'
    budgets=read(changed/'lib/budgets.json')
    base=read(ROOT/'lib/budgets.json')
    for k,b in base.items():
        for key,val in b.items():
            if key!='contrast':assert val==budgets[k][key]
    refs={k:{v:budgets[k]['contrast'][v] for v in ['p05','p01']} for k in ['short','body']}
    profile=read(changed/'lib/body-statistics.json')
    frozen=read(ROOT/'lib/body-statistics.json')
    variations={}
    for n,model in profile.items():
        assert model.keys()==frozen[n].keys() and model['names']==frozen[n]['names']
        variations[n]={}
        for part in ('center','scale','axis'):
            delta=[abs(a-b) for a,b in zip(model[part],frozen[n][part],strict=True)]
            variations[n][part]=dict(total=len(delta),different=sum(x>0 for x in delta),max=max(delta))
    def notes(p):
        with (p/'inputs/challenge/windows.jsonl').open('rb') as f:yield from map(json.loads,f)
    watch=[]
    for a,b in zip(notes(default),notes(single),strict=True):
        x=a.pop('contrast')
        y=b.pop('contrast')
        assert a==b
        watch.append([a['id'],x,y])
    raw=[line(dict(code=anchors,rows=fingerprint(ROOT/(PRE+'scores.csv.gz')),cuts=fingerprint(ROOT/'lib/budgets.json'),
         base=fingerprint(ROOT/'lib/body-statistics.json'),probe=fingerprint(changed/'lib/body-statistics.json'),
         samples={k:fingerprint(default/'inputs'/k) for k in inputs},untimed=original.hexdigest(),
         counts=read(default/'inputs/development.json')['counts'],
         terms=variations,refs=refs,challenge=watch))]
    for i,(a,b) in enumerate(zip(stream(ROOT/(PRE+'scores.csv.gz')),stream(changed/(PRE+'scores.csv.gz')),strict=True)):
        x=a.pop('contrast')
        y=b.pop('contrast')
        assert a==b and bool(x)==bool(y)
        if x:raw.append(line([i,float(y)]))
    return b''.join(raw)

def compare(raw):
    doc,*values=map(json.loads,raw.splitlines())
    assert doc['rows']==fingerprint(ROOT/(PRE+'scores.csv.gz'))
    assert doc['base']==fingerprint(ROOT/'lib/body-statistics.json')
    assert doc['cuts']==fingerprint(ROOT/'lib/budgets.json')
    for k,identity in doc['code'].items():assert fingerprint(ROOT/k)==identity
    base=read(ROOT/'lib/budgets.json')
    refs=doc['refs']
    tests={}
    def add(k,tag,ref,x,y):
        assert math.isfinite(x) and math.isfinite(y)
        t=tests.setdefault(k,dict(rows=0,different=0,largest=0,decisions={}))
        t['rows']+=1
        t['different']+=x!=y
        t['largest']=max(t['largest'],abs(x-y))
        for p in ['p05','p01']:
            r=t['decisions'].setdefault(p,dict(frozen=0,refitted=0,wrongTable=0,changes=[],mixedChanges=[]))
            cut=base[ref]['contrast'][p]
            u,v,z=x>cut,y>refs[ref][p],y>cut
            r['frozen']+=u
            r['refitted']+=v
            r['wrongTable']+=z
            if u!=v:r['changes'].append(tag)
            if u!=z:r['mixedChanges'].append(tag)
    eligible=((i,row) for i,row in enumerate(stream(ROOT/(PRE+'scores.csv.gz'))) if row['contrast'])
    for (i,row),(j,y) in zip(eligible,values,strict=True):
        assert i==j
        k=row['set']
        assert k in ('body','short','stress','span')
        key=k+('/'+row['part'] if k in ('body','short') else '')
        ref=k if k in ('body','short') else 'short' if k=='span' or int(row['n'])<90 else 'body'
        add(key,i,ref,float(row['contrast']),y)
    frozen=read(ROOT/(PRE+'challenge.json'))['rows']
    for a,(tag,x,y) in zip(frozen,doc['challenge'],strict=True):
        assert a['id']==tag and a['contrast']==x
        if x is None:assert y is None
        else:add('challenge',tag,a['ref'],x,y)
    return dict(experiment='Re-fit with the local default versus OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=1',
      inputs=sha256(raw).hexdigest(),profiles={k:doc[k] for k in ['base','cuts','probe','counts','terms']},panels=tests,
      thresholdPairs={k:{p:[base[k]['contrast'][p],v] for p,v in d.items()} for k,d in refs.items()},
      scope='Raw scores with non-empty Contrast only. Counts include ineligible rows. General length cutoffs for diagnostics. Mixing fitted values and old thresholds is an error case, not a shipping path.')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runs',type=Path,nargs=2,metavar=('DEFAULT','SINGLE'))
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__:p.error('Assertions must be enabled')
    if a.record and (not a.runs or PROBE.exists() or REPORT.exists()):p.error('Need the two directories and fresh paths.')
    raw=extract(*a.runs) if a.runs else gzip.decompress(PROBE.read_bytes())
    doc=compare(raw)
    if a.record:
        with PROBE.open('xb') as f:f.write(gzip.compress(raw,mtime=0))
        with REPORT.open('x',encoding='utf8',newline='\n') as f:json.dump(doc,f,indent=2);f.write('\n')
    assert gzip.decompress(PROBE.read_bytes())==raw and read(REPORT)==doc
    print('Verified refit diagnostic',doc['inputs'])
if __name__=='__main__':main()
