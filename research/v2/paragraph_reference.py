"""Package fixed score references. Audit how many decisions change with boundaries or a new cutoff."""
import argparse
from paragraph_eval import (PRIMARY,ARMS,PAIRED,BUDGETS,cached,expand,selection,
                            CUTS,TABLE,BASE,ROOT,read,reference,save,dh,gate)

CLIENT=ROOT/'lib'/'references'/'paragraphs.json'
SPLIT=BASE/'boundaries.json'
def decompose(rows,ref,b):
    full=ref['full']['cuts'][b]
    peak=ref['peak']['cuts'][b]
    v=[x['views'][PRIMARY] for x in rows]
    a=sum(x['peak']>peak for x in v)
    c=sum(x['full']>full for x in v)
    # Counterfactual steps, not proposed operating points.
    d=sum(x['peak']>full for x in v)
    e=sum(x['full']>peak for x in v)
    same=[r for r in rows if len(r['slots'])==2 and r['slots'][0]['index']==r['slots'][1]['index']]
    assert all(x['views'][PRIMARY]['peak']==x['views'][PRIMARY]['full'] for x in same)
    return dict(n=len(v),peak=a,full=c,peakAtFull=d,fullAtPeak=e,sameInput=len(same),
                gained=sum(x['peak']<=peak and x['full']>full for x in v),
                lost=sum(x['peak']>peak and x['full']<=full for x in v))

def run(check):
    table,ref=read(TABLE),read(CUTS)
    assert table['reference']==dh(CUTS) and table['decision']==gate(table,ref)
    rows,scores=cached()
    by,_=expand(rows,scores)
    cal=[x for x in rows if x['part']=='cal']
    assert reference(cal)==ref
    vs=ref['methods'][PRIMARY]
    refs={k:dict(cuts=vs[k]['cuts'],ordered=sorted(x['views'][PRIMARY][k] for x in cal if 'skip' not in x)) for k in ARMS}
    history={'original':table['original'],'source':table['tests']['source'],
             'rewritten':table['tests']['direct_rewrite'],'notes':table['tests']['notes'],
             'bothSplit':table['bySourceTask']['bothSplit']}
    def info(y,b):
        d=y['methods'][PRIMARY][b]
        return {**{k:d[k]['rate'][:2] for k in ARMS},'difference':d['change']['value'],'interval':d['change']['ci']}
    result=dict(study='SciDet-Bench',engine=PRIMARY,enabled=table['decision']['enabled'],n=ref['n'],
                papers=ref['papers'],reference=dh(CUTS),readings=refs,
                tests={b:{k:info(y,b) for k,y in history.items()} for b in BUDGETS})
    save(CLIENT,result,check)
    original=[x for x in rows if x['part']=='test' and x['arm']=='h' and not x.get('skip')]
    variants=selection([x for x in rows if x['arm']=='a' and x['task'] in PAIRED],by)[0]
    out={}
    for k,group in [('original',original),('source',variants)]:
        for name,s in [('all',group),('single',[x for x in group if not x['split']]),
                       ('multiple',[x for x in group if x['split']]),
                       ('identical',[x for x in group if len(x['slots'])==2 and x['slots'][0]['index']==x['slots'][1]['index']])]:
            cell=out[k+'/'+name]={b:decompose(s,vs,b) for b in BUDGETS}
            if name=='all':
                for b,d in cell.items():
                    for arm in ARMS:assert [d[arm],d['n']]==result['tests'][b][k][arm]
    save(SPLIT,out,check)
    print('Paragraphs',dh(CLIENT),dh(SPLIT),out['source/identical']['p05'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    run(p.parse_args().check)
