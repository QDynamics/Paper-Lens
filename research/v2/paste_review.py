"""Paired entry-route diagnostics on frozen data. Raw words never appear here."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import numpy as np
from paste_extract import OUT,HERE,ROLES,RELEASE,selected,stamp,digest,encode
DEST=HERE/'paste-review.json'
TRIALS=2000

def interval(v,key):
    # A paired empirical paper bootstrap is multinomial over the observed differences.
    counts=np.bincount(np.asarray(v,dtype=int)+1,minlength=3)
    n=len(v)
    if not n:return None
    rng=np.random.default_rng(int(digest('paper-lens-input-v1:'+key)[:16],16))
    mass=rng.multinomial(n,counts/n,size=TRIALS)
    vals=(mass[:,2]-mass[:,0])/n
    return [round(float(x),7) for x in [sum(v)/n,*np.quantile(vals,[.025,.975])]]

def check(row):
    for mode,v in row.items():
        assert 0<=v['hit']<=v['evaluable']<=v['windows']
        assert 0<=v['highlighted']<=v['tokens']
        assert (v['tokens']>0)==(v['evaluable']>0)
        assert bool(v['hit'])==bool(v['highlighted'])
        for k in ('words','partition','references','scored'):assert len(v[k])==64
        if mode=='standalone':assert not v['tokens']
    if 'combined' in row:
        a=row['manual'];b=row['combined']
        assert (a['words'],a['partition'])==(b['words'],b['partition'])
def marginal(rows,name):
    a=[row[name] for row in rows]
    return dict(offered=len(a),measured=sum(bool(v['tokens']) for v in a),
        abstract=sum(v['abstract'] for v in a),multi=sum(v['evaluable']>1 for v in a),
        alerts=sum(bool(v['hit']) for v in a),roles=dict(Counter('+'.join(v['roles']) or 'none' for v in a)))
def delta(rows,a,b,tag):
    v=[(x[a],x[b]) for x in rows]
    enter=sum(u['hit']==0 and w['hit']>0 for u,w in v)
    leave=sum(u['hit']>0 and w['hit']==0 for u,w in v)
    assert all(u['words']==w['words'] and u['tokens']==w['tokens']>0 for u,w in v)
    changes=[int(w['hit']>0)-int(u['hit']>0) for u,w in v]
    assert sum(changes)==enter-leave
    def same(k):return sum(u[k]==w[k] for u,w in v)
    return dict(n=len(rows),a=sum(bool(x['hit']) for x,y in v),b=sum(bool(y['hit']) for x,y in v),
        enter=enter,leave=leave,delta=interval(changes,tag),samePartition=same('partition'),
        sameReferences=same('references'),sameReadings=same('scored'),
        sameAll=sum(all(x[k]==y[k] for k in ('partition','references','scored')) for x,y in v))
def report(tag,arms,population):
    lengths={len(v) for v in arms.values()}
    assert len(lengths)==1 and max(lengths)<=population
    n=lengths.pop()
    modes=list(next(iter(arms.values()))[0])
    for rows in arms.values():
        for row in rows:
            assert set(modes)==set(row)
            check(row)
    details={k:{m:marginal(rows,m) for m in modes} for k,rows in arms.items()}
    tests=[('auto','manual'),('auto','heading'),('manual','heading')]
    if 'combined' in modes:tests.extend([('manual','combined'),('auto','combined')])
    if 'full' in modes:tests.extend((n,'full') for n in ('auto','manual','heading'))
    pairs={}
    for a,b in tests:
        absent=unequal=0;keep=[]
        for i in range(n):
            data=[r[i] for r in arms.values()]
            if not all(q[a]['tokens'] and q[b]['tokens'] for q in data):
                absent+=1;continue
            if not all(q[a]['words']==q[b]['words'] for q in data):
                unequal+=1;continue
            keep.append(i)
        key=a+'-'+b
        pairs[key]=dict(missingScore=absent,differentWords=unequal,retained=len(keep),
            arms={k:delta([r[i] for i in keep],a,b,tag+'/'+key) for k,r in arms.items()})
        assert absent+unequal+len(keep)==n
    return dict(total=population,available=n,missing=population-n,all=details,pairs=pairs)

def audit():
    with gzip.open(OUT,'rb') as f:
        assert json.loads(next(f))==dict(schema='paper-lens-entry/1',methods=stamp())
        lines=list(map(json.loads,f))
    by={x['key']:x for x in lines}
    assert len(by)==len(lines)
    material={};wanted=set()
    refs,groups=selected()
    for k,ref in refs.items():
        row=by[digest(k)]
        assert row['source']==ref['rawHash'] and row['role']=='abstract'
        wanted.add(row['key'])
    for name,items in groups.items():
        for subset in ['all','clean']:
            chosen=[pair for pair in items if subset=='all' or not any(refs[v]['artifact'] for v in pair)]
            arms={side:[by[digest(p[i])]['modes'] for p in chosen] for i,side in enumerate(['original','variant'])}
            tag='gen/'+name+'/'+subset
            material[tag]=report(tag,arms,len(chosen))
    selected_notes=json.loads((HERE/'measurement'/'assignment.json').read_bytes())['picked']
    notes=json.loads((HERE/'measurement'/'drafts.json').read_bytes())
    assert [v['paper'] for v in notes]==selected_notes and len(set(selected_notes))==60
    for role in ROLES:
        sides={}
        for side in ('original','draft'):
            pick=[]
            for d in notes:
                k=digest(d['paper'])+'/'+role+'/'+side
                wanted.add(k)
                r=by[k]
                assert r['role']==role
                if side=='draft':assert r['source']==digest(d[role])
                pick.append(r['modes'])
            sides[side]=pick
        tag='notes/'+role
        material[tag]=report(tag,sides,len(notes))
    full=json.loads(RELEASE.read_bytes())['trials']
    assert len(full)==905
    for role in ROLES[:2]:
        rows=[]
        for f in full:
            v=by[f['id']]
            assert v['role']=='paper' and v['source']==f['hash']
            wanted.add(v['key'])
            if role in v['sections']:
                s=v['sections'][role]
                assert 0<=s['start']<s['end']<=f['characters']
                rows.append(s['modes'])
        tag='papers/'+role
        material[tag]=report(tag,dict(original=rows),len(full))
    assert wanted==by.keys()
    return dict(schema='paper-lens-entry-results/1',count=len(wanted),
        normalized=sum(l['source']!=l['normalized'] for l in lines),
        source=digest(gzip.decompress(OUT.read_bytes()).decode()),replicates=TRIALS,
        code=digest(Path(__file__).read_text('utf8')),groups=material)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    v=audit()
    if a.record:
        with DEST.open('xb') as f:f.write(encode(v))
    assert json.loads(DEST.read_bytes())==v
    print('Compared',v['count'],'records in',len(v['groups']),'groups. Input line ending changes',v['normalized'])
