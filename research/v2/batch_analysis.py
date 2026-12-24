"""Use the app's four reference settings. Count each position and affected paper separately."""
import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from batch_study import HERE,ROOT,CLASSIFIERS,CODES,SIZES,ledger,verified,sha,encode

SCRIPT=HERE/'batch-readings.cjs'
REPORT=HERE/'batch-results.json'
SETTINGS=['physics/p05','physics/p01','general/p05','general/p01']
ROLES=['abstract0','introduction60','introduction120','figure60','figure120']

def decisions(e):
    info,rows=verified(e)
    assert len({r['hash'] for r in rows})==sum(SIZES.values())
    assert set(info['counts'])==set(SIZES)
    for t in info['counts'].values():
        assert set(t)=={*CODES,'hotRemove','hotReverse'}
    payload=b''.join(encode(dict(engine=e,role=r['role'],readings=r['readings'],hash=r['hash'])) for r in rows)
    result=subprocess.run(['node',str(SCRIPT)],input=payload,stdout=subprocess.PIPE,check=True,cwd=ROOT)
    for r,z in zip(rows,map(json.loads,result.stdout.splitlines()),strict=True):
        assert r['hash']==z['hash'] and r['role'] in ROLES
        assert z['judgments'].keys()==r['readings'].keys()
        assert len({q['clipped'] for q in r['readings'].values()})==1
        assert r['role']!='abstract0' or 80<=r['n']<=360
        r['verdict']=z['judgments']
        for k,q in r['verdict'].items():
            if q is None:
                assert r['readings'][k]['clipped']
                continue
            assert set(q.keys())==set(SETTINGS)
            for threshold,flag,percentile in q.values():
                assert flag==(r['readings'][k]['margin']>threshold)
                assert 0<=percentile<=100
    return info,rows

def stats(rows,other):
    a=[r for r in rows if other in r['readings']]
    v=[r for r in a if r['verdict'][other] and r['verdict']['standard']]
    assert len(a)>0
    value=dict(offered=len(a),n=len(v),skipped=len(a)-len(v),
               papers=len(set(r['paper'] for r in v)))
    diffs=np.array([r['readings'][other]['margin']-r['readings']['standard']['margin'] for r in v],dtype=float)
    value.update(changed=int((diffs!=0).sum()),median=float(np.median(abs(diffs))),
        upper=float(np.quantile(abs(diffs),.95)),maximum=float(max(abs(diffs))))
    impact=value['settings']={}
    for k in SETTINGS:
        triggers=[]
        t=[]
        for r in v:
            c,base,p0=r['verdict']['standard'][k]
            d,now,p1=r['verdict'][other][k]
            assert c==d
            t.append([int(base),int(now),abs(p1-p0)])
            if base!=now:
                triggers.append(dict(paper=r['paper'],i=r['i'],role=r['role'],before=base,after=now,threshold=c,
                     margins=[r['readings'][m]['margin'] for m in ('standard',other)]))
        x,y,p=np.array(t,dtype=int).T
        rose=int((y>x).sum());fell=int((x>y).sum())
        assert len(triggers)==rose+fell and int(y.sum()-x.sum())==rose-fell
        impact[k]=dict(initial=int(x.sum()),other=int(y.sum()),up=rose,down=fell,
             percentileChanged=int((p!=0).sum()),largestStep=int(p.max()),
             papersAffected=len({x['paper'] for x in triggers}),positions=triggers)
    return value

def nominal(rows):
    # Keep overlapping eligibility across settings visible. Do not sum settings or requests.
    out={}
    for setting in SETTINGS:
        usable=[x for x in rows if x['verdict']['standard']]
        flagged={x['i'] for x in usable if x['verdict']['standard'][setting][1]}
        active=[x for x in usable if any(q and q[setting][1]!=x['verdict']['standard'][setting][1]
                 for q in x['verdict'].values())]
        out[setting]=dict(n=len(usable),papers=len({r['paper'] for r in usable}),
            baseline=len(flagged),affected=len(active),affectedPapers=len({x['paper'] for x in active}),
            baselineAffected=len({x['i'] for x in active}&flagged))
    return out

def combined(rows):
    # Union across repeated observations. Settings are alternate decisions for
    # the same score, not independent observations or an ensemble vote.
    assessed=[r for r in rows if r['verdict']['standard']]
    full=[r for r in assessed if any(
      other[k][1]!=r['verdict']['standard'][k][1]
      for other in r['verdict'].values() for k in SETTINGS)]
    def count(keys):
        return dict(positions=len(keys),papers=len({x['paper'] for x in keys}))
    return dict(eligible=count(assessed),changed=count(full),
                byRole={k:count([r for r in full if r['role']==k])
                        for k in ROLES if any(r['role']==k for r in assessed)})

def analyze(e):
    h,rows=decisions(e)
    metrics={}
    for tag,n in SIZES.items():
        group=[v for v in rows if v['cohort']==tag]
        assert len(group)==n
        times=h['counts'][tag]
        runs={k:stats(group,k) for k in CODES[1:]}
        for k,val in runs.items():
            assert val['offered']==times[k]['evaluated']
        roles={}
        for name in ROLES:
            subset=[x for x in group if x['role']==name]
            if subset:
                roles[name]={k:stats(subset,k) for k in CODES[1:]}
        settings=nominal(group)
        union=combined(group)
        for k,v in settings.items():
            affected={x['i'] for s in runs.values() for x in s['settings'][k]['positions']}
            assert len(affected)==v['affected'] and len(affected)<=union['changed']['positions']
        for mode,t in runs.items():
            assert sum(v[mode]['n'] for v in roles.values())==t['n']
            assert sum(v[mode]['changed'] for v in roles.values())==t['changed']
        metrics[tag]=dict(runs=runs,roles=roles,anyChange=settings,union=union,timing=times)
    return dict(ledger=sha(ledger(e).read_bytes()),setup=h['setup'],inputs=h['inputs'],results=metrics,
                component=h['environment'],resolution=h['resolution'])

def overall(evaluations):
    labels={x['inputs'] for x in evaluations.values()}
    assert len(labels)==1
    return encode(dict(schema='paper-lens-batch-review/1',methods={x.name:sha(x.read_bytes()) for x in
                       [Path(__file__),SCRIPT]},engines=evaluations))

def show(e,item):
    print('Engine',e)
    for tag,w in item['results'].items():
        print(tag,[(s,q['affected'],q['affectedPapers']) for s,q in w['anyChange'].items()])
        for mode,z in w['runs'].items():
            print(' ',mode,z['n'],z['changed'],*[round(z[k],6) for k in ('median','upper','maximum')],
                 [(w['up'],w['down']) for w in z['settings'].values()])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true')
    p.add_argument('--preview',choices=CLASSIFIERS)
    a=p.parse_args()
    if not __debug__:p.error('Assertions required.')
    if a.preview:show(a.preview,analyze(a.preview))
    else:
        blob=overall({e:analyze(e) for e in CLASSIFIERS})
        if a.record:
            with REPORT.open('xb') as f:f.write(blob)
        assert REPORT.read_bytes()==blob
        print('Verified all batch comparisons',sha(blob))
