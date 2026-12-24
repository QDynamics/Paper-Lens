"""Document-level calibration and paired resampling for first-visit localization."""
import argparse,statistics
from collections import defaultdict
import numpy as np
from measure import rate,thresholds,ROOT
from scan_score import cached,COST,INPUTS,SOURCE,SCORES,BASE,read,save,dh
from scan_words import WORDS
from matched import fingerprint
PICK=BASE/'selection.json'
RESULT=BASE/'outcomes.json'
BASIC=['contrast','cross','desklib','luca']
CHANNELS=BASIC+['paired']
MIX={k:[k] for k in CHANNELS}
MIX.update(dual=['desklib','luca'],all=['desklib','luca','paired'],desklibWords=['desklib','paired'],
           lucaWords=['luca','paired'])
DEFAULT=['base-'+k for k in BASIC]
EXPERIMENTS=[a+'-'+b for b in MIX for a in ['scan','support']]
METHODS=DEFAULT+EXPERIMENTS
LOCAL=[m for m in METHODS if m.split('-')[1] in ('contrast','cross','paired')]
CODE=['research/v2/scan_eval.py','lib/budgets.json','lib/cross-reference.json']
BUDGETS=['p05','p01']
DEFAULTS=read(ROOT/'lib/budgets.json')
DEFAULTS['body']['cross']=read(ROOT/'lib/cross-reference.json')['bounds']['archive']
def sign():
    return {p.name:dh(p) for p in [INPUTS,WORDS,COST,SOURCE,SCORES,*[ROOT/n for n in CODE]]}
def summary(values):
    return [statistics.fmean(values),statistics.pstdev(values)]
def normalize(rows,ledger):
    sample={k:[] for k in CHANNELS}
    for r in rows:
        if r['group']!='derive' or r['kind']!='original' or r['view']!='neutral' or not r['primary']:continue
        for b in r['sliding']:
            v=ledger[b['slot']]
            if v['clipped']:continue
            for k,y in sample.items():y.append(v[k])
    return {k:summary(v) for k,v in sample.items()}
def smooth(blocks,values):
    out=[]
    for b,x in zip(blocks,values,strict=True):
        neighbors=[v for a,v in zip(blocks,values) if 30<=abs(b['first']-a['first'])<=60]
        out.append((2*x+max(neighbors))/3 if neighbors else x)
    return out
def hit(b,r):
    return sum(max(0,min(hi,b['first']+b['n'])-max(lo,b['first'])) for lo,hi in r['truth'])
def view(r,ledger,normal,methods):
    select={}
    for name in ('base','sliding'):
        blocks=[b for b in r[name] if not ledger[b['slot']]['clipped']]
        if not blocks or (name=='base' and max(b['n'] for b in blocks)<90):return None
        for key in (BASIC if name=='base' else MIX):
            keep=[b for b in blocks if key!='cross' or b['n']>=90]
            values=[ledger[b['slot']] for b in keep]
            if name=='base':
                raw=[v[key] for v in values]
                pairs=[('base-'+key,raw)]
            else:
                raw=[sum((v[k]-normal[k][0])/normal[k][1] for k in MIX[key])/len(MIX[key]) for v in values]
                pairs=[('scan-'+key,raw),('support-'+key,smooth(keep,raw))]
            for method,scores in pairs:
                if method not in methods:continue
                i=max(range(len(keep)),key=scores.__getitem__)
                b=keep[i]
                t=dict(value=scores[i],n=b['n'],overlap=hit(b,r),start=b['first'],windows=len(keep))
                if name=='base':
                    for p in BUDGETS:
                        t[p]=sum(z>DEFAULTS['body' if x['n']>=90 else 'short'][key][p] for z,x in zip(raw,keep))
                select[method]=t
    assert select.keys()==set(methods)
    return dict(scores=select,n=r['n'],truth=sum(b-a for a,b in r['truth']))
