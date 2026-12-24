"""Unseal the fixed pair comparison. Measure retention, localization and neighboring false marks."""
import argparse,math
from collections import Counter
import numpy as np
from fresh_eval import (read,save,dh,sha,eligible,readings,summary,develop,compare_set,lock,reconcile,
                         DEVELOP,FROZEN,REPORT,ARMS,BUDGETS,MODES,GroupIndex,interval)
def draws(d,index,owners):
    def totals(x):return index.w@index.totals(x)
    def area(h,g):
        win,neg=index.pair_matrix(owners,d[h],d[g])
        assert abs(win.sum()/len(d[h])**2-summary(d)['auc' if h=='rawH' else 'documentAUC'])<1e-12
        return np.sum((index.w@win)*index.w,axis=1)/((index.w@neg)*index.den)
    p=totals(d['tp']);q=totals(d['highlight']);r=totals(d['total'])
    return dict(auc=area('rawH','rawG'),documentAUC=area('maxH','maxG'),target=index.draws(d['hit']),
        passage=index.draws(d['alert']),fpr=index.draws(d['fp']),spill=index.draws(d['spill']),
        precision=np.divide(p,q,out=np.full_like(p,np.nan),where=q>0),recall=p/r,
        f1=2*p/(q+r),perK=1000*totals(d['extra'])/totals(d['original']),
        neighborsPerK=1000*(q-p)/totals(d['preserved']),top=index.draws(d['top']))
def primary(rows,ledger,dev,mode,budget):
    owners=[r['article'] for r in rows]
    assert len(set(owners))==len(rows)
    index=GroupIndex(owners)
    cuts=dev['thresholds']
    baseline,proposal=dev['strongest'],dev['candidate']
    measures={};sample={};details={}
    for m in [*ARMS,proposal]:
        d=readings(rows,ledger,mode,m,cuts[mode][m][budget],True)
        result=summary(d)
        if m in (baseline,proposal):
            z=draws(d,index,owners)
            result['ci']={k:interval(v) for k,v in z.items()}
            sample[m]=z
            details[m]=d
        measures[m]=result
    a,b=details[proposal],details[baseline]
    diff={k:interval(v-sample[baseline][k]) for k,v in sample[proposal].items()}
    change={k:index.change(a[k],b[k]) for k in ('hit','fp','alert','spill')}
    hits=[dict(article=r['article'],pair=r['pair'],reference=bool(c),proposed=bool(v),fp=bool(fp),original=bool(orig))
              for r,c,v,fp,orig in zip(rows,b['hit'],a['hit'],a['fp'],b['fp'],strict=True)]
    return dict(measures=measures,interval=diff,change=change,cases=hits)
def supplementary(rows,ledger,cuts,methods,allow=None):
    if not rows:return dict(n=0)
    panels=compare_set(rows,ledger,cuts,'raw','p05',methods)
    for m,x in panels.items():
        d=readings(rows,ledger,'raw',m,cuts['raw'][m]['p05'])
        idx=GroupIndex([r['article'] for r in rows],10000)
        x['papers']=idx.n
        x['paperFPR']=idx.describe(d['fp'])
        x['paperTarget']=idx.describe(d['hit'])
        x['anyFP']=float(np.count_nonzero(idx.totals(d['fp']))/idx.n)
        if allow:x['allPapersTarget']=int(d['hit'].sum())/allow
    return dict(n=len(rows),methods=panels)
def gate(data):
    g=read(FROZEN)['gate']
    x=data['primary']['raw']['p05']
    y=data['primary']['tidy']['p05']
    b=x['measures'][data['strongest']]
    z=x['measures'][data['candidate']]
    items=dict(size=data['count']['valid']>=g['size'],errors=z['fpr'][2]<=g['maxFalse'],
           relative=z['fpr'][2]-b['fpr'][2]<=g['allowance'],
           gain=x['change']['hit']['value']>=g['gain'],uncertainty=x['interval']['target'][0]>0,
           location=z['f1']>=b['f1'],tidy=y['change']['hit']['value']>0)
    return dict(items=items,cs=all(items.values()))
def assess(rows,ledger,dev):
    sample,allsets,natural,info=eligible(rows,ledger,'test')
    candidates=dev['candidate']
    output=dict(reference=dh(FROZEN),candidate=candidates,strongest=dev['strongest'],count=info,primary={})
    for mode in MODES:
        output['primary'][mode]={b:primary(sample,ledger,dev,mode,b) for b in BUDGETS}
    methods=[dev['strongest'],dev['candidate']]
    unfiltered,_,_,population=eligible(rows,ledger,'test',False)
    output['unfiltered']=population
    extra={}
    for name,subset in [('natural',natural),('all',allsets),('beforeOverlapScreen',unfiltered),
               ('identical',[r for r in allsets if r['same']]),
               ('figure',[r for r in sample if r['paragraphs'][1]['figure']]),
               ('short',[r for r in sample if r['paragraphs'][1]['n']<90]),
               ('long',[r for r in sample if r['paragraphs'][1]['n']>=90])]+[
               (key,[r for r in sample if r['venue']==key]) for key in ('ACL','NeurIPS','ICML')]:
        extra[name]=supplementary(subset,ledger,dev['thresholds'],methods,info['papers'] if name=='natural' else None)
    output['extra']=extra
    output['decision']=gate(output)
    return output
def main(verify):
    lock()
    rows,ledger=reconcile()
    dev=develop(rows,ledger)
    save(DEVELOP,dev,True)
    data=assess(rows,ledger,dev)
    save(REPORT,data,verify)
    print(data['count'],data['decision'],dh(REPORT))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    main(p.parse_args().check)
