"""Compare untouched subject groups. Changing a cutoff never changes the raw AUC."""
from pathlib import Path
from collections import defaultdict,Counter
import argparse
import numpy as np
from field_input import RECEIPT,BASE,TASKS,GROUPS,PARTS,dh,read,save,fingerprint
from field_run import cached,LEDGER,prompt
from instrument_eval import enough,settings,difference
from measure import ROOT,rate,auc,bootstrap
from postedit_eval import LEDGER as HUMAN

ENGINES=['rank','shift','combined','desklib','luca']
SCHEMES=['archive','physics','pool','field']
BUDGETS=['p05','p01']
MAIN='combined'
CALIBRATION=BASE/'calibration.json'
RETRIEVAL=BASE/'comparison.json'
def eligible(item):
    return 'skip' not in item and enough(item)

def thresholds(values):
    x=sorted(values,reverse=True)
    out={}
    for b,d in [('p05',20),('p01',100)]:
        rank=(len(x)+1)//d
        out[b]=x[rank-1] if rank else None
    return out

def archive():
    controls=read(ROOT/'lib'/'budgets.json')['abstract']
    controls.update(read(ROOT/'lib'/'abstract-language.json')['base'])
    med=settings()[0]['abstract']['methods']
    return {m:dict(archive={b:controls[m][b] for b in BUDGETS},physics=med[m]['physics']) for m in ENGINES}

def index(raw):
    by=defaultdict(dict)
    holders=read(RECEIPT)
    plan={r['paper']:r for r in holders['panel'] if not (r['prior'] or r['shared'])}
    for c in raw['rows']+raw['unavailable']:
        ident=c['paper']
        assert all(c[k]==plan[ident][k] for k in ('part','group')) and c['name'] not in by[ident]
        t=c['name']
        assert c['chosen']==(t=='original' or t[-1]==prompt(ident,t[:-1]))
        by[ident][t]=c
    assert set(by)==set(plan)
    groups=defaultdict(list)
    for ident,v in plan.items():
        fields=by[ident]
        expected={'original'} if v['part']=='cal' else {'original',*[t+p for t in TASKS for p in ('1','4')]}
        assert set(fields)==expected
        groups[v['group'],v['part']].append(fields)
    return groups

def calibrate(groups):
    base=archive()
    rows={g:[x['original'] for x in groups[g,'cal'] if eligible(x['original'])] for g in GROUPS}
    pool=[r for sub in rows.values() for r in sub]
    result=dict(ledger=dh(LEDGER),scheme='descending, one based floor((n+1)*alpha), strict >',groups={})
    for name,data in rows.items():
        rec=result['groups'][name]=dict(n=len(data),offered=len(groups[name,'cal']),pool=len(pool),
            parse=sum("skip" in x["original"] for x in groups[name,"cal"]),
            clipped=sum("skip" not in x["original"] and not enough(x["original"]) for x in groups[name,"cal"]),
            identity=fingerprint([v['hash'] for v in data]),methods={})
        for m in ENGINES:
            score=lambda seq:[v['values'][m] for v in seq]
            cfg=rec['methods'][m]=dict(**base[m],pool=thresholds(score(pool)),field=thresholds(score(data)))
            assert all(c is not None for t in cfg.values() for c in t.values()),'Too few calibration papers'
    return result

def counts(data,cut,words):
    status=data>cut
    n=int(status.sum())
    return dict(rate=rate(n,len(data)),perK=1000*n/int(words.sum()),
                coverage=int(words[status].sum())/int(words.sum()))

def gap(values,high,low):
    return difference((values>high).astype(int)-(values>low))

def singles(arms,cuts):
    sources=[r['original'] for r in arms]
    rows=[r for r in sources if eligible(r)]
    words=np.array([r['n'] for r in rows])
    result=dict(n=len(rows),offered=len(arms),words=int(words.sum()),
       parse=sum('skip' in r for r in sources),clipped=sum('skip' not in r and not enough(r) for r in sources),methods={})
    for m,configs in cuts.items():
        x=np.array([r['values'][m] for r in rows])
        stats=result['methods'][m]={}
        for b in BUDGETS:
            rec=stats[b]={k:counts(x,t[b],words) for k,t in configs.items()}
            rec['change']=gap(x,configs['field'][b],configs['physics'][b])
            rec['vsPool']=gap(x,configs['field'][b],configs['pool'][b])
    return result

def arms_for(rows,task,setting):
    for record in rows:
        orig=record['original']
        key=task+(prompt(orig['paper'],task) if setting in ('primary','noRepeat') else setting)
        yield orig,record[key]

