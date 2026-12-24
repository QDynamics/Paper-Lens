"""Paper-clustered analysis for independent figure-mention and cue subsets."""
from pathlib import Path
from collections import Counter, defaultdict
import json,sys,gzip,math,subprocess,hashlib
import numpy as np
from measure import OUT,HERE,rate,dump,auc
from temporal_eval import previous
from validation import join
from figure_study import store
from paper_eval import read
from mixed import sha

REPS=1200
BUDGETS={'p05':20,'p01':100}
NAMES=('contrast','edits','desklib','luca')
def freeze(path,v):
    if path.exists() or '--cached' in sys.argv:assert json.loads(path.read_bytes())==v,path
    else:dump(path,v)
def readzip(k):return json.load(gzip.open(OUT/(k+'.json.gz')))
def ingest(d):
    if d:
        folder=d/'figure-study'
        with (folder/'windows.jsonl').open('rb') as stream:
            result=subprocess.run(['node',str(HERE/'figure-scores.cjs')],stdin=stream,stdout=subprocess.PIPE,check=True)
        rows=join(folder)
        for r,b in zip(rows,result.stdout.splitlines(),strict=True):
            v=json.loads(b)
            assert v['id']==r['id'] and v['hash']==r['hash']
            r.update(v)
            assert 'text' not in r
        store(OUT/'fig-study-scores.json.gz',rows)
    scores=readzip('fig-study-scores')
    data={x['id']:x for x in scores}
    index=readzip('fig-study-index')
    assert len(index)==len({x['paper'] for x in index})==len({x['digest'] for x in index})==5632
    assert len(scores)==len(data)==4*sum(len(x['choices']) for x in index)
    for a in index:
        valid=set()
        for c in a['choices']:
            cells=[data[i] for i in c['views']]
            assert [(r['n'],r['form']) for r in cells]==[(120,'raw'),(120,'spaced'),(60,'raw'),(60,'spaced')]
            assert all(x['paper']==a['paper'] for x in cells)
            c['values']={(v['n'],v['form']):v for v in cells}
            c['complete']=all(x['complete'] for x in cells)
            for g in c['groups']:
                k=(g,c['arm']);assert k not in valid
                valid.add(k)
    return index,len(scores)

def sample(articles,part,group,clean=True,paired=False):
    out={}
    for a in articles:
        if part!=a['part'] or clean and (a['fitted'] or a['seen']):continue
        hits={c['arm']:c['values'] for c in a['choices'] if group in c['groups'] and c['complete']}
        if hits and (len(hits)==2 or not paired):out[a['paper']]=hits
    return out

def quant(point,values=None):
    if point is None:return None
    if values is None:return [float(point)]
    keep=values[np.isfinite(values)]
    if len(keep)<.97*len(values):return [float(point)]
    return [float(point),*np.quantile(keep,[.025,.975]).tolist()]

def interval_roc(h,g):
    a=h[np.isfinite(h)];b=g[np.isfinite(g)]
    if not len(a) or not len(b):return None
    score=auc(a,b)
    if min(len(a),len(b))<10:return [score]
    # A row index resamples both sides of an article, including missing arms.
    rng=np.random.default_rng(20261223)
    vals=[]
    for i in range(REPS):
        indices=rng.integers(len(h),size=len(h))
        x=h[indices];y=g[indices];x=x[np.isfinite(x)];y=y[np.isfinite(y)]
        if len(x) and len(y):vals.append(auc(x,y))
    return quant(score,np.asarray(vals))

def change(a,b):
    # Aligned binary changes within articles. Small supports get a point estimate only.
    common=np.isfinite(a)&np.isfinite(b)
    assert np.array_equal(common,np.isfinite(a)) and np.array_equal(common,np.isfinite(b))
    delta=b[common]-a[common]
    if not len(delta):return None
    point=float(np.mean(delta))
    if len(delta)<10:return [point]
    rng=np.random.default_rng(20261223)
    p=np.array([(delta==-1).mean(),(delta==0).mean(),(delta==1).mean()])
    hits=rng.multinomial(len(delta),p,size=REPS)
    return quant(point,(hits[:,2]-hits[:,0])/len(delta))

def frequency(x):
    v=x[np.isfinite(x)]
    return rate(int(v.sum()),len(v))
def arrays(panel,k,m):
    return [np.array([r[arm][k][m] if arm in r else np.nan for r in panel.values()],dtype=float)
            for arm in ('original','paraphrase')]

