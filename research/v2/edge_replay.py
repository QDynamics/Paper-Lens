"""§55. Check all live application verdicts against independent threshold arithmetic."""
from collections import Counter
from hashlib import sha256
import argparse
import json
import subprocess
from tempfile import TemporaryFile

from edge_inputs import HERE, ROOT, LOCAL, STORE, BUDGETS, enc, saved, sha, walk, load
from edge_scores import checked, file
from whole_replay import bounds

JS=HERE/'edge-check.cjs'
SUMMARY=HERE/'edge-replay.json'
METHODS=('quick',*LOCAL)
def flag(section,n,m,p,x):
    if x is None:return None
    if section=='abstract':
        if n<80:return None
        ref,role,name='abstract','abstract0','rank'
    else:
        ref,role,name=('short',section+'60','contrast') if n<90 else ('body',section+'120','contrast')
    return int(x>bounds(ref,role,name if m=='quick' else m,p))

def expect(section,v,m,extra):
    rows=[]
    for i,p in enumerate(BUDGETS):
        codes=[]
        grid=None
        for j,b in enumerate(v['spans']):
            x=b['raw']
            if m=='quick':
                assert flag(section,b['n'],m,p,x)==b['codes'][i]
            else:
                value=extra['rows'][j]
                x=None if value['clipped'] else value['margin']
            codes.append(flag(section,b['n'],m,p,x))
            if 'both' in b and x is not None:
                assert len(v['spans'])==1 and v['n'] in (89,90)
                grid=[flag(section,n,m,p,b['both'][u] if m=='quick' else x) for u,n in enumerate((60,120))]
                assert grid[v['n']-89]==codes[0]
        rows.append(dict(codes=codes,**(dict(grid=grid) if grid is not None else {})))
    return rows

def read():
    records=saved()
    scores={m:checked(m,records) for m in LOCAL}
    cfg={m:dict(schema='paper-lens-scores/2',engine=m,**{k:h['info'][k] for k in
           ('device','precision','revision')}) for m,(h,_) in scores.items()}
    it={m:iter(v) for m,(_,v) in scores.items()}
    for r in records:
        for v in walk(r):
            extra={m:dict(**cfg[m],rows=next(it[m])) for m in LOCAL}
            v['scores']=extra
    for key in it:assert next(it[key],None) is None
    return records,{m:h for m,(h,_) in scores.items()}

def evaluate(records,check=False):
    def values():
        for r in records:
            for v in walk(r):yield r['section'],v
    digest=sha256()
    counts=Counter()
    with TemporaryFile() as input_f,TemporaryFile() as output_f:
        if check:
            for s,v in values():
                item={k:w for k,w in v.items() if k not in ('scores','decision')}
                input_f.write(enc(dict(s=s,v=item,scores=v['scores'])))
            input_f.seek(0)
            subprocess.run(['node',str(JS)],cwd=ROOT,stdin=input_f,stdout=output_f,check=True)
            output_f.seek(0)
        for s,v in values():
            outputs={m:expect(s,v,m,v['scores'].get(m)) for m in METHODS}
            if check:assert outputs==json.loads(output_f.readline())
            v['decision']=outputs
            digest.update(enc(outputs))
            counts['selections']+=1
            counts['windows']+=len(v['spans'])
            for m,decisions in outputs.items():
                for p,d in zip(BUDGETS,decisions,strict=True):
                    counts['compared.'+m+'.'+p]+=sum(c is not None for c in d['codes'])
                    counts['above.'+m+'.'+p]+=d['codes'].count(1)
                    counts['grid.'+m+'.'+p]+=int('grid' in d)
        assert not output_f.read(1)
    return dict(schema='paper-lens-edge-decisions/1',decisions=digest.hexdigest(),counts=dict(counts))

def attach(records,check=False):
    return dict(**evaluate(records,check),
                files={f.relative_to(ROOT).as_posix():sha(f.read_bytes()) for f in
                [STORE,JS,HERE/'edge_replay.py',HERE/'whole_replay.py',*(file(k) for k in LOCAL)]})

def validated(record=False,check=False):
    records,headers=read()
    summary=attach(records,check=check)
    if record:
        assert check
        with SUMMARY.open('xb') as f:f.write(enc(summary))
    assert load(SUMMARY)==summary
    return records,headers,summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__ or a.record and SUMMARY.exists():p.error('Use assertions and record to a fresh path only.')
    _,_,s=validated(a.record,True)
    print('Identical decisions for',s['counts']['selections'],'selections and',s['counts']['windows'],
          'windows, both budgets including nulls and alternate reference lines.',s['decisions'])
