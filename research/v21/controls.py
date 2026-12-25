"""Private, offline inputs only. Usage: python controls.py <RAID directory> <2.0 research cache>"""
import csv, json, sys, hashlib, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
raid,cache=map(Path,sys.argv[1:3])
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def records(path):return [json.loads(x) for x in path.read_text(encoding='utf8').splitlines()]
def read(path):return json.loads(path.read_bytes())
if not __debug__:raise RuntimeError('Assertions required')
assert digest(raid/'predictions.json')=='0f91d6415562b48faf6ecb96da978793b0848d333c316c895194a213fe2af0a6'
assert digest(raid/'test_none.csv')=='90f135c593158d3eb33ee7b5ba7867209ef29a5d9fc9646856aea069aa486b04'
scores={r['id']:r['score'] for r in read(raid/'predictions.json')}
with (raid/'test_none.csv').open(encoding='utf8',newline='') as f:
    rows=list(csv.DictReader(f))[:7000]
cut=0.09931617913876789
neg=[x for x in rows if scores[x['id']]<cut]
pos=[x for x in rows if scores[x['id']]>=cut]
assert len(pos)==6801 and len(neg)==199
queries=[]
for name,arm in [('below',neg),('above',pos)]:
    for x in sorted(arm,key=lambda x:hashlib.sha256(x['id'].encode()).digest())[:199]:
        queries.append(['raid',name,'abstract',x['generation']])
q=cache/'quantum-revisions/windows.jsonl'
qt={r['id']:r['text'] for r in records(q)}
assert len(qt)==348
for i in range(1,61):
    key=f'{i:03}-'
    if key+'light' not in qt:
        assert i in [25,60]
        continue
    for arm in ('initial','original','light','rewrite'):
        queries.append(['revision',arm,'abstract',qt[key+arm]])
    queries.append(['revision','mixed','abstract',qt[key+'initial'],qt[key+'rewrite']])
m=cache/'measurement/windows.jsonl'
mw={r['id']:r['text'] for r in records(m)}
d=HERE.parent/'v2/measurement/drafts.json'
for x in read(d):
    for kind in ('abstract','introduction','figure'):
        key=x['paper']+'-'+kind+('-0' if kind=='abstract' else '-120')
        if key not in mw:
            assert kind=='figure'
            continue  # Missing 120-word source; omit the entire triplet.
        queries.append(['notes-'+kind,'published',kind,mw[key]])
        queries.append(['notes-'+kind,'draft',kind,x[kind]])
        queries.append(['notes-'+kind,'mixed',kind,mw[key],x[kind]])
payload=json.dumps(queries,ensure_ascii=True,separators=(',',':')).encode()
run=subprocess.run(['node',str(HERE/'controls.cjs')],input=payload,stdout=subprocess.PIPE,check=True)
out=dict(inputSHA256=hashlib.sha256(payload).hexdigest(),files={str(p.parent.name+'/'+p.name):digest(p) for p in (q,m,d)},results=json.loads(run.stdout))
(HERE/'controls.json').write_bytes((json.dumps(out,indent=2,allow_nan=False)+'\n').encode())
print('verified',len(queries),'inputs')