def study_group(rows,task,setting,cuts):
    good=[];reasons=Counter()
    for h,a in arms_for(rows,task,setting):
        why=[]
        for origin,item in [('original',h),('variant',a)]:
            if 'skip' in item:why.append(origin+'/'+item['skip'])
            elif not enough(item):why.append(origin+'/clip')
        if setting=='noRepeat' and a.get('repeatedStart'):why.append('12-word opening')
        if why:reasons[' + '.join(why)]+=1
        else:good.append((h,a))
    n=len(good)
    assert len({h['paper'] for h,a in good})==n and n+sum(reasons.values())==len(rows)
    result=dict(offered=len(rows),n=n,skipped=dict(reasons),latexes=[sum(pair[i]['latex'] for pair in good) for i in (0,1)],
          identical=sum(a.get('identical',False) for h,a in good),repeated=sum(a.get('repeatedStart',False) for h,a in good),
          tail=sum(a['tail'] for h,a in good),identity=fingerprint([a['id'] for h,a in good]),methods={})
    if not good:return result
    left,right=np.array([[h['n'],a['n']] for h,a in good]).T
    result.update(originalWords=int(left.sum()),variantWords=int(right.sum()))
    for m,cfg in cuts.items():
        human,ai=np.array([[h['values'][m],a['values'][m]] for h,a in good]).T
        expanded=setting=='primary'
        rec=result['methods'][m]=dict(auc=bootstrap(human,ai,True,2000) if expanded else [auc(human,ai)],
                                      higher=rate(int((ai>human).sum()),n),ties=int((ai==human).sum()))
        for b in BUDGETS:
            stats=rec[b]={}
            for scheme,limits in cfg.items():
                t=limits[b]
                stats[scheme]=dict(original=counts(human,t,left),variant=counts(ai,t,right))
            if expanded:
                stats['change']=gap(ai,cfg['field'][b],cfg['physics'][b])
                stats['vsPool']=gap(ai,cfg['field'][b],cfg['pool'][b])
    return result

def decision(group,engine):
    later=group['later'];test=group['test']
    sufficient=group['n']>=800 and test['original']['n']>=800 and later['original']['n']>=300
    def rate_at(table,b):
        return table['original']['methods'][engine][b]['field']['rate'][2]
    budget=all(rate_at(table,'p05')<=.07 and rate_at(table,'p01')<=.03 for table in [test,later])
    def delta(part,t):
        return part['tasks'][t]['primary']['methods'][engine]['p05']['change']
    test_gain={k:delta(test,k) for k in TASKS}
    later_gain={k:delta(later,k) for k in TASKS}
    passed=[k for k,v in test_gain.items() if v['value']>=.10 and v['ci9833'][0]>0 and later_gain[k]['value']>0]
    route1=len(passed)>=2 and all(x['value']>=-.03 for x in test_gain.values())
    orig=test['original']['methods'][engine]['p05']['change']
    delta_time=later['original']['methods'][engine]['p05']['change']['value']
    route2=orig['value']<=-.03 and orig['ci9833'][1]<0 and delta_time<0 and all(
        x['value']>=-.08 for x in test_gain.values())
    return dict(engine=engine,data=sufficient,budget=budget,clearTaskGains=passed,
                gain=route1,reducedFalseAlarms=route2,enabled=sufficient and budget and (route1 or route2))

def transfer(cuts):
    # Known challenge. The edited abstracts are not calibration data.
    original=read(HUMAN)['primary']
    response=dict(papers=len(original),methods={})
    for m in ENGINES:
        response['methods'][m]={}
        for b in BUDGETS:
            stats=response['methods'][m][b]={}
            for scheme,c in cuts[m].items():
                stats[scheme]={}
                for a in ['Human','AI']:
                    stages=stats[scheme][a]={}
                    for phase in ('start','end'):
                        n=sum(x[a][phase][m]>c[b] for x in original)
                        stages[phase]=rate(n,len(original))
    return response

def evaluate(data,calibration):
    result=dict(calibration=dh(CALIBRATION),groups={},others=transfer(calibration['groups']['cs']['methods']))
    for name in GROUPS:
        cfg=calibration['groups'][name];cuts=cfg['methods']
        study=result['groups'][name]=dict(n=cfg['n'])
        for panel in ('test','later'):
            rows=data[name,panel]
            out=study[panel]=dict(original=singles(rows,cuts),tasks={})
            for task in TASKS:
                variants=['primary','1','4']
                if task=='complete':variants.append('noRepeat')
                out['tasks'][task]={k:study_group(rows,task,k,cuts) for k in variants}
        study['decision']=decision(study,MAIN)
    return result

def run(verify):
    groups=index(cached())
    cal=calibrate(groups)
    save(CALIBRATION,cal,verify)
    comp=evaluate(groups,cal)
    save(RETRIEVAL,comp,verify)
    for g,t in comp['groups'].items():print(g,t['decision'])
    print('Field comparison',dh(RETRIEVAL))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    run(p.parse_args().check)
