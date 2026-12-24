"""Evaluate the earlier-draft mark, reverse, paired mark and proposed review order."""
import argparse
from collections import Counter
import numpy as np
from measure import auc
from paper_intervals import GroupIndex,interval
from intent_input import BASE,LOG,SETS,file,read,save,verify_groups,frozen,prepare,sha,digest
from pathlib import Path
METHODS=['cue','count','proposal','initial']
ARMS=['today','reverse','paired']
OUTPUT=BASE/'analysis.json'
def top(values,y):
    n=len(y)//5
    if n==0:return None
    line=sorted(values,reverse=True)[n-1]
    a=np.count_nonzero(values>line);b=np.count_nonzero(values==line)
    hits=float(y[values>line].sum()+y[values==line].sum()*(n-a)/b)
    return dict(n=n,minimum=float(line),tie=int(b),used=int(n-a),hits=hits,precision=hits/n,
                recall=hits/int(y.sum()) if y.sum()>0 else None)
def rank(rows):
    y=np.array([int(r['annotation']['content']) for r in rows])
    ids=[r['paper'] for r in rows]
    n=len(y)
    out=dict(n=n,papers=len(set(ids)),positive=int(y.sum()),negative=int(n-y.sum()))
    if min(out['positive'],out['negative'])<1:return out
    idx=GroupIndex(ids)
    # Weighted paper-pair AUC including articles with just one class.
    pos=idx.totals(y);neg=idx.totals(1-y)
    den=(idx.w@pos)*(idx.w@neg)
    h=np.flatnonzero(y==0);g=np.flatnonzero(y==1)
    out['methods']={};draws={}
    for m in METHODS:
        v=np.array([z['priorities'][m] for z in rows])
        delta=v[g,None]-v[None,h]
        mat=np.zeros((idx.n,idx.n))
        np.add.at(mat,(idx.ids[g,None],idx.ids[None,h]),(delta>0)+.5*(delta==0))
        val=auc(v[h].astype(float),v[g].astype(float))
        assert abs(mat.sum()/len(g)/len(h)-val)<1e-9
        num=((idx.w@mat)*idx.w).sum(axis=1)
        draws[m]=np.divide(num,den,out=np.full_like(den,np.nan),where=den>0)
        out['methods'][m]=dict(auc=val,ci=interval(draws[m]),top=top(v,y))
    out['difference']={m:dict(auc=out['methods']['proposal']['auc']-out['methods'][m]['auc'],
        ci=interval(draws['proposal']-draws[m])) for m in METHODS[:2]}
    return out
def location(rows):
    out=dict(n=len(rows),papers=len({r['paper'] for r in rows}),spans=sum(r['spans'] for r in rows),
             ambiguous=sum(r.get('ambiguous',False) for r in rows))
    if not rows:return out
    idx=GroupIndex([v['paper'] for v in rows])
    out['methods']={}
    for arm in ARMS:
        sides=out['methods'][arm]={}
        a=[]
        for r in rows:
            pts=[]
            for target,mark,n in zip(r['annotation']['labels'],r['marks'][arm],r['n'],strict=True):
                assert all(0<=i<n for i in target+mark)
                pts.append([len(set(mark)&set(target)),len(mark),len(target),n])
            a.append(pts)
        a=np.array(a)
        for key,z in [('old',a[:,0]),('now',a[:,1]),('both',a.sum(axis=1))]:
            tp,k,total,count=map(int,z.sum(axis=0))
            bootstrap=idx.w@np.stack([idx.totals(v) for v in z.T[:3]],axis=1)
            t,p,d=bootstrap.T
            def ratio(numer,denom):
                return interval(np.divide(numer,denom,out=np.full_like(denom,np.nan),where=denom>0))
            sides[key]=dict(words=count,hits=tp,reviewed=k,labeled=total,
                   precision=tp/k if k else None,recall=tp/total if total else None,
                   f1=2*tp/(k+total) if k+total else None,fpK=(k-tp)*1000/count,
                   ci=dict(precision=ratio(t,p),recall=ratio(t,d),f1=ratio(2*t,p+d)))
    return out
def gate(data):
    a=data['ranking']['all'];b=data['ranking']['application']
    yes=dict(sample=a['n']>=150 and a['papers']>=40 and min(a['positive'],a['negative'])>=35,
        vsCue=a['difference']['cue']['auc']>=.1,vsCount=a['difference']['count']['auc']>=.03,
        uncertainty=a['difference']['count']['ci'][0]>0,
        top=all(a['methods']['proposal']['top']['hits']>=a['methods'][m]['top']['hits'] for m in METHODS[:2]),
        matched=b['n']>=80 and b.get('difference',{}).get('count',{}).get('auc',-1)>=0)
    return dict(items=yes,enabled=all(yes.values()))
def assess(d):
    items=d['rows']
    labeled=[r for r in items if 'skip' not in r['annotation']]
    matched=[r for r in labeled if r['ok']]
    out=dict(n=len(items),papers=len({x['paper'] for x in items}),
        reason=Counter(x['annotation'].get('skip','kept') for x in items),
        layerCount=Counter(str(x['annotation']['layers']) for x in items),
        ranking={k:rank(z) for k,z in [('all',labeled),('application',matched)]},
        overlap={k:location(z) for k,z in [('all',labeled),('application',matched),
                 ('deletion',[r for r in labeled if r['annotation']['deletion']])]})
    return out
def run(check):
    save(LOG,frozen(),True)
    materials=[read(file(k)) for k in SETS]
    verify_groups(materials)
    results={k:assess(z) for k,z in zip(SETS,materials,strict=True)}
    results['inputs']={k:digest(file(k)) for k in SETS}
    results['decision']=gate(results['test'])
    save(OUTPUT,results,check)
    print(results['decision'],digest(OUTPUT))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--check',action='store_true')
    g.add_argument('--preview',type=Path)
    g.add_argument('--freeze',action='store_true')
    a=p.parse_args()
    if a.freeze:save(LOG,frozen(),False)
    elif a.preview:
        x=assess(prepare(a.preview,'train'))
        print(x['ranking'],x['reason'])
    else:run(a.check)
