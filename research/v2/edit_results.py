"""Locked local revision study. Keep source, localization, and language objectives separate."""
import argparse, gzip, json, math
from collections import Counter, defaultdict
import numpy as np
from conditions_sources import DIR
from edit_trial import SPEC, SCORE, SEAL, SPEED, PANEL, ROLES, TASKS, seal, read, dh, save
from instrument_eval import settings, cohort, difference, enough, OFFSETS, CLASSIFIERS
from revision_history import ENGINES, BUDGET, load_history
from measure import rate, auc, bootstrap

OUTPUT = DIR/'edits-analysis.json'
DRAW = 10000
SEED = 20261223

def ratio(n,d):
    return n/d if d else None

def metric(numbers):
    gold, marked, tp, total = map(int,numbers)
    assert 0 <= tp <= min(gold, marked) and max(gold,marked) <= total
    assert marked - tp <= total - gold
    return dict(gold=gold,marked=marked,hit=tp,total=total,fp=marked-tp,
                precision=ratio(tp,marked),recall=ratio(tp,gold),f1=ratio(2*tp,gold+marked),
                spill=ratio(marked-tp,total-gold),fpK=ratio(1000*(marked-tp),total-gold))

def compare_regions(data):
    """Cluster word counts before drawing, so a paper is always resampled as a whole."""
    a = data.sum(axis=0)
    base,new = [metric(row) for row in a]
    assert (data[:,0,0] == data[:,1,0]).all() and (data[:,0,3] == data[:,1,3]).all()
    n=len(data)
    counts=np.random.default_rng(SEED).multinomial(n,[1/n]*n,DRAW)
    boot=(counts@data.reshape(n,-1)).reshape(DRAW,2,4)
    denom=boot[:,:,0]+boot[:,:,1]
    valid=(denom>0).all(axis=1)
    f=2*boot[valid,:,2]/denom[valid]
    ci=np.quantile(f[:,1]-f[:,0],[.025,.975]).tolist() if len(f) else None
    return dict(word=base,sentence=new,delta=new['f1']-base['f1'] if a[:,0].all() else None,
                ci=ci,valid=int(valid.sum()))

def scope(rows):
    result={}
    cases=defaultdict(list)
    for r in rows:cases[r['paper']].append(r['readings'])
    for label in ('operation','added','ties'):
        matrix=np.stack([np.array([[c['measures'][label][k] for k in ('word','sentence')]
                             for c in group],dtype=np.int64).sum(axis=0) for group in cases.values()])
        result[label]=compare_regions(matrix)
    items=[r['readings'] for r in rows]
    result.update(n=len(items),papers=len(cases),old=sum(v['oldWords'] for v in items),
                length=sum(v['spanWords'] for v in items),kept=sum(v['retained'] for v in items),
                ambiguous=sum(v['differentTies'] for v in items),unaligned=sum(bool(v['unmatched']) for v in items),
                aligned=sum(v['alignedAsOne'] for v in items),partial=sum(bool(v['matched']) for v in items),
                wholeCoverage=sum(v['measures']['operation']['sentence'][0]==v['measures']['operation']['sentence'][2] for v in items),
                newCoverage=sum(v['measures']['operation']['word'][2]>0 for v in items),
                noAdditions=sum(v['spanWords']==v['retained'] for v in items))
    return result

def select(edits):
    yield 'all',edits
    for task in TASKS:yield task,[v for v in edits if v['op']==task]
    for role in ROLES:
        part=[v for v in edits if v['role']==role]
        yield role,part
        for task in TASKS:yield role+'/'+task,[v for v in part if v['op']==task]

def localization(edits,spec):
    rows={k:scope(v) for k,v in select(edits)}
    primary=rows['all']['operation']
    gates=dict(delta=primary['delta']>=spec['delta'],positive=primary['ci'][0]>spec['lower'],
               perRole=all(rows[role]['operation']['delta']>=-spec['roleLoss'] for role in ROLES),
               spill=primary['sentence']['spill']<=spec['spill'])
    speeds=np.array(read(SPEED)['elapsedMs'])
    assert speeds.shape==(len(edits),2) and (speeds>=0).all()
    return dict(cells=rows,gates=gates,enabled=all(gates.values()),
                msMedianP95Max=np.quantile(speeds,[.5,.95,1],axis=0).T.tolist())

def app(pairs):
    """Default application on the original section/paragraph, including its other windows."""
    x=[u['app'] for u,v,r in pairs]; y=[v['app'] for u,v,r in pairs]
    def frame(data):
        return dict(words=sum(k['words'] for k in data),analyzed=sum(k['analyzed'] for k in data),
            windows=sum(k['windows'] for k in data),first=dict(Counter(k['firstRole'] for k in data)))
    result=dict(n=len(x),original=frame(x),edited=frame(y),
                changedFirst=sum(a['firstN']!=b['firstN'] for a,b in zip(x,y)))
    for budget in BUDGET:
        before,after=[[r[budget] for r in items] for items in (x,y)]
        fp=sum(r['alerts'] for r in before)
        result[budget]=dict(fpr=rate(sum(k['alerts']>0 for k in before),len(x)),
            alerts=fp,fpK=ratio(1000*fp,result['original']['words']),
            any=rate(sum(k['alerts']>0 for k in after),len(y)),
            touched=rate(sum(k['inside']>0 for k in after),len(y)),
            location=metric([sum(r['readings']['spanWords'] for a,b,r in pairs),
                sum(q['words'] for q in after),sum(q['inside'] for q in after),result['edited']['words']]))
    return result

