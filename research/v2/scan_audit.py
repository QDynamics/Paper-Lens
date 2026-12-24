"""One fixed ablation. Compare once per historical paper, then once per three-paragraph excerpt."""
import argparse
from scan_transfer import BASE,cached,read,PICK,CLIP,LEDGER,META,records,save,dh,RESULT
from scan_eval import cached as source,thresholds,sample,evaluate,rate,BUDGETS,normalize
from measure import bootstrap
import numpy as np
OUT=BASE/'stress-outcomes.json'
def remove(rows,ledger):
    for old,new in zip(ledger,records(CLIP),strict=True):
        assert old['id']==new['id'] and old['hash']==new['hash']
        old['paired']=new['value']
    norm=normalize(rows,ledger)
    m='scan-paired'
    cal,meta=sample(rows,ledger,norm,'cal',methods=[m])
    test,selected=sample(rows,ledger,norm,'test',methods=[m])
    ref=thresholds([{m:v['control']['scores'][m]['value']} for v in cal],[m])
    del ref[m]['centiles']
    data={p:evaluate(test,ref,p,[m],True)[m] for p in BUDGETS}
    return dict(cal=meta['used'],sample=selected['used'],normal=norm['paired'],thresholds=ref[m],scores=data)
def describe(values,method,cut):
    usable=[r for r in values if r['k']]
    n=sum(r['n'] for r in usable)
    count=sum(r[method]['value']>cut for r in usable)
    return dict(total=len(values),available=len(usable),words=n,windows=sum(r['k'] for r in usable),
        threshold=cut,alerts=rate(count,len(usable)),perK=1000*count/n if n else None)
def mixed(rows,m,cut):
    controls={r['owner']:r for r in rows if r['kind']=='control'}
    mixed={r['owner']:r for r in rows if r['kind']=='mixed'}
    assert set(controls)==set(mixed)
    valid=sorted([k for k,r in controls.items() if r['k'] and mixed[k]['k']])
    n=len(valid)
    h=np.array([controls[k][m]['value'] for k in valid])
    g=np.array([mixed[k][m]['value'] for k in valid])
    w=np.array([mixed[k][m]['overlap'] for k in valid])
    found=g>cut
    correct=int(w[found].sum())
    expected=sum(mixed[k]['trueWords'] for k in valid)
    total=120*int((h>cut).sum()+found.sum())
    return dict(n=n,submitted=len(controls),same=sum(controls[k]['same'] for k in valid),
        originals=rate(int((h>cut).sum()),n),any=rate(int(found.sum()),n),
        hit=rate(int((found&(w>=60)).sum()),n),auc=bootstrap(h,g,True,n=5000),
        precision=correct/total if total else None,recall=correct/expected,f1=2*correct/(total+expected))
def audit(check):
    plan=read(PICK)
    rows=cached()
    ablated=remove(*source())
    jmlr={}
    for m,normal,cut in [('raw',plan['normal']['paired'],plan['thresholds']['scan-paired']),
                         ('drop',ablated['normal'],ablated['thresholds'])]:
        jmlr[m]={p:normal[0]+normal[1]*cut[p] for p in BUDGETS}
    cal=[r for r in rows if r['group']=='physics1' and r['k']]
    assert len(cal)>=100
    sets=['physics1','physics2','strict','unpaired']
    phy=thresholds([{k:r[k]['value'] for k in jmlr} for r in cal],jmlr)
    for v in phy.values():del v['centiles']
    results=dict(meta=dh(META),words=ablated,static=jmlr,physics=phy,originals={},changed={})
    for group in sets:
        sample=[r for r in rows if r['group']==group]
        results['originals'][group]={label:{m:{p:describe(sample,m,ref[m][p]) for p in BUDGETS} for m in jmlr}
            for label,ref in ([('excerpt',jmlr)] if group=='unpaired' else [('excerpt',jmlr),('physics',phy)])}
    for group in ['cs','introduction','figure']:
        sample=[r for r in rows if r['group']==group]
        results['changed'][group]={m:{p:mixed(sample,m,jmlr[m][p]) for p in BUDGETS} for m in jmlr}
    assert set(v['group'] for v in rows)==set(sets+list(results['changed']))
    save(OUT,results,check)
    print('Stress test',dh(OUT))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    audit(p.parse_args().check)
