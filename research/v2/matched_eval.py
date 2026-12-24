"""Paired decisions on 40 fixed public papers and synthetic drafts. No fitting."""
import collections,gzip,hashlib,json,math,sys
import numpy as np
from matched import fingerprint,save
from matched_score import SCORES,CLASSIFIERS
from matched_lock import lock,read,LOCK,ROLES
from measure import OUT,auc,rate

REPORT=OUT/'matched-evaluation.json'
REPS,SEED=5000,20261223
ORIGINS=('original','generated')
PATHS=('equal','app')
MODES=('base','phrase',*CLASSIFIERS)
BUDGETS=('p05','p01')
OFFSETS={'luca':[9.6875,9.25,9.544375000000002],'desklib':[0]}
def method(role,mode):
    if mode in CLASSIFIERS:return mode
    if mode=='base':return 'rank' if role=='abstract' else 'contrast'
    return 'combined' if role=='abstract' else 'edits'

def unpack():
    drafts=lock()
    body=json.loads(gzip.decompress(SCORES.read_bytes()))
    assert body['drafts']==read(LOCK)['sha256']
    cuts=body['bounds']
    for role in ROLES:
        assert set(cuts[role])=={method(role,m) for m in MODES}
        for e,t in cuts[role].items():
            assert t['p01']>=t['p05'] and t['n']>0
            for p in BUDGETS:assert t[p]==max(t[p+'Base'],t[p+'Role'])
    expected={(r,k,o) for r in ROLES for k in PATHS for o in ORIGINS}
    items={}
    for block,draft in zip(body['results'],drafts,strict=True):
        key=block['paper']
        assert key==draft['paper'] and key not in items
        cells={}
        for c in block['cells']:
            role,path,origin=k=c['target'],c['path'],c['origin']
            assert k in expected and k not in cells and key==c['paper']
            assert c['id']=='-'.join((key,role,origin,path))
            assert 'text' not in c and c['words']>=90
            if origin=='generated':assert c['source']==hashlib.sha256(draft[role].encode()).hexdigest()
            cells[k]=c
            raw=c['raw']={}
            if c['status']!='ok':continue
            assert path=='app' or c['n']==120
            assert len(c['hash'])==64 and c['words']>=c['n']
            for mode in MODES:
                if mode in CLASSIFIERS:
                    z=c[mode]
                    assert type(z['clipped']) is bool
                    assert math.isclose(max(a-b for a,b in zip(z['raw'],OFFSETS[mode],strict=True)),z['margin'],abs_tol=1e-9)
                    if z['clipped']:continue
                    value=z['margin']
                else:value=c[mode]
                if value is not None:
                    assert math.isfinite(value)
                    raw[mode]=value
        assert set(cells)==expected
        for role in ROLES:
            for origin in ORIGINS:
                a,b=[cells[role,k,origin] for k in PATHS]
                assert a['source']==b['source']
        items[key]=dict(shared=block['shared'],cells=cells)
    return cuts,items

def interval(x,draws):
    return [float(x),*np.quantile(draws,[.025,.975]).tolist()]

def performance(both,cuts,role):
    n=len(both)
    if not n:return {}
    # Draw one multinomial vector per paper bootstrap, pairing both labels and
    # all methods. AUC includes cross-paper comparisons with half credit for ties.
    w=np.random.default_rng(SEED).multinomial(n,np.full(n,1/n),size=REPS)/n
    scores={};decision={};aucs={};results={}
    length=sum(a['n'] for a,_ in both)
    for mode in MODES:
        h,g=np.array([[c['raw'][mode] for c in pair] for pair in both]).T
        name=method(role,mode)
        matrix=(g[:,None]>h[None,:])+0.5*(g[:,None]==h[None,:])
        assert abs(auc(h,g)-matrix.mean())<1e-10
        simulated=np.sum((w@matrix)*w,axis=1)
        row=results[name]={'auc':interval(matrix.mean(),simulated),'greater':rate((g>h).sum().item(),n)}
        aucs[mode]=(matrix.mean(),simulated)
        if mode!='base':
            val,draws=aucs['base']
            row['aucDifference']=interval(matrix.mean()-val,simulated-draws)
        for p in BUDGETS:
            cutoff=cuts[role][name][p]
            f,t=h>cutoff,g>cutoff
            delta=t.astype(int)-f.astype(int)
            decision[mode,p]=np.stack((f,t),axis=1)
            r=row[p]=dict(fpr=rate(int(f.sum()),n),tpr=rate(int(t.sum()),n),fpK=float(1000*f.sum()/length),
                          cutoff=cutoff,gap=interval(delta.mean(),w@delta),
                          onlyOriginal=int((f&~t).sum()),onlyGenerated=int((t&~f).sum()),both=int((t&f).sum()))
            if mode!='base':
                change=decision[mode,p].astype(int)-decision['base',p].astype(int)
                r.update(fprDifference=interval(change[:,0].mean(),w@change[:,0]),
                         tprDifference=interval(change[:,1].mean(),w@change[:,1]))
    errors={}
    for p in BUDGETS:
        v=np.stack([decision[m,p] for m in MODES])
        missed=~v[:,:,1].any(axis=0)
        flagged=v[:,:,0].any(axis=0)
        allflag=v[:,:,0].all(axis=0)
        ids=lambda mask:[a['paper'] for (a,_),k in zip(both,mask,strict=True) if k]
        errors[p]=dict(allMiss=rate(int(missed.sum()),n),anyFP=rate(int(flagged.sum()),n),
                       allFP=rate(int(allflag.sum()),n),missed=ids(missed),flagged=ids(flagged),unanimous=ids(allflag))
    return dict(methods=results,errors=errors)