def window_group(role,rows,config,windows):
    pairs=[(*windows[(r['paper'],role)],r) for r in rows]
    assert len(set(r['paper'] for r in rows))==len(rows)
    eligible=[p for p in pairs if all('skip' not in a and enough(a) for a in p[:2])]
    matched=[(u,v) for u,v,r in eligible]
    result=cohort(matched,role,config[role]['methods'],True)
    result.update(offered=len(pairs),app=app(pairs),
       loss=dict(Counter(a['skip'] if 'skip' in a else '/'.join(m for m in CLASSIFIERS if a[m]['clipped'])
          for p in pairs for a in p[:2] if 'skip' in a or not enough(a))))
    result['coverage']=dict(included=sum(b['inside'] for a,b,r in eligible),
        target=sum(r['readings']['spanWords'] for a,b,r in eligible),
        partial=sum(b['inside']<r['readings']['spanWords'] for a,b,r in eligible),
        originalWords=sum(a['n'] for a,b in matched),editedWords=sum(b['n'] for a,b in matched))
    for m,info in result['methods'].items():
        for key,entry in info.items():
            if not isinstance(entry,dict) or 'cut' not in entry:continue
            flagged=[b for a,b in matched if b['values'][m]>entry['cut']]
            assert len(flagged)==entry['tpr'][0]
            entry['localized']=metric([result['coverage']['target'],sum(x['n'] for x in flagged),
                sum(x['inside'] for x in flagged),sum(b['n'] for a,b in matched)])
            entry['hit']=rate(sum(k['inside']>0 for k in flagged),len(matched))
            entry['change']=difference(np.array([int(b['values'][m]>entry['cut'])-int(a['values'][m]>entry['cut'])
                                                 for a,b in matched]))
    return result

def classify_windows(content):
    config=settings()[0]
    w=content['records']+content['missing']
    index={(r['paper'],r['role'],r['arm']):r for r in w}
    assert len(w)==len(index)==2*len(content['edits'])
    for r in content['records']:
        assert 'text' not in r and 0<=r['inside']<=r['n']<=r['app']['words']
        for m in CLASSIFIERS:
            x=r[m]
            assert type(x['clipped']) is bool
            assert abs(x['margin']-max(b-a for a,b in zip(OFFSETS[m],x['raw'],strict=True)))<1e-8
            if not x['clipped']:r['values'][m]=x['margin']
        assert all(math.isfinite(v) for v in r['values'].values())
    pairs={(r['paper'],r['role']):[index[r['paper'],r['role'],a] for a in ('original','edited')]
           for r in content['edits']}
    return {key:window_group(key.split('/')[0],rows,config,pairs)
            for key,rows in select(content['edits']) if key.split('/')[0] in ROLES}


def column(rows,m):
    return np.array([r['values'][m] for r in rows],dtype=float)

def language_summary(negative,positive,cuts,*,ci=False):
    assert len({r['paper'] for r in positive})==len(positive)
    assert len({r['paper'] for r in negative})==len(negative)
    out=dict(n=len(positive),baseline=len(negative),methods={})
    if not positive or not negative:return out
    for m in ENGINES:
        x=column(negative,m)
        y=column(positive,m)
        stats=out['methods'][m]=dict(auc=bootstrap(x,y,False,2000) if ci else [auc(x,y)])
        for b in BUDGET:
            limit=cuts[m][b]
            hits=y>limit
            count=int((x>limit).sum())
            stats[b]=dict(cut=limit,fpr=rate(count,len(x)),tpr=rate(int(hits.sum()),len(y)),
                          fpK=1000*count/sum(r['lengths'][1] for r in negative))
            if m=='paired':
                diff=hits.astype(int)-(column(positive,'newOnly')>cuts['newOnly'][b])
                stats[b]['difference']=difference(diff)
    return out

def standardized(negative,positive,cuts,with_length):
    """Direct standardization. Keep only bins with both arms and the same positive mix."""
    def bins(rows):
        out=defaultdict(list)
        for v in rows:
            n=v['lengths'][1]
            distance=min(9,int(10*v['values']['amount']))
            out[distance,(0 if not with_length else 1+int(n>25)+int(n>40))].append(v)
        return out
    x,y=bins(negative),bins(positive)
    keys=sorted(set(x)&set(y))
    n=sum(len(y[k]) for k in keys)
    result=dict(authors=sum(len(x[k]) for k in keys),n=n,all=len(positive),cells=len(keys),
                sizes=[[*k,len(x[k]),len(y[k])] for k in keys],methods={})
    if not n:return result
    for m in ENGINES:
        pieces=[(column(x[k],m),column(y[k],m),len(y[k])/n) for k in keys]
        dest=result['methods'][m]=dict(auc=sum(auc(a,b)*w for a,b,w in pieces))
        for b in BUDGET:
            limit=cuts[m][b]
            dest[b]=dict(fpr=sum(float((u>limit).mean())*w for u,v,w in pieces),
                         tpr=sum(float((v>limit).mean())*w for u,v,w in pieces))
    return result

