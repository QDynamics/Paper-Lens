"""Fixed tests on public post-editing of scientific abstracts by human participants."""
from pathlib import Path
import argparse,json,math
from collections import Counter,defaultdict
import numpy as np
from postedit_input import NAME,PANEL,STUDY,ARMS
from inspection_study import dh,read
from instrument_eval import settings,difference,CLASSIFIERS,OFFSETS,enough
from instrument_score import append_scores
from matched import save,fingerprint
from measure import load,rate,auc

LEDGER=STUDY/'selected.json'
ANALYSIS=STUDY/'results.json'
SEED=20261223
REPS=10000

def match(items):
    """Maximum bipartite matching. The only inputs are paper and editor keys, and a fixed order."""
    by=defaultdict(list)
    for r in items:by[r['article']].append(r)
    for rows in by.values():rows.sort(key=lambda x:x['order'])
    assigned={}
    def assign(paper,tried):
        for v in by[paper]:
            user=v['person']
            if user in tried:continue
            tried.add(user)
            if user not in assigned or assign(assigned[user]['article'],tried):
                assigned[user]=v
                return True
        return False
    for paper in sorted(by):assign(paper,set())
    result={row['article']:row for row in assigned.values()}
    assert len(assigned)==len(result)
    return result

def get_values(d):
    spec=read(PANEL)
    raw=read(d/NAME/'cases.json')
    assert fingerprint(raw)==spec['internal']
    docs=load(d/NAME/'windows.jsonl')
    assert len(docs)==spec['unique']
    for x,y in zip(raw['windows'],docs,strict=True):
        assert x['id']==y['id'] and x['hash']==x['id']
        x['text']=y['text']
    append_scores(d,NAME,raw['windows'])
    byid={}
    for r in raw['windows']:
        assert 'text' not in r
        for m in CLASSIFIERS:
            x=r[m]
            assert type(x['clipped']) is bool
            assert abs(x['margin']-max(b-a for a,b in zip(OFFSETS[m],x['raw'],strict=True)))<1e-8
            if not x['clipped']:r['values'][m]=x['margin']
        if not r['note']:del r['values']['note']
        assert all(math.isfinite(z) for z in r['values'].values())
        byid[r['id']]=r
    return raw,byid

def groups(raw,index):
    complete=[]
    rejected=Counter()
    assert len(set(v['order'] for v in raw['cases']))==len(raw['cases'])
    for row in raw['cases']:
        reason=[]
        for p in ('start','end'):
            if 'skip' in row[p]:
                reason.append(p+'/'+row[p]['skip'])
            else:
                b=index[row[p]['id']]
                if not enough(b):reason.append(p+'/clip')
        if row['article'] in raw['blocked']:reason.append('reused')
        if reason:
            rejected[row['arm']+'/'+'/'.join(reason)]+=1;continue
        full=dict(row)
        for p in ('start','end'):
            b=index[row[p]['id']]
            full[p]={'n':b['n'],**b['values']}
        complete.append(full)
    both=[];by={}
    eligible=[r for r in complete if r['status']=='changed']
    for arm in ARMS:
        both.append({r['article'] for r in eligible if r['arm']==arm})
    offered=set.intersection(*both)
    for arm in ARMS:
        by[arm]=match([v for v in eligible if v['arm']==arm and v['article'] in offered])
    chosen=sorted(set.intersection(*(set(records) for records in by.values())))
    selected=[{k:by[k][article] for k in ARMS} for article in chosen]
    assert len({v['person'] for pair in selected for v in pair.values()})==len(selected)*2
    assert all(v['article']==u for u,p in zip(chosen,selected) for v in p.values())
    assert len(complete)+sum(rejected.values())==len(raw['cases'])
    metadata=dict(offered=len(offered),selected=len(chosen),rejected=dict(rejected),
                  submitted=len(raw['cases']),complete=len(complete),changed=len(eligible),
                  rows=fingerprint([r['order'] for p in selected for r in p.values()]))
    # Do not publish the mapping to paper IDs, participants or sessions.
    public=[{k:{s:v[s] for s in ('start','end')} for k,v in pair.items()} for pair in selected]
    return metadata,public,complete

