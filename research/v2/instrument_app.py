"""Product replay and sensitivity checks for the two admitted writing comparisons."""
import argparse, collections, gzip, json, subprocess
from pathlib import Path
from instrument_lock import lock, read, EXTRA, HERE, save, fingerprint, ROOT
from instrument_score import SCORES
from instrument_select import packages
from measure import auc

STORE=EXTRA/'product-replay.json'
ROLES=('abstract','introduction')
ARMS=('original','generated')
def run(d):
    inp=[]
    for (m,original),draft in zip(packages(d),lock(),strict=True):
        assert m['paper']==draft['paper']
        for arm,value in zip(ARMS,(original,draft),strict=True):
            inp.append(dict(paper=m['paper'],arm=arm,input={r:value[r] for r in ROLES}))
    flags=(['--escaped'] if a.escaped else [])+(['--typeset'] if a.typeset else [])
    cli=subprocess.run(['node',str(HERE/'instrument-app.cjs'),*flags],input=json.dumps(inp).encode(),
                       check=True,stdout=subprocess.PIPE)
    return [json.loads(v) for v in cli.stdout.splitlines()]
def report(rows):
    ref=read(ROOT/'lib/note-reference.json')['profiles']
    recs={z['id']:z for z in json.loads(gzip.decompress(SCORES.read_bytes()))['records']}
    seen=set()
    for v in rows:
        role=v['role']
        key='-'.join([v['paper'],role,v['arm'],'app' if role=='abstract' else 'equal'])
        assert key not in seen
        seen.add(key)
        r=recs[key]
        assert v['source']==r['source'] and v['hash']==r['hash'] and v['words']==r['n'],key
        assert v['raw']==r['values']['note'],key
        assert v['start']>=0 and v['end']>v['start']
        for b in ('p05','p01'):
            assert v[b]==(v['raw']>ref[role][b]['cut'])
    assert len(rows)==len(seen)==len(lock())*4
    changes={}
    for f in ('markdown','latex'):
        changed=[v for v in rows if not isinstance(v[f],dict) or v[f]['hash']!=v['hash']]
        changes[f]=dict(same=len(rows)-len(changed),skipped=dict(collections.Counter(v[f] for v in changed if isinstance(v[f],str))),
                      different=sum(isinstance(v[f],dict) for v in changed),
                      rawDiff=sum(isinstance(v[f],dict) and v[f]['raw']!=v['raw'] for v in changed),
                      decisions={b:sum(isinstance(v[f],dict) and (v[f]['raw']>ref[v['role']][b]['cut'])!=v[b]
                                        for v in changed) for b in ('p05','p01')})
    table={}
    for role in ROLES:
        group={a:[x for x in rows if x['role']==role and x['arm']==a] for a in ARMS}
        assert [x['paper'] for x in group['original']]==[x['paper'] for x in group['generated']]
        table[role]={}
        for k in ('raw','letters','generic'):
            line={'auc':auc(*[[x[k] for x in group[a]] for a in ARMS])}
            for b in ('p05','p01'):
                cut=ref[role][b]['cut']
                counts=[sum(x[k]>cut for x in group[a]) for a in ARMS]
                changeset=[sum((x[k]>cut)!=x[b] for x in group[a]) for a in ARMS]
                line[b]={'above':counts,'flips':changeset}
                if k=='raw':
                    assert counts==[ref[role][b]['original'][0],ref[role][b]['draft'][0]]
            table[role][k]=line
    return dict(verified=len(rows),units=['original','draft'],formats=changes,statistics=table,
                sha256=fingerprint(rows),rows=rows)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    p.add_argument('--check',action='store_true')
    p.add_argument('--cached',action='store_true')
    p.add_argument('--escaped',action='store_true')
    p.add_argument('--typeset',action='store_true',help='Test current scoring strings separately from the historical mask.')
    a=p.parse_args()
    if a.escaped:STORE=EXTRA/'escaped-replay.json'
    original=STORE
    if a.typeset:
        STORE=HERE/'production'/STORE.name
        if not a.check and not a.cached:STORE.parent.mkdir(exist_ok=True)
    if not a.cached and not a.cache:p.error('Supply cache or use --cached.')
    bundle=report(read(STORE)['rows'] if a.cached else run(a.cache))
    if a.typeset:
        first=read(original)
        different=[]
        for x,y in zip(first['rows'],bundle['rows'],strict=True):
            assert {k:v for k,v in x.items() if k!='latex'}=={k:v for k,v in y.items() if k!='latex'}
            if x['latex']==y['latex']:continue
            old,now=x['latex'],y['latex']
            for r in [old,now]:assert isinstance(r,dict)
            assert old['words']==now['words']
            different.append(dict(paper=x['paper'],role=x['role'],arm=x['arm'],before=old,after=now))
        bundle['comparison']=dict(history=first['sha256'],different=different)
        print('Original compared with current',len(different),'changes,',
              sum(v['before']['raw']!=v['after']['raw'] for v in different),'raw differences')
    print({k:v for k,v in bundle.items() if k not in ('rows','comparison')})
    save(STORE,bundle,a.check or a.cached)