def task_language(negative,positive,cuts,split):
    out=language_summary(negative,positive,cuts,ci=True)
    amount=lambda v:v['values']['amount']
    out['medianChange']=float(np.median(column(positive,'amount'))) if positive else None
    for key,is_small in [('small',True),('large',False)]:
        select=lambda rows:[v for v in rows if (amount(v)<=split)==is_small]
        out[key]=language_summary(select(negative),select(positive),cuts)
    out['byAmount']=standardized(negative,positive,cuts,False)
    out['byBoth']=standardized(negative,positive,cuts,True)
    return out

def change(entry,section='',b='p05'):
    data=entry[section] if section else entry
    return data['methods'].get('paired',{}).get(b,{}).get('difference')

def language(items,spec):
    rows=load_history()['records']
    train=[r for r in rows if r['part']=='train']
    author=[r for r in rows if r['part'] in ('dev','test')]
    blocked={s for r in train for s in r['fragments']}
    cuts=spec['cuts'];rules=spec['languageRule']
    split=float(np.median(column(train,'amount')))
    out=dict(calibration=len(train),author=len(author),changeSplit=split,
       medianChange=float(np.median(column(author,'amount'))),groups={},archive={})
    for task in TASKS:
        eligible=[];auto=[];drop=Counter()
        for v in items:
            if v['op']!=task:continue
            x=v['contrast']
            if x.get('skip'):drop[x['skip']]+=1;continue
            if not blocked.isdisjoint(x['fragments']):drop['overlap']+=1;continue
            case=dict(paper=v['paper'],**x)
            assert set(x['values'])==set(ENGINES)
            eligible.append(case)
            if v['readings']['alignedAsOne']:auto.append(case)
        result=task_language(author,eligible,cuts,split)
        result.update(excluded=dict(drop),exact=language_summary(author,auto,cuts),
            attempted=sum(v['op']==task for v in items))
        out['groups'][task]=result
    for part,task in sorted(set((r['part'],r['task']) for r in rows if r['part'] in ('apt','gen'))):
        group=[r for r in rows if r['part']==part and r['task']==task]
        out['archive'][part+'/'+task]=task_language(author,group,cuts,split)
    # A large-change-only effect does not count. Also report how much data each stratum retains.
    def positive(x):
        d=change(x)
        return d is not None and d['value']>=rules['minGain'] and d['ci9833'][0]>rules['minLower']
    def small(x):
        d=change(x,'small')
        return d is not None and d['value']>0
    tests=list(out['groups'].values())
    archive=list(out['archive'].values())
    out['authorRates']={m:{b:rate(int((column(author,m)>cuts[m][b]).sum()),len(author))
                           for b in BUDGET} for m in ENGINES}
    gates=dict(authors=min(len(author),len(train))>=rules['minHistorical'],
               error=out['authorRates']['paired']['p05'][2]<=rules['fpr'],
               data=all(x['n']>=rules['minTask'] for x in tests),
               gains=sum(positive(x) for x in tests)>=rules['required'],
               loss=all(bool(change(x)) and change(x)['value']>=-rules['maxLoss'] for x in tests),
               archive=any(change(x) and change(x)['value']>=rules['publicGain'] for x in archive),
               smaller=any(positive(x) and small(x) for x in tests) and
                       any(change(x) and change(x)['value']>=rules['publicGain'] and small(x) for x in archive))
    out.update(gates=gates,enabled=all(gates.values()))
    return out

def study():
    edits=seal()
    spec=read(SPEC)
    assert spec['seed']==SEED and spec['draws']==DRAW
    material=read(PANEL)['items']
    body=json.loads(gzip.decompress(SCORE.read_bytes()))
    assert body['seal']==dh(SEAL)
    assert len(material)==len(edits)==len(set(r['paper'] for r in material))
    assert [(v['paper'],v['role'],v['op']) for v in body['edits']]==[
       (r['paper'],role,r[role]['op']) for r in material for role in ROLES]
    cells=localization(body['edits'],spec['areaRule'])
    result=dict(source=dh(SCORE),timing=dh(SPEED),seal=body['seal'],n=len(material),
                location=cells,windows=classify_windows(body),language=language(body['edits'],spec))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    info=study()
    save(OUTPUT,info,args.check)
    print('Location',info['location']['gates'])
    print('Paired statistic',info['language']['gates'])
    print('Local change results',dh(OUTPUT))