def describe(records,methods):
    """Repeated-session checks are descriptive and carry no independent-record intervals."""
    tables={}
    groups=[('all',lambda v:True),('same words',lambda v:v['status']!='changed'),
            ('modified',lambda v:v['status']=='changed'),('told',lambda v:v['disclosed']),
            ('not told',lambda v:not v['disclosed']),
            ('up to 10%',lambda v:0<v['distance']<=.10),('over 10%',lambda v:v['distance']>.10)]
    for label,choose in groups:
        selected=[r for r in records if choose(r)]
        tables[label]={}
        for arm in ARMS:
            items=[v for v in selected if v['arm']==arm]
            result=tables[label][arm]=dict(n=len(items),editors=len({v['person'] for v in items}),
                    papers=len({v['article'] for v in items}),data={})
            for m,opt in methods.items():
                used=[r for r in items if m in r['start'] and m in r['end']]
                stats=result['data'][m]=dict(n=len(used))
                for scheme,cuts in opt.items():
                    for b,t in cuts.items():
                        stats[scheme+'-'+b]=[sum(r[p][m]>t for r in used) for p in ('start','end')]
    return tables

def package(d,check):
    raw,index=get_values(d)
    meta,public,complete=groups(raw,index)
    config=settings()[0]['abstract']['methods']
    summary=describe(complete,config)
    save(LEDGER,dict(cohort=dh(PANEL),counts=meta,primary=public,descriptive=summary),check)
    print('Cohort',meta)

def intervals(a):
    return [float(a[0]),*np.quantile(a[1:],[.025,.975]).tolist()]

def batch_auc(h,g,draws):
    """Paired article bootstrap using the full concordance matrix, including ties."""
    comparison=(g[:,None]>h[None,:]).astype(float)+.5*(g[:,None]==h[None,:])
    n=len(h)
    values=(draws*(draws@comparison)).sum(axis=1)/(n*n)
    assert abs(auc(h,g)-values[0])<1e-10
    return values

def summarize(records,method,cfg):
    data=[p for p in records if all(method in side[time] for side in p.values() for time in ('start','end'))]
    n=len(data)
    if not n:return dict(n=0)
    X={k:np.array([[v[k]['start'][method],v[k]['end'][method]] for v in data]) for k in ARMS}
    sizes={k:np.array([[v[k]['start']['n'],v[k]['end']['n']] for v in data]).sum(axis=0).tolist() for k in ARMS}
    # The first row uses all articles once for the point estimate.
    draws=np.vstack([np.ones(n,dtype=np.int64),np.random.default_rng(SEED).multinomial(n,[1/n]*n,REPS)])
    before,after=[batch_auc(X['Human'][:,i],X['AI'][:,i],draws) for i in range(2)]
    z=dict(n=n,words=sizes,initial=intervals(before),submitted=intervals(after),delta=intervals(after-before),tests={})
    for scheme,cuts in cfg.items():
        for budget,t in cuts.items():
            record=z['tests'][scheme+'-'+budget]=dict(threshold=t)
            for arm,Y in X.items():
                a,b=(Y>t).T
                count=[int(a.sum()),int(b.sum())]
                record[arm]=dict(start=rate(count[0],n),end=rate(count[1],n),
                    perK=[1000*c/l for c,l in zip(count,sizes[arm])],
                    coverage=[sum(v[arm][tag]['n'] for v,hit in zip(data,status) if hit)/sizes[arm][j]
                              for j,(tag,status) in enumerate((('start',a),('end',b)))],
                    difference=difference(b.astype(int)-a),both=int((a&b).sum()),
                    neither=int((~a&~b).sum()))
    return z

def evaluate(check):
    z=read(LEDGER)
    assert z['cohort']==dh(PANEL)
    assert z['counts']['selected']==len(z['primary'])
    for pair in z['primary']:
        assert set(pair)==set(ARMS)
        for obj in pair.values():
            assert set(obj)=={'start','end'}
            for w in obj.values():
                assert all(math.isfinite(x) for x in w.values())
                assert 80<=w['n']<=360
                assert set(w)=={'rank','combined','shift','luca','desklib','n'}|({'note'} if 'note' in w else set())
    methods=settings()[0]['abstract']['methods']
    stats={k:summarize(z['primary'],k,c) for k,c in methods.items()}
    save(ANALYSIS,dict(data=dh(LEDGER),methods=stats),check)
    print('Post-edit',dh(ANALYSIS))
    for k,y in stats.items():print(k,y['n'],y.get('initial',[None])[0],y.get('submitted',[None])[0])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    if args.cache is not None:package(args.cache,args.check)
    elif not args.check:p.error('Specify the prepared cache or --check for an offline report')
    evaluate(args.check)