def sample(rows,ledger,norm,group,render='neutral',only=True,methods=METHODS):
    by=defaultdict(dict)
    for r in rows:
        if r['group']!=group or r['view']!=render or (only and not r['primary']):continue
        by[r['pair']][r['kind']]=r
    kept=[];bad=[]
    for pair,x in by.items():
        a,b=x['original'],x['mixed']
        assert a['article']==b['article'] and a['backend']==b['backend']
        pairviews=[view(z,ledger,norm,methods) for z in [a,b]]
        meta=dict(pair=pair,article=a['article'],cohort=a['cohort'],backend=a['backend'])
        if all(pairviews):
            kept.append(dict(**meta,control=pairviews[0],mixed=pairviews[1]))
        else:bad.append(meta)
    return kept,dict(seen=len(by),used=len(kept),missing=bad)
def diff_ci(v,w):
    return [float(v.mean()),*np.quantile(w@v/w.sum(axis=1),[.025,.975]).tolist()]
def weights(rows):
    ids,idx=np.unique([r['article'] for r in rows],return_inverse=True)
    g=np.random.default_rng(20261223)
    return g.multinomial(len(ids),[1/len(ids)]*len(ids),size=5000)[:,idx].astype(float)
def interval(est,resampled):
    return [float(est),*np.quantile(resampled,[.025,.975]).tolist()]
def measurements(rows,m,t,p):
    z=defaultdict(list)
    for r in rows:
        c,g=r['control'],r['mixed']
        h,s=c['scores'][m],g['scores'][m]
        g1=s['value']>t
        h1=h['value']>t
        for k,v in dict(a=h['value'],b=s['value'],fp=h1,tp=g1,hit=g1 and s['overlap']*2>=s['n'],
            rawHit=s['overlap']*2>=s['n'],trueWords=s['overlap']*g1,predicted=h['n']*h1+s['n']*g1,
            trueTotal=g['truth'],source=c['n'],aboveWords=h['n']*h1,
            defaults=h.get(p,0),anyDefault=h.get(p,0)>0,anyTP=s.get(p,0)>0,
            inputs=h['windows']+s['windows'],first=s['overlap']/s['n']).items():z[k].append(v)
    return {k:np.array(v,dtype=float) for k,v in z.items()}
def description(z,t,ws=None):
    v={k:float(x.sum()) for k,x in z.items()}
    n=len(z['hit']);x=v['trueWords'];y=v['predicted'];a=v['trueTotal']
    tol=z['b'][:,None]-z['a'][None,:]
    concordance=(tol>0)+.5*(tol==0)
    result=dict(threshold=t,n=n,positives=int(v['tp']),successful=int(v['hit']),originals=int(v['fp']),
       auc=float(concordance.mean()),precision=x/y if y else None,recall=x/a if a else None,
       f1=2*x/(a+y),correctWords=int(x),predicted=int(y),total=int(a),controlWords=int(v['source']),
       alertsPerThousand=1000*v['fp']/v['source'],falseWordsPerThousand=1000*v['aboveWords']/v['source'],
       firstMean=v['first']/n,firstMajority=int(v['rawHit']),inputs=int(v['inputs']))
    if ws is not None:
        result['intervals']={k:diff_ci(z[k],ws) for k in ['fp','tp','hit','rawHit','first']}
        result['intervals']['auc']=interval(result['auc'],np.sum((ws@concordance)*ws,axis=1)/ws.sum(axis=1)**2)
        result['intervals']['f1']=interval(result['f1'],2*(ws@z['trueWords'])/(ws@(z['predicted']+z['trueTotal'])))
        result['wilson']={k:rate(int(v[k]),n) for k in ['fp','tp','hit']}
    return result
def evaluate(rows,cuts,p,methods,ci=False):
    ws=weights(rows) if ci else None
    results={}
    for m in methods:
        t=cuts[m][p]
        z=measurements(rows,m,t,p)
        r=description(z,t,ws)
        if m in DEFAULT:r['standard']={k:int(z[k].sum()) for k in ['defaults','anyDefault','anyTP']}
        results[m]=r
    return results