def calibrate(index):
    result={}
    for n in [120,60]:
        size=result[str(n)]={}
        for g in ['all','cue']:
            studies=size[g]={}
            samples=sample(index,'cal',g)
            for method in NAMES:
                if n==60 and method=='edits':continue
                entry=studies[method]={}
                for form in ['raw','spaced']:
                    originals=[x['original'][(n,form)][method] for x in samples.values() if 'original' in x]
                    assert len(originals)>=100
                    ordered=sorted(originals,reverse=True)
                    entry[form]=dict(n=len(ordered),**{b:ordered[len(ordered)//k] for b,k in BUDGETS.items()})
    return result

def compare(panel,cal,n,boot):
    z={'n':len(panel),'originals':sum('original' in x for x in panel.values()),
       'rewrites':sum('paraphrase' in x for x in panel.values()),'methods':{}}
    for arm in ('original','paraphrase'):
        z[arm+'Changed']=sum(x[arm][n,'raw']['hash']!=x[arm][n,'spaced']['hash'] for x in panel.values() if arm in x)
    saved={}
    for m in NAMES:
        if m=='edits' and n==60:continue
        stats=z['methods'][m]={}
        for form in ('raw','spaced'):
            a,b=arrays(panel,(n,form),m)
            if boot:r=interval_roc(a,b)
            else:r=quant(auc(a[np.isfinite(a)],b[np.isfinite(b)])) if z['originals'] and z['rewrites'] else None
            measure=stats[form]={'auc':r}
            for settings in ('physics','local'):
                for p in BUDGETS:
                    key=settings+'-'+p
                    threshold=previous('figure'+str(n),m,p) if settings=='physics' else cal[m][form][p]
                    if form=='spaced' and settings=='local':
                        # Separate calibration under the same deterministic transform.
                        assert cal[m]['raw']['n']==cal[m][form]['n']
                    x,y=[np.where(np.isfinite(v),(v>threshold).astype(float),np.nan) for v in (a,b)]
                    f=frequency(x);t=frequency(y)
                    item=measure[key]=dict(threshold=threshold,fpr=f,tpr=t,perK=1000*f[2]/n if f else None)
                    if m!='contrast':
                        u,v=saved['contrast',form,key]
                        item['fpMinusContrast']=change(u,x)
                        item['tpMinusContrast']=change(v,y)
                    if form=='spaced':
                        first,last=saved[m,'raw',key]
                        item['fpAfterSpacing']=change(first,x)
                        item['tpAfterSpacing']=change(last,y)
                        item['origFlips']=int(np.nansum(abs(first-x)))
                        item['editedFlips']=int(np.nansum(abs(last-y)))
                    saved[m,form,key]=x,y
    return z

def audit():
    chosen=readzip('fig-reading-index')
    labels=json.loads((HERE/'fig-reading-labels.json').read_bytes())
    assert len(labels['judgments'])==len(chosen)==len({x['paper'] for x in chosen})==40
    assert sha('\n'.join(x['hash'] for x in chosen))==labels['sample']
    result={}
    for bucket in ['mention','cue']:
        ratings=Counter()
        for x,v in zip(chosen,labels['judgments'],strict=True):
            assert v['category'] in ('reading','depiction','unclear')
            if x['bucket']==bucket:ratings[v['category']]+=1
        assert sum(ratings.values())==20
        result[bucket]={'counts':dict(ratings),'reading':rate(ratings['reading'],20)}
    return result
def main():
    assert '--cached' not in sys.argv or '--freeze' not in sys.argv
    if '--freeze' not in sys.argv and not (OUT/'fig-study-frozen.json').is_file():
        raise RuntimeError('Freeze the calibration sample before evaluation.')
    d=None if '--cached' in sys.argv or '--scored' in sys.argv else Path(sys.argv[1])
    index,n=ingest(d)
    cfg=calibrate(index)
    freeze(OUT/'fig-study-frozen.json',cfg)
    if '--freeze' in sys.argv:return
    output=dict(inputCount=n,review=audit(),selection={},screened={},unfiltered={})
    for part in ['cal','test']:
        articles=[r for r in index if r['part']==part]
        row=output['selection'][part]=dict(articles=len(articles),fitted=sum(r['fitted'] for r in articles),
                seen=sum(r['seen'] for r in articles),clean=sum(not (r['seen'] or r['fitted']) for r in articles),
                clipped=sum(not c['complete'] for a in articles for c in a['choices']),
                cells=sum(len(a['choices']) for a in articles),
                windows=dict(sum((Counter(a['counts']) for a in articles),Counter())))
        print(part,row,flush=True)
    for scope in ('screened','unfiltered'):
        for group in ('all','cue'):
            for paired in (True,False):
                panel=sample(index,'test',group,scope=='screened',paired)
                for size in (120,60):
                    key=group+str(size)+('-paired' if paired else '-available')
                    row=output[scope][key]=compare(panel,cfg[str(size)][group],size,scope=='screened')
                    print(scope,key,row['originals'],row['rewrites'],flush=True)
    freeze(OUT/'fig-study.json',output)
    # These counts describe the fixed application comparison, not the
    # additionally calibrated experiment or the nested short view.
    matches=output['screened']['all120-paired']
    assert matches['originals']==matches['rewrites']==matches['n']
    export={}
    for method,variants in matches['methods'].items():
        export[method]={}
        for budget in BUDGETS:
            k='physics-'+budget
            a,b=variants['raw'][k],variants['spaced'][k]
            assert a['threshold']==b['threshold']==previous('figure120',method,budget)
            export[method][budget]=dict(threshold=a['threshold'],original=a['fpr'],revised=a['tpr'],
                    normalizedOriginal=b['fpr'],normalizedRevised=b['tpr'],
                    changedOriginal=b['origFlips'],changedRevised=b['editedFlips'])
    freeze(HERE.parents[1]/'lib'/'figure-reference.json',export)
    print('Blind reference check',output['review'])
if __name__=='__main__':main()
