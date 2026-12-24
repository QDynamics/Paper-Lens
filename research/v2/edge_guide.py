"""§55 product check. Use --cache for the real app or replay only the independent counts."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryFile

from edge_inputs import HERE, ROOT, BUDGETS, STORE, saved, material, walk, sha, enc, load
from edge_replay import METHODS, LOCAL, expect, bounds, file, read

CODE=HERE/'edge-guide.cjs'
RECORD=HERE/'edge-guidance.json'
def expected(section,v,method):
    extra=v.get('scores',{}).get(method)
    clipped=bool(extra and any(t['clipped'] for t in extra['rows']))
    for budget,decision in zip(BUDGETS,expect(section,v,method,extra),strict=True):
        n=v['n']
        name=None
        if not clipped:
            if section=='abstract':
                if n in (79,80):name='abstract-start'
            elif n in (89,90):name='reference'
            elif n in (149,150):name='split'
            elif n in (178,179,180):name='rebalance'
        grid=[]
        changed=None
        if name=='reference':
            for i,k in enumerate((60,120)):
                x=extra['rows'][0]['margin'] if extra else v['spans'][0]['both'][i]
                limit=bounds('body' if i else 'short',section+str(k),method if extra else 'contrast',budget)
                assert (x>limit)==bool(decision['grid'][i])
                grid.append([x,limit,x>limit,i==n-89,section+str(k)])
            changed=grid[0][2]!=grid[1][2]
        yield [name,decision['codes'],grid,changed]

def browser(cache,records,output):
    with TemporaryFile() as request:
        for item,r in zip(material(cache),records,strict=True):
            assert all(r[key]==value for key,value in item['meta'].items())
            assert sha(item['text'].encode())==r['originalDigest']
            source=item['text'].removeprefix('\ufeff').replace('\r\n','\n').replace('\r','\n')
            # Escape U+2028 and U+2029. Node readline treats them as record delimiters.
            packet=dict(source=source,profile=r['section'],values=list(walk(r)))
            request.write((json.dumps(packet,ensure_ascii=True,separators=(',',':'))+'\n').encode('ascii'))
        request.seek(0)
        subprocess.run(['node',str(CODE)],cwd=ROOT,stdin=request,stdout=output,check=True)
        output.seek(0)

def check(cache=None,quick=False):
    methods=('quick',) if quick else METHODS
    records=saved() if quick else read()[0]
    counters={m:{p:Counter() for p in BUDGETS} for m in methods}
    digest=sha256()
    selections=0
    with TemporaryFile() as data:
        if cache:browser(cache,records,data)
        for r in records:
            for v in walk(r):
                group=[]
                for m in methods:
                    for p,obs in zip(BUDGETS,expected(r['section'],v,m),strict=True):
                        group.append(obs)
                        c=counters[m][p]
                        c[obs[0] or 'none']+=1
                        c['changed']+=int(bool(obs[3]))
                        c['above']+=obs[1].count(1)
                        c['unassessed']+=obs[1].count(None)
                if cache:assert json.loads(data.readline())==group,(selections,r['section'],v['n'])
                digest.update(enc(group))
                selections+=1
        assert not data.read(1)
    assert selections==75272
    files=[STORE,CODE,HERE/'edge_guide.py',HERE/'edge_replay.py',HERE/'edge_inputs.py',HERE/'whole_replay.py',
           ROOT/'ui/length-guide.js',ROOT/'ui/workbench.js',ROOT/'ui/workbench.css']
    if not quick:files.extend(file(k) for k in LOCAL)
    return dict(schema='paper-lens-length-guide/1',selections=selections,
                checks=selections*len(methods)*len(BUDGETS),digest=digest.hexdigest(),
                counts=counters,files={f.relative_to(ROOT).as_posix():sha(f.read_bytes()) for f in files})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path)
    p.add_argument('--quick',action='store_true',help='Run only a development check of the offline metric, without recording.')
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__ or a.record and (not a.cache or a.quick or RECORD.exists()):
        p.error('Use assertions. Only record all three methods on original data to a fresh file.')
    result=check(a.cache,a.quick)
    if a.record:
        with RECORD.open('xb') as stream:stream.write(enc(result))
    if not a.quick:assert load(RECORD)==result
    print(result['checks'],'guide decisions,',result['digest'], 'with app code and actual prose' if a.cache else 'recomputed from stored numbers')
    for k,v in result['counts'].items():print(k,dict(v['p05']))