def select(dev,methods):
    def priority(m):
        r=dev[m]
        return -r['successful'],-r['f1'],r['originals'],r['inputs'],m
    return min(methods,key=priority)
def choice(rows,ledger):
    norm=normalize(rows,ledger)
    cal,c=sample(rows,ledger,norm,'cal')
    dev,d=sample(rows,ledger,norm,'validation')
    cuts=thresholds([{m:r['control']['scores'][m]['value'] for m in METHODS} for r in cal],METHODS)
    for v in cuts.values():del v['centiles']
    detail=evaluate(dev,cuts,'p05',METHODS)
    compare={k:[select(detail,[t for t in group if t in enabled]) for group in (DEFAULT,EXPERIMENTS)]
        for k,enabled in [('primary',METHODS),('portable',LOCAL)]}
    fit={p:{m:sum(r['control']['scores'][m]['value']>cuts[m][p] for r in cal) for m in METHODS} for p in BUDGETS}
    return dict(version=sign(),cal=c,validation=d,normal=norm,thresholds=cuts,calibration=fit,results=detail,checks=compare)
def contrast(rows,cuts,p,methods):
    w=weights(rows)
    a,b=[measurements(rows,m,cuts[m][p],p) for m in methods]
    change={field:diff_ci(b[field]-a[field],w) for field in ('hit','tp','fp','first','rawHit')}
    def f(x):return 2*x['trueWords'].sum()/(x['predicted']+x['trueTotal']).sum()
    def fs(x):return 2*(w@x['trueWords'])/(w@(x['predicted']+x['trueTotal']))
    change['f1']=interval(f(b)-f(a),fs(b)-fs(a))
    change['pass']=change['hit'][1]>0 and change['fp'][0]<=0
    change['discordant']={k:[int(np.sum(a[k]>b[k])),int(np.sum(b[k]>a[k]))] for k in ['fp','tp','hit']}
    return change
def confirm(rows,ledger,plan):
    methods=list(dict.fromkeys(m for pair in plan['checks'].values() for m in pair))
    cuts=plan['thresholds']
    data={}
    for name,layout,only in [('main','neutral',True),('format','original',True),('all','neutral',False)]:
        group,meta=sample(rows,ledger,plan['normal'],'test',layout,only,methods)
        meta.update(articles=len(set(r['article'] for r in group)))
        out=data[name]=dict(meta=meta)
        for p in (BUDGETS if name=='main' else ['p05']):
            out[p]=dict(metrics=evaluate(group,cuts,p,methods,True),
              differences={k:contrast(group,cuts,p,v) for k,v in plan['checks'].items()})
        if name=='main':
            out['strata']={}
            for field in ['backend','cohort','mass','length']:
                def label(r):
                    if field=='mass':
                        prop=r['mixed']['truth']/r['mixed']['n']
                        return 'under1/3' if prop<1/3 else 'over2/3' if prop>2/3 else 'middle'
                    if field=='length':return 'long' if r['control']['n']>=600 else 'short'
                    return r[field]
                out['strata'][field]={k:evaluate([r for r in group if label(r)==k],cuts,'p05',methods)
                    for k in sorted(set(map(label,group)))}
            out['visits']=group
    return dict(plan=fingerprint(plan),checks=plan['checks'],views=data)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['choose','test']);p.add_argument('--check',action='store_true')
    v=p.parse_args()
    rows,ledger=cached()
    plan=choice(rows,ledger)
    save(PICK,plan,v.check or v.action=='test')
    print('Frozen',dh(PICK),plan['checks'],plan['cal']['used'],plan['validation']['used'])
    if v.action=='test':
        result=confirm(rows,ledger,plan)
        save(RESULT,result,v.check)
        print(dh(RESULT),result['views']['main']['p05']['differences'])
