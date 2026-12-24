"""Choose a count-based role index using development data only, then lock it."""
import argparse,csv,json,gzip,hashlib,subprocess,itertools
import numpy as np
from pathlib import Path
from collections import Counter
from role_inputs import BASE, HERE, ROOT, PANEL, LABELS, CODES, TAG, groups, read,sha,encode,save,screen
STATS=BASE/'counts.json'
PLAN=BASE/'choice.json'
DEV=BASE/'development.json'
DATA=BASE/'results.jsonl.gz'
HIST=['rule','position','fallback','grouped']
FILES=['lib/discourse.js','lib/science.js','lib/prose.js','lib/structure.js','lib/quantities.js',
    'research/v2/role-scan.cjs','research/v2/role_inputs.py','research/v2/role_trial.py','research/v2/argument_sources.py']
def methods():return {k:sha((ROOT/k).read_text('utf8')) for k in FILES}
def targets():
    assert sha(LABELS.read_text('utf8'))=='e155e6e82e8964872d6740c72befe0bae24d3ff0cda1724b570518e184d5138f'
    tags={int(x['number']):[CODES.index(k) for k in x['primary']] for x in csv.DictReader(LABELS.read_text('utf8').splitlines())}
    assert len(tags)==52 and sum(map(len,tags.values()))==295
    return tags
def send(cfg,items):
    rows=[]
    for r in items:
        x=dict(full=r['full'],ranges=[[a,b] for a,b,_ in r['sentences']])
        if cfg.get('fit'):x['labels']=r['labels']
        rows.append(encode(x))
    output=subprocess.check_output(['node',str(HERE/'role-scan.cjs')],cwd=ROOT,input=encode(cfg)+b''.join(rows))
    return [json.loads(line) for line in output.splitlines()]
def fit(d,check):
    screen(d,True)
    train=list(groups(d,'train'))
    stats,=send(dict(fit=True),train)
    assert len(train)==1595 and sum(stats['count'])==10798
    save(STATS,stats,check)
    print('Training',stats['count'],len(stats['words']))
def score(c):
    # End column is for skipped rows. It is never an extra target class.
    z=np.asarray(c)
    col=z[...,:,:5].sum(axis=-2)
    row=z.sum(axis=-1)
    diag=np.diagonal(z[...,:,:5],axis1=-2,axis2=-1)
    f=2*diag/np.maximum(1,row+col)
    return np.stack([f.mean(axis=-1),diag.sum(axis=-1)/np.maximum(1,row.sum(axis=-1)),
        2*diag.sum(axis=-1)/np.maximum(1,(row+col).sum(axis=-1))],axis=-1)
def matrix(y,p):
    c=np.zeros((5,6),np.int64)
    np.add.at(c,(y,p),1)
    return c
def make_order():
    grid=itertools.product((.45,.8,1.),(.35,.65,1.),(0.,.4,.85),(0.,.35,.8,1.2),(.4,.75,1.))
    return {'v%03d'%i:dict(prior=a,position=b,tags=c,context=e,words=f) for i,(a,b,c,e,f) in enumerate(grid)}
def choose(d,check):
    order=make_order()
    dev=list(groups(d,'dev'))
    stats=read(STATS)
    response=send(dict(stats=stats,runs=order),dev)
    y=sum([r['labels'] for r in dev],[])
    assert len(response)==len(dev)==283 and len(y)==1938
    m={}
    for k in [*HIST,*order]:
        pred=[s for x in response for s in x['annotated'][k]]
        m[k]=score(matrix(y,pred)).tolist()
    best=lambda xs:max(xs,key=lambda k:(m[k][0],m[k][1],k))
    base=best(HIST);winner=best(order)
    local=best([k for k,s in order.items() if not s['context']])
    save(DEV,dict(order=['macroF1','accuracy','microF1'],known=HIST,runs=order,performance=m),check)
    config=order[winner]
    runs={'winner':config,'local':order[local],'tokens':{**config,'position':0.,'context':0.,'tags':0.},
          'woPos':{**config,'position':0.},'woTags':{**config,'tags':0.},'woWords':{**config,'words':0.},
          'woContext':{**config,'context':0.}}
    full=send(dict(stats=stats,runs={'winner':config},primary='winner'),dev)
    margins=[m for r in full for m in r['annotated']['margin']]
    cut=sorted(margins)[len(margins)//4]
    a=dict(base=base,winner=winner,local=local,runs=runs,methods=methods(),margin=cut,
           fit=sha(encode(stats).decode()),dev=sha(encode(read(DEV)).decode()),physics=sha(encode(targets()).decode()))
    save(PLAN,a,check)
    for name in [*HIST,winner,local]:print(name,' '.join('%.4f'%v for v in m[name]),order.get(name,{}))
    print('Low margin cut',cut)
def sealed():
    plan=read(PLAN)
    assert plan['methods']==methods()
    assert plan['fit']==sha(encode(read(STATS)).decode()) and plan['dev']==sha(encode(read(DEV)).decode())
    assert plan['physics']==sha(encode(targets()).decode())
    return plan
def link(a,b):
    intersections=[max(0,min(a[1],q[1])-max(a[0],q[0])) for q in b]
    return intersections.index(max(intersections)) if any(intersections) else None
def confirm(d,check):
    plan=sealed();out=[]
    for part in ['dev','test','physics']:
        data=list(groups(d,part))
        values=send(dict(stats=read(STATS),runs=plan['runs'],primary='winner',actual=True),data)
        for x,r in zip(data,values,strict=True):
            truth=targets()[x['number']] if part=='physics' else x['labels']
            bounds=[p[:2] for p in x['sentences']]
            assert len(truth)==len(bounds)==len(r['annotated']['winner'])
            out.append(dict(id=x['id'],part=part,number=x.get('number'),raw=sha(x['full']),truth=truth,given=bounds,
                mapping=[link(a,r['ranges']) for a in bounds],**r))
    buf=b''.join(encode(x) for x in out)
    if check or DATA.exists():
        if gzip.decompress(DATA.read_bytes())!=buf:raise ValueError('Inconsistent role output')
    else:
        with DATA.open('xb') as f:f.write(gzip.compress(buf,mtime=0))
    print('Rows',len(out))
def cached():
    plan=sealed()
    out=[json.loads(v) for v in gzip.open(DATA,'rb')]
    assert Counter(r['part'] for r in out)=={'dev':283,'test':226,'physics':52}
    assert all(r['mapping']==[link(a,r['ranges']) for a in r['given']] for r in out)
    return plan,out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['fit','choose','confirm','cached'])
    p.add_argument('d',type=Path,nargs='?');p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.action=='cached':print('cached',len(cached()[1]))
    else:globals()[a.action](a.d,a.check)
