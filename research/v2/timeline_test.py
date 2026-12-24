"""Open the untouched splits only under a frozen command, denominator, and score lock."""
from timeline_eval import (argparse,Counter,np,GroupIndex,auc,rate,interval,cached,lock,read,dh,save,select,develop,
    DEV,OUTPUT,LOCK,END,METHODS,BUDGETS,LEVELS,score,application,arrays,strata,metrics)
def base(m):return m[2:] if m.startswith('d-') else 'final'
def views(dev):
    m=dev['chosen']
    return list(dict.fromkeys([dev['existing'],dev['external'],'amount',base(m),m]))
def comparison(dev,rows):
    ids=[r['paper'] for r in rows]
    idx=GroupIndex(ids)
    candidates=views(dev)
    levels=strata(rows)
    z=dict(n=len(ids),arms={},change={},severity=[])
    for i,(x,y,n) in enumerate(levels[0]):
        z['severity'].append(dict(low=LEVELS[i],high=LEVELS[i+1],human=int(x.sum()),polish=int(y.sum()),common=n))
    output={}
    rates={b:{} for b in BUDGETS}
    cases=[dict(paper=r['paper'],role=r['role'],sharedWriter=r['seenWriter'],edits=[r['changes'][k]['amount'] for k in
        ('original',application(r,'polish'))],status={}) for r in rows]
    for m in METHODS:
        values={b:metrics(rows,dev['cuts'][m][b],m,levels=levels) for b in BUDGETS}
        h,g=arrays(rows,m)
        if m in candidates:
            draws=[]
            result=idx.compare(ids,h,g,draws)
            assert result['value']==values['p05']['auc']
            output[m]=draws[0]
            for b in BUDGETS:
                values[b]['aucCI']=result['ci']
                u=dev['cuts'][m][b]
                rates[b][m]=dict(tp=g>u,fp=h>u)
            for v,old,new in zip(cases,h,g,strict=True):
                v['status'][m]=[bool(old>dev['cuts'][m]['p05']),bool(new>dev['cuts'][m]['p05'])]
        z['arms'][m]=values
    best=dev['chosen']
    for b in BUDGETS:
        z['change'][b]={}
        for m in candidates:
            if m==best:continue
            change={k:idx.change(rates[b][best][k],rates[b][m][k]) for k in ('tp','fp')}
            change['auc']=dict(value=z['arms'][best][b]['auc']-z['arms'][m][b]['auc'],ci=interval(output[best]-output[m]))
            z['change'][b][m]=change
    z['cases']=cases
    return z
def subgroup(dev,rows,k='polish',alternate=False,direct=False):
    info=dict(n=len(rows))
    if rows:
        info['methods']={m:metrics(rows,dev['cuts'][m]['p05'],m,k,alternate,direct)
             for m in views(dev)}
    return info
def gate(result):
    p=read(LOCK)['plan'];m=result['chosen'];baseline=result['existing']
    sample=result['primary']
    arms=sample['arms']
    scores=arms[m]['p05'];diff=sample['change']['p05'][baseline]
    fp=scores['human'][2]
    secondary=result['sensitivity']['alternateBoth']
    samePrompt=secondary.get('methods')
    checks=dict(sample=sample['n']>=p['minN'],quantum=result['sensitivity']['bothQuantum']['n']>=p['quantum'],
        limit=fp<=p['fp'],difference=diff['fp']['value']<=p['deltaFP'],gain=diff['tp']['value']>=p['gain'],
        interval=diff['tp']['ci'][0]>0,otherPrompt=bool(samePrompt and samePrompt[m]['polish'][2]>samePrompt[baseline]['polish'][2]),
        adjusted=scores.get('adjusted',{}).get('auc',0)>arms['amount']['p05'].get('adjusted',{}).get('auc',1))
    against=sample['change']['p05'][base(m)]['tp']
    return dict(criteria=checks,passed=all(checks.values()),versionGain=against['value']>0,
                versionIntervalPositive=against['ci'][0]>0)
def evaluate(rows,dev):
    selected,info=select(rows,'test')
    print('Published test denominator',info,flush=True)
    test_ids={v['paper'] for v in selected}
    assert not test_ids & {r['paper'] for r in rows if r['split']!='test'}
    z=dict(reference=dh(LOCK),existing=dev['existing'],chosen=dev['chosen'],external=dev['external'],self=base(dev['chosen']),
        sample=info,primary=comparison(dev,selected))
    items={}
    items['direct']=subgroup(dev,selected,direct=True)
    for role in ('other','quantum','cross','bothQuantum','separate','shared','small','substantial','plain'):
        def keep(r):
            if role=='bothQuantum':return r['role'] in ('quantum','cross')
            if role=='separate':return not r['seenWriter']
            if role=='shared':return r['seenWriter']
            if role=='small':return r['changes']['original']['amount']<.10
            if role=='substantial':return r['changes']['original']['amount']>=.10
            if role=='plain':return not any(r['fields'][m]['latex'] for m in ['initial','original',application(r,'polish')])
            return r['role']==role
        subset=[r for r in selected if keep(r)]
        items[role]=subgroup(dev,subset)
    for name in ('alternate','write','complete'):
        k='polish' if name=='alternate' else name
        subset,d=select(rows,'test',k,name=='alternate')
        items[name]=dict(population=d,**subgroup(dev,subset,k,name=='alternate'))
        if name=='alternate':
            both=[r for r in subset if r['paper'] in test_ids]
            items['alternateBoth']=subgroup(dev,both,k,True)
            items['originalBoth']=subgroup(dev,both,k)
    z['sensitivity']=items
    z['decision']=gate(z)
    return z
def main(check):
    lock()
    rows=cached()
    dev=develop(rows)
    save(DEV,dev,True)
    result=evaluate(rows,dev)
    save(OUTPUT,result,check)
    print('Timeline decision',result['decision'],dh(OUTPUT))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    main(p.parse_args().check)
