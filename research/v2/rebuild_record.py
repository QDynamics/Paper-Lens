"""Render a path-free record from an actual completed rebuild in a separate directory."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from rebuild import PHASES,commands,ROOT
DEST=ROOT/'docs'/'REBUILD.json'

def summarize(state):
    plan=[(phase,cmd) for phase in PHASES for cmd in commands(phase)]
    observed=[(d['phase'],d['command']) for d in state['done']]
    if observed!=plan:raise ValueError('Record does not represent all current commands')
    comp=state['comparison']
    if comp['changed'] or comp['files']<1:raise ValueError('Different research outputs remain')
    scores=state['scores']
    summary={}
    for phase,cmd in plan:
        if not cmd.startswith('@score '):continue
        group=cmd.split()[1]
        methods=['conpara'] if group in ('conpara-test','conpara-cal') else ['desklib'] if group=='quarters' else ['desklib','luca']
        for m in methods:
            n=scores[group+'/'+m]
            if not isinstance(n,int) or n<=0:raise ValueError('Invalid input count')
            summary.setdefault(m,{})[group]=n
    if sum(map(len,summary.values()))!=len(scores):raise ValueError('Unexpected classifier components in receipt')
    times=[]
    for name in PHASES:
        tasks=[v for v in state['done'] if v['phase']==name]
        values=[v['seconds'] for v in tasks]
        assert all(math.isfinite(x) and x>=0 for x in values)
        times.append(dict(phase=name,steps=len(tasks),seconds=round(math.fsum(values),3)))
    spec=json.dumps(plan,separators=(',',':')).encode()
    return dict(version=1,commandListSHA256=hashlib.sha256(spec).hexdigest(),
       sourceMode='download' if state['options']['download'] else 'local source cache',
       scoreMode='rescore' if state['options']['rescore'] else 'reuse and verify each input hash',
       steps=len(plan),seconds=round(math.fsum(v['seconds'] for v in times),3),phases=times,
       scoreRows={m:sum(v.values()) for m,v in summary.items()},ledgers=summary,
       compared=comp['files'],changed=0,
       scope='Reparse raw inputs and recompute statistics. Supplied human annotations, frozen references, timings and evaluation fixtures remain inputs. Counts span studies with repeated data.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('receipt',type=Path,help='rebuild.json in your finished reproduction directory')
    p.add_argument('--export',action='store_true',help='Write a new docs/REBUILD.json only if absent')
    args=p.parse_args()
    info=summarize(json.loads(args.receipt.read_bytes()))
    data=json.dumps(info,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
    if args.export:
        with DEST.open('x',newline='\n',encoding='utf8') as f:f.write(data)
    print(data)
