"""Rejoin only classifier scores to exact inputs and check the deployed omission statistic."""
import argparse,hashlib,json,math,subprocess,tempfile
from pathlib import Path
from trace_prepare import NAME,BASE,META,HERE,read,records,install,sha,dh,save,cached as pieces
from paragraph_score import CLASSIFIERS,OFFSETS
SCORES=BASE/'values.jsonl.gz'
TIMES=BASE/'timing.json'
CHANNELS=('shift',*CLASSIFIERS)
def checkrow(i,r,h):
    assert r['id']=='p'+str(i) and len(r['hash'])==64 and math.isfinite(r['shift']) and r['n']>=6
    h.update((r['id']+' '+r['hash']+'\n').encode())
    for k in CLASSIFIERS:
        x=r[k]
        assert set(x)=={'clipped','margin','raw'} and type(x['clipped']) is bool and math.isfinite(x['margin'])
        assert all(math.isfinite(v) for v in x['raw'])
        assert abs(x['margin']-max(v-t for v,t in zip(x['raw'],OFFSETS[k],strict=True)))<1e-8
def generate(d,timing,check):
    sub=d/NAME
    x=read(META)
    details={k:dict(ms=[],setup=set(),clipped=0) for k in CLASSIFIERS}
    if check:assert SCORES.exists()
    h=hashlib.sha256()
    with tempfile.TemporaryFile() as q,tempfile.TemporaryFile() as f:
        with (sub/'windows.jsonl').open('rb') as inp:
            subprocess.run(['node',str(HERE/'trace-pieces.cjs'),'words'],stdin=inp,stdout=q,check=True)
        q.seek(0)
        for i,(w,v,*channels) in enumerate(zip(records(sub/'windows.jsonl'),map(json.loads,q),
                   *[records(sub/(k+'.jsonl')) for k in CLASSIFIERS],strict=True)):
            z=dict(id=w['id'],hash=sha(w['text']),n=v['n'],shift=v['value'])
            for k,r in zip(CLASSIFIERS,channels,strict=True):
                assert r['id']==w['id'] and r['hash']==z['hash']
                z[k]={p:r[p] for p in ('clipped','raw','margin')}
                details[k]['ms'].append(r['ms']);details[k]['setup'].add(r['setup'])
                details[k]['clipped']+=int(r['clipped'])
            checkrow(i,z,h)
            f.write(json.dumps(z,allow_nan=False,separators=(',',':')).encode()+b'\n')
        assert h.hexdigest()==x['requests'] and i+1==x['rows']
        install(f,SCORES,True)
    if timing:
        times={}
        for k,y in details.items():
            times[k]=dict(**read(sub/(k+'-component.json')),minutes=math.fsum(y['ms'])/60000,
                         inputs=x['rows'],setup=sorted(y['setup']),ms=math.fsum(y['ms'])/x['rows'],clipped=y['clipped'])
        save(TIMES,dict(requests=x['requests'],results=dh(SCORES),times=times),False)
def cached():
    rows=pieces()
    times=read(TIMES);m=read(META)
    assert times['results']==dh(SCORES) and times['requests']==m['requests']
    scores=[];h=hashlib.sha256()
    for i,r in enumerate(records(SCORES)):
        checkrow(i,r,h)
        scores.append(dict(n=r['n'],shift=r['shift'],**{k:r[k]['margin'] for k in CLASSIFIERS},
                           clips=[k for k in CLASSIFIERS if r[k]['clipped']]))
    assert h.hexdigest()==m['requests'] and m['rows']==len(scores)
    for k in CLASSIFIERS:
        y=times['times'][k]
        assert y['inputs']==len(scores) and y['clipped']==sum(k in r['clips'] for r in scores)
        assert min(y['setup'])>0 and y['component']==k and abs(y['ms']*len(scores)-y['minutes']*60000)<1e-6
    for row in rows:
        if row['reason']!='ok':continue
        base=scores[row['base']]
        assert row['count']==base['n'] and abs(row['phrasing']-base['shift'])<1e-8
        clips=set(base['clips'])
        for l in row['lines']:
            a,b,c=[scores[v] for v in l['views']]
            assert a['n']==l['n'] and b['n']>=a['n'] and c['n']==base['n']-a['n']
            assert abs(base['shift']-c['shift']-l['delta'])<1e-8
            clips.update(a['clips']+b['clips']+c['clips'])
        row['clips']=sorted(clips)
        if clips:row['reason']='clipped'
    return rows,scores
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('root',type=Path,nargs='?')
    g=a.add_mutually_exclusive_group();g.add_argument('--check',action='store_true');g.add_argument('--timing',action='store_true')
    opts=a.parse_args()
    if opts.root:generate(opts.root,opts.timing,opts.check)
    rows,scores=cached()
    print('Verified',len(rows),'documents',len(scores),'inputs',sum(r['reason']=='ok' for r in rows),'comparable abstracts')
