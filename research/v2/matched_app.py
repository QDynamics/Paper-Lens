"""Check the application first window for all 40 reference figure paragraphs."""
import argparse,collections,gzip,json,subprocess
from pathlib import Path
from measure import HERE,OUT,load,rate
from matched import save,digest,packages
from matched_lock import read,lock
from matched_score import SCORES,CLASSIFIERS
from matched_eval import ORIGINS,BUDGETS,MODES

D=OUT/'matched-app-scores.json'
FOLDER='matched-app'
def run(**data):
    return json.loads(subprocess.run(['node',str(HERE/'matched-app.cjs')],input=json.dumps(data).encode(),
                                      check=True,stdout=subprocess.PIPE).stdout)
def prepare(d,check=False):
    raw=[]
    for (material,original),synthetic in zip(packages(d),lock(),strict=True):
        key=synthetic['paper']
        assert material['paper']==key
        for origin,v in zip(ORIGINS,[original,synthetic],strict=True):
            raw.append(dict(id=key+'-'+origin,paper=key,source=v['figure']))
    rows=run(rows=raw)
    folder=d/FOLDER
    path=folder/'windows.jsonl'
    if check or path.exists():
        assert rows==load(path)
    else:
        folder.mkdir(exist_ok=True)
        with path.open('x',encoding='utf8') as f:
            for r in rows:print(json.dumps(r),file=f)
    print(len(rows),'first windows of Results')
    return rows

def compute(data):
    panel=json.loads(gzip.decompress(SCORES.read_bytes()))
    inputs={r['paper']+'-'+c['origin']:c for r in panel['results'] for c in r['cells'] if c['path']=='app' and c['target']=='figure'}
    assert list(inputs)==[r['id'] for r in data]
    bounds=run(bounds=panel['bounds'],scored=panel['results'],rows=data)
    flips=collections.Counter()
    for r,cuts in zip(data,bounds,strict=True):
        c=inputs[r['id']]
        assert c['n']==r['n'] and c['role']==r['role'] and c['ref']==r['ref']
        if c['status']=='ok':
            assert r['hash']==c['hash'] and c['base']==r['base'] and c['phrase']==r['phrase']
            for m in CLASSIFIERS:
                for p in BUDGETS:
                    t=cuts[m][p]
                    flips[m+p]+=int((c[m]['margin']>t)!=(r[m]['margin']>t))
        else:assert r['phraseEngine']=='contrast' and r['phrase']==r['base']
        r['decision']={}
        for mode in MODES:
            e=mode if mode in CLASSIFIERS else 'contrast' if mode=='base' else r['phraseEngine']
            value=r[mode]['margin'] if mode in CLASSIFIERS else r[mode]
            r['decision'][mode]={p:int(value>cuts[e][p]) for p in BUDGETS}
    pairs=[(a,b) for a,b in zip(data[::2],data[1::2],strict=True) if not any(k[m]['clipped'] for k in (a,b) for m in CLASSIFIERS)]
    report=dict(n=len(pairs),unavailable=len(data)//2-len(pairs),flips=dict(flips))
    for name,group in [('all',pairs),('short',[z for z in pairs if z[0]['ref']=='short']),('body',[z for z in pairs if z[0]['ref']=='body'])]:
        n=len(group)
        x=report[name]=dict(n=n)
        for i,h in enumerate(ORIGINS):
            c=[r[i] for r in group]
            x[h]=dict(words=sum(k['n'] for k in c),transfer=sum(k['transferred'] for k in c),
                      references=dict(collections.Counter(k['role'] or 'generic' for k in c)))
        for p in BUDGETS:
            z=x[p]={}
            for mode in MODES:
                f,t=[sum(r[i]['decision'][mode][p] for r in group) for i in (0,1)]
                z[mode]=dict(fpr=rate(f,n),tpr=rate(t,n),fpK=1000*f/x['original']['words'] if n else None)
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    mode=p.add_mutually_exclusive_group()
    for flag in ['prepare','cached','check']:mode.add_argument('--'+flag,action='store_true')
    a=p.parse_args()
    if a.cached:
        lock()
        rows=read(D)
    elif a.prepare:
        prepare(a.cache)
        raise SystemExit()
    else:
        rows=prepare(a.cache,True)
        for r in rows:r['hash']=digest(r.pop('text').encode())
        for e in CLASSIFIERS:
            for k,r in zip(load(a.cache/FOLDER/(e+'.jsonl')),rows,strict=True):
                assert r['hash']==k['hash'] and r['id']==k['id']
                r[e]={v:k[v] for v in ['margin','clipped','raw']}
        save(D,rows,a.check)
    value=compute(rows)
    save(OUT/'matched-app.json',value,a.cached or a.check)
    print(value['n'],value['unavailable'],value['flips'])
    for k,r in value['all']['p05'].items():print(k,r['fpr'][:2],r['tpr'][:2])
