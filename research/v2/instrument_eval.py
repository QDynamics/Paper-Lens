"""Prospective comparison for the additional instrument papers. Single, locked candidate."""
import argparse,collections,gzip,json,math
from pathlib import Path
from collections import Counter
import numpy as np
from instrument_lock import EXTRA,ROLES,read,lock,LOCK,validate_fixed,digest,save,fingerprint
from instrument_score import SCORES,CLASSIFIERS
from instrument_select import PANEL,INDEX,INTENT,TOPICS,table
from matched_eval import OFFSETS
from measure import load,rate,auc,bootstrap,ROOT,OUT

REPORT=EXTRA/'analysis.json'
COST=EXTRA/'timing.json'
BUDGETS=('p05','p01')
SEED=20261223
SUSPECT=(5,16,25,34)
REPS=10000
def read_scores():
    writing=lock()
    articles=[r['paper'] for r in writing]
    who={r['paper']:r for r in writing}
    body=json.loads(gzip.decompress(SCORES.read_bytes()))
    assert read(LOCK)['sha256']==body['drafts']
    for r in body['records']+body['controls']:
        assert 'text' not in r
        for k in CLASSIFIERS:
            m=r[k]
            assert abs(m['margin']-max(y-x for x,y in zip(OFFSETS[k],m['raw'],strict=True)))<1e-8
            assert type(m['clipped']) is bool
            if not m['clipped']:r['values'][k]=m['margin']
        if r.get('arm')=='generated':assert r['source']==digest(who[r['paper']][r['role']].encode())
        assert all(math.isfinite(v) for v in r['values'].values())
    assert len(articles)*12==len(body['records'])+len(body['unavailable'])
    assert set(articles)==set(body['shared'])
    return body,who