def complete(cells,path,role):
    return all(len(cells[role,path,o]['raw'])==len(MODES) for o in ORIGINS)

def describe(items,path,cuts):
    summary={}
    for role in ROLES:
        cover={}
        for o in ORIGINS:
            group=[a['cells'][role,path,o] for a in items.values()]
            tokens=[c['words'] for c in group]
            r=cover[o]=dict(inputs=len(group),words=sum(tokens),median=float(np.median(tokens)),
                min=min(tokens),max=max(tokens),status=dict(collections.Counter(c['status'] for c in group)),
                firstLengths=dict(collections.Counter(str(c['n']) for c in group)),
                available={method(role,m):sum(m in c['raw'] for c in group) for m in MODES},
                clipped={m:sum(c.get(m,{}).get('clipped',False) for c in group) for m in CLASSIFIERS},
                alignedWords=sum(c['n'] for c in group if len(c['raw'])==4))
            if path=='app':
                r['product']={k:sum(c['lengths'][k] for c in group) for k in group[0]['lengths']}
                r['transferred']=sum(c.get('transferred',False) for c in group)
        records=[a['cells'] for a in items.values() if complete(a['cells'],path,role)]
        pairs=[[c[role,path,o] for o in ORIGINS] for c in records]
        eligible={method(role,m):sum(all(m in a['cells'][role,path,o]['raw'] for o in ORIGINS)
                    for a in items.values()) for m in MODES}
        summary[role]=dict(coverage=cover,paired=eligible,compared=len(pairs),skipped=len(items)-len(pairs),
                    **performance(pairs,cuts,role))
    joint={}
    for title,roles in [('body',ROLES[1:]),('three',ROLES)]:
        group=[a['cells'] for a in items.values() if all(complete(a['cells'],path,r) for r in roles)]
        counts={}
        for p in BUDGETS:
            decisions={}
            for m in MODES:
                col=[]
                for o in ORIGINS:
                    col.append([any(row[r,path,o]['raw'][m]>cuts[r][method(r,m)][p] for r in roles) for row in group])
                decisions[m]=dict(fpr=rate(sum(col[0]),len(group)),tpr=rate(sum(col[1]),len(group)))
            counts[p]=decisions
        joint[title]=dict(compared=len(group),skipped=len(items)-len(group),**counts)
    return dict(roles=summary,joint=joint)

def evaluate():
    cuts,items=unpack()
    flagged={k:[key for key,a in items.items() if any(a['shared'][r][k] for r in ROLES)]
             for k in ['prompt','target','sharedPromptOriginal']}
    any_overlap=set(flagged['prompt']+flagged['target'])
    conservative=any_overlap.union(flagged['sharedPromptOriginal'])
    results={}
    for group,excluded in [('all',set()),('noCopy',any_overlap),('strict',conservative)]:
        source={key:v for key,v in items.items() if key not in excluded}
        if group!='all' and not excluded:
            results[group]=results['all']
        else:results[group]=dict(n=len(source),**{k:describe(source,k,cuts) for k in PATHS})
    return dict(draws=REPS,seed=SEED,bounds=cuts,shared=flagged,**results)

if __name__=='__main__':
    result=evaluate()
    save(REPORT,result,'--cached' in sys.argv)
    for path in PATHS:
        for role,row in result['all'][path]['roles'].items():
            print(path,role,row['compared'],row['errors']['p05']['allMiss'][:2],
                  ' | '.join(f"{m} {v['p05']['fpr'][0]}->{v['p05']['tpr'][0]} AUC {v['auc'][0]:.3f}" for m,v in row['methods'].items()))
    print('Overlaps',result['shared'])