def settings():
    result=validate_fixed()['calibration']
    controls=read(EXTRA/'control-scores.json')
    for role,row in result.items():
        early=controls[role]['early']
        assert row['n']==len(early) and row['holdout']==len(controls[role]['later'])
        for m,opt in row['methods'].items():
            x=sorted([a['values'][m] for a in early],reverse=True)
            for b,f in [('p05',20),('p01',100)]:
                assert opt['common'][b]==x[len(x)//f]
                if m=='note':assert not opt['physics']
                else:assert opt['physics'][b] is not None
    archive=read(ROOT/'lib/budgets.json')['short']
    guard=read(ROOT/'lib/physics-guard.json')
    for k in ROLES[1:]:
        short=k+'60';limits={}
        for m in ('contrast',*CLASSIFIERS):
            limits[m]=dict(physics={p:max(archive[m][p],guard[short][m][p]) for p in BUDGETS})
        result[short]=dict(methods=limits)
    return result,controls

def classify(x,t):
    flags=x>t
    return rate(int(flags.sum()),len(flags))
def rawcounts(z):
    n=len(z)
    return dict(total=n,words=sum(r['n'] for r in z),clips={k:sum(r[k]['clipped'] for r in z) for k in CLASSIFIERS})
def enough(r):
    return not any(r[k]['clipped'] for k in CLASSIFIERS)
def control(x,methods):
    words=sum(r['n'] for r in x)
    out=dict(n=len(x),words=words,unique=len({r['paper'] for r in x}),ids=fingerprint([r['hash'] for r in x]),methods={})
    assert out['n']==out['unique']
    for m,cuts in methods.items():
        data=np.array([r['values'][m] for r in x])
        info=out['methods'][m]={}
        for scheme,t in cuts.items():
            for p,c in t.items():
                v=classify(data,c)
                info[scheme+'-'+p]=dict(fpr=v,fpK=1000*v[0]/words if words else None)
    return out

def publication(score,byid,config,excluded):
    index=table(INDEX)
    known={r['paper'] for r in index if r['status']=='ok'}
    assert known==set(byid)
    allrows=score['controls']
    assert all(r['part']==byid[r['paper']]['part'] for r in allrows)
    report=dict(frame=dict(all=len(index),selected=len(excluded),reused=sum(r['reused'] for r in byid.values()),
                          status=dict(Counter(r['status'] for r in index)),selection=dict(Counter(r['status'] for r in byid.values()))),
                available=len(known),raw=rawcounts(allrows),groups={})
    for tag in [*ROLES,'introduction60','figure60','caption']:
        role=tag.removesuffix('60')
        n=60 if tag.endswith('60') else 0 if tag in ('abstract','caption') else 120
        subset=[r for r in allrows if r['role']==role and r['size']==n]
        if role=='caption':
            report['caption']=rawcounts(subset);continue
        target=[r for r in subset if role!='abstract' or 80<=r['n']<=360]
        assert len({r['paper'] for r in target})==len(target)
        common=[r for r in target if enough(r)]
        screened=[r for r in common if r['paper'] not in excluded and not byid[r['paper']]['reused']]
        cells=report['groups'][tag]=dict(all=rawcounts(subset),withinLength=rawcounts(target),
             common=len(common),excludedOverlap=len(common)-len(screened),complete=control(common,config[tag]['methods']),
             independent=control(screened,config[tag]['methods']),
             missing=len(known)-len(subset),outsideLength=len(subset)-len(target),clipped=len(target)-len(common))
        for part in TOPICS:
            cells[part]=control([r for r in screened if r['part']==part],config[tag]['methods'])
        # The full group can include short, truncated or overlapping inputs.
        cells['independent']['perKDenominator']='Only the selected nonoverlapping windows of this length'
    return report

def difference(a):
    """Paired paper bootstrap of the recall change, not independent binomials."""
    n=len(a)
    prop=np.bincount(a+1,minlength=3)/n
    w=np.random.default_rng(SEED).multinomial(n,prop,REPS)
    q=np.quantile((w[:,2]-w[:,0])/n,[.025,.975,.025/3,1-.025/3])
    return dict(value=float(a.mean()),lost=int((a<0).sum()),gained=int((a>0).sum()),ci95=q[:2].tolist(),ci9833=q[2:].tolist())

def cohort(pairs,role,methods,expanded=False):
    n=len(pairs)
    out=dict(n=n,methods={},ids=fingerprint([o['paper'] for o,g in pairs]))
    if not n:return out
    base='rank' if role=='abstract' else 'contrast'
    words=sum(o['n'] for o,g in pairs)
    default={}
    for e in [base,*[m for m in methods if m!=base]]:
        if not all(e in r['values'] for pair in pairs for r in pair):continue
        a,b=np.array([[r['values'][e] for r in pair] for pair in pairs]).T
        stats=out['methods'][e]=dict(auc=bootstrap(a,b,True,2000) if expanded else [auc(a,b)],
                                  greater=rate(int((b>a).sum()),n),ties=int((a==b).sum()))
        for scheme,cuts in methods[e].items():
            for p,t in cuts.items():
                key=scheme+'-'+p
                f,g=a>t,b>t
                if e==base:default[key]=g
                entry=stats[key]=dict(cut=t,fpr=rate(int(f.sum()),n),tpr=rate(int(g.sum()),n),fpK=1000*int(f.sum())/words,
                       originalOnly=int((f&~g).sum()),draftOnly=int((g&~f).sum()),both=int((f&g).sum()))
                if expanded and e!=base:entry['difference']=difference(g.astype(int)-default[key])
    return out

def matched(score,who,role,path,byid,cfg,overlap):
    ids=list(who)
    rows={(v['paper'],v['arm']):v for v in score['records'] if v['role']==role and v['path']==path}
    missing={(v['paper'],v['origin']):v['status'] for v in score['unavailable'] if v['target']==role and v['path']==path}
    assert len(rows)+len(missing)==len(ids)*2
    reasons=Counter();pairs=[];cases=[]
    main=path==('app' if role=='abstract' else 'equal')
    methods=cfg[role]['methods']
    for p in ids:
        why=[]
        for arm in ('original','generated'):
            c=rows.get((p,arm))
            if c is None:why.append(arm+' '+missing[(p,arm)])
            elif not enough(c):why.extend(arm+' clipped '+k for k in CLASSIFIERS if c[k]['clipped'])
        if why:reasons.update(why);continue
        h,g=[rows[p,arm] for arm in ('original','generated')]
        if path=='equal':assert h['n']==g['n']==120
        pairs.append((h,g))
        if main:
            flags={m:[int(x['values'][m]>cuts['common']['p05']) for x in (h,g)] for m,cuts in methods.items()}
            cases.append(dict(number=who[p]['number'],paper=p,part=byid[p]['part'],intent=who[p]['intent'],
                    overlap=p in overlap,lengths=[h['n'],g['n']],decisions=flags))
    report=dict(possible=len(ids),unavailable=len(ids)-len(pairs),reasons=dict(reasons),
                assessed=cohort(pairs,role,methods,True))
    if not main:return report
    report['cases']=cases
    for key in [*TOPICS,*INTENT,'noOverlap','noSourceIssue','bothExclusions']:
        def condition(p):
            if key=='noOverlap':return p not in overlap
            if key=='noSourceIssue':return who[p]['number'] not in SUSPECT
            if key=='bothExclusions':return p not in overlap and who[p]['number'] not in SUSPECT
            return key in [byid[p]['part'],who[p]['intent']]
        report[key]=cohort([(h,g) for h,g in pairs if condition(h['paper'])],role,methods)
    return report
def gate(row,later,new):
    sub=row['assessed']
    if not sub['n']:return dict(ready=False,reasons=['missing'])
    result=sub['methods']['note']['common-p05']
    p=result['difference']
    c=later['methods']['note']['common-p05']['fpr']
    a=new['independent']['methods']['note']['common-p05']['fpr']
    per={k:row[k]['methods']['note']['common-p05']['tpr'][0] if row[k]['n'] else 0 for k in INTENT}
    rules=dict(n=sub['n']>=45,drafts=result['tpr'][2]>=.2,gain=p['value']>=.10,
               lower=p['ci9833'][0]>0,each=min(per.values())>=3,original=result['fpr'][2]<=.07,
               later=bool(c and c[2]<=.075),controls=bool(a and a[1]>=500),
               additional=bool(a and a[2]<=.07),upper=bool(a and a[4]<=.095))
    return dict(ready=all(rules.values()),criteria=rules,drafts=per,reasons=[k for k,v in rules.items() if not v])
def stats():
    score,who=read_scores()
    cfg,raw=settings()
    fixed=read(PANEL)
    byid={r['paper']:r for r in fixed['items']}
    extra=publication(score,byid,cfg,set(fixed['picked']))
    overlap={key:[p for p,z in score['shared'].items() if any(s[key] for s in z.values())]
              for key in ['prompt','target','sharedPromptOriginal']}
    removed=set(overlap['prompt'])|set(overlap['target'])
    check={};results={};ref={}
    for role in ROLES:
        methods=cfg[role]['methods']
        ref[role]={k:control(v,methods) for k,v in raw[role].items()}
        result=results[role]={}
        for path in ('equal','app'):
            result[path]=matched(score,who,role,path,byid,cfg,removed)
        main=result['app' if role=='abstract' else 'equal']
        check[role]=gate(main,ref[role]['later'],extra['groups'][role])
        print(role,check[role]['ready'],check[role]['reasons'])
        for k,stats in main['assessed']['methods'].items():
            x=stats['common-p05']
            print(' ',k,'AUC',round(stats['auc'][0],3),'F/T',x['fpr'][0],x['tpr'][:2],
                  'later',ref[role]['later']['methods'][k]['common-p05']['fpr'][:2],
                  'extra',extra['groups'][role]['independent']['methods'][k]['common-p05']['fpr'][:2])
    return dict(extra=extra,comparisons=results,controls=ref,gate=check,seed=SEED,resamples=REPS,
                shared=overlap,suspects=list(SUSPECT),scores=digest(SCORES.read_bytes()))
def timing(d):
    records={}
    for sub in ('instrument-study','measurement'):
        for k in CLASSIFIERS:
            folder=d/sub
            m=read(folder/(k+'-component.json'))
            z=load(folder/(k+'.jsonl'))
            times=[r['ms'] for r in z]
            records['/'.join([sub,k])]=dict(**m,count=len(z),setupSeconds=z[0]['setup'],batch=192,
                  scoreSeconds=sum(times)/1000,perInputMs=sum(times)/len(times),
                  clipped=sum(r['clipped'] for r in z),ids=fingerprint([[r['id'],r['hash']] for r in z]))
    save(COST,records,False)
def verify_timing():
    score=json.loads(gzip.decompress(SCORES.read_bytes()))
    docs=read(COST)
    for name,r in docs.items():
        sub,k=name.split('/')
        z=score['controls' if sub=='measurement' else 'records']
        assert r['ids']==fingerprint([[v['id'],v['hash']] for v in z])
        assert r['component']==k and r['clipped']==sum(v[k]['clipped'] for v in z) and r['count']==len(z)
        assert r['setupSeconds']>0 and r['perInputMs']>0 and abs(r['scoreSeconds']-r['count']*r['perInputMs']/1000)<1e-8

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cached',action='store_true')
    p.add_argument('--timing',type=Path)
    args=p.parse_args()
    if args.timing:
        if args.cached:p.error('Record timings separately from cached verification')
        timing(args.timing)
    verify_timing()
    save(REPORT,stats(),args.cached)
