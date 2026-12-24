"""Whole paragraph vs the maximum of that paragraph's actual application windows."""
from collections import Counter,defaultdict
from functools import lru_cache
import argparse,math
import numpy as np
from paragraph_prepare import BASE,ROOT,FRAME,validate,read,dh,save
from paragraph_source import PAIRED,TASKS,PART,fingerprint
from paragraph_score import UNITS,SCORES,cached,CLASSIFIERS,check_timing
from field_eval import thresholds,BUDGETS
from paper_intervals import GroupIndex
from measure import rate
METHODS=['desklib','luca','cross','contrast']
PRIMARY='desklib'
ARMS=['full','peak']
BOTH='source'
TABLE=BASE/'primary.json'
SECOND=BASE/'followup.json'
CUTS=BASE/'reference.json'
BASELINE=read(ROOT/'lib'/'budgets.json')
GUARD=read(ROOT/'lib'/'physics-guard.json')
CROSS=read(ROOT/'lib'/'cross-reference.json')['bounds']
@lru_cache(None)
def existing(m,n,key,role,b):
    # The application uses revision wording only on exact 120-word blocks.
    if m=='cross' and n==120:
        limit=CROSS['archive'][b]
        return max(limit,CROSS.get(role,{}).get(b,limit))
    if m=='cross':m='contrast'
    limit=BASELINE[key][m][b]
    return max(limit,GUARD.get(role,{}).get(m,{}).get(b,limit))

def existing_raw(method,token):
    if method=='cross' and token['n']!=120:method='contrast'
    return value(token,method)
def value(slot,m):return slot[m]['margin'] if m in CLASSIFIERS else slot[m]

def expand(panel,scores):
    # Perform eligibility checks before looking at predicted labels.
    means={}
    counts=defaultdict(Counter)
    for r in panel:
        assert r['id'] not in means and (r['part']=='test' or r['arm']=='h')
        means[r['id']]=r
        group=r['part']+'/'+r['arm']
        if 'skip' in r:counts[group][r['skip']]+=1;continue
        inputs=[scores[i['index']] for i in r['slots']]
        if any(c[q]['clipped'] for q in CLASSIFIERS for c in inputs):
            r['skip']='clipped'
            counts[group]['clipped']+=1;continue
        r['split']=len(inputs)>2
        r['views']={}
        pieces=r['slots'][1:]
        for m in METHODS:
            raw=[value(c,m) for c in inputs]
            app={b:any(existing_raw(m,c)>existing(m,u['n'],u['ref'],u['role'],b)
                      for u,c in zip(pieces,inputs[1:],strict=True)) for b in BUDGETS}
            r['views'][m]=dict(full=raw[0],peak=max(raw[1:]),app=app)
        counts[group]['ready']+=1
    for z in panel:
        if z['arm']=='h':continue
        h=means[z['human']]
        assert h['arm']=='h' and h['paper']==z['paper'] and h['part']=='test'
        if z['arm']=='b':
            a=means[z['original']]
            assert a['arm']=='a' and a['paper']==z['paper'] and a['human']==z['human']
            assert a['group']==z['group'] and a['task']==z['task']
    return means,{k:dict(v) for k,v in counts.items()}

def reference(rows):
    assert all(x['part']=='cal' and x['arm']=='h' for x in rows)
    selected=[x for x in rows if 'skip' not in x]
    n=len(selected)
    assert len({v['human'] for v in selected})==n
    result=dict(input=dh(FRAME),n=n,offered=len(rows),papers=len({v['paper'] for v in selected}),
                ids=fingerprint([r['id'] for r in selected]),methods={})
    for m in METHODS:
        result['methods'][m]={}
        for arm in ARMS:
            v=[r['views'][m][arm] for r in selected]
            cuts=thresholds(v)
            if any(k is None for k in cuts.values()):raise ValueError('Calibration set too small')
            result['methods'][m][arm]=dict(cuts=cuts,actual={b:rate(sum(x>t for x in v),len(v)) for b,t in cuts.items()})
    return result

def control(rows):
    return list({r['id']:r for r in rows}.values())
def selection(offered,by,parents=False):
    retained=[];why=Counter()
    for x in offered:
        problem=[]
        for label,r in [('source',by[x['human']]),('variant',x)]:
            if r.get('skip'):problem.append(label+'/'+r['skip'])
        if parents and by[x['original']].get('skip'):problem.append('initial/'+by[x['original']]['skip'])
        if problem:why[' + '.join(problem)]+=1
        else:retained.append(x)
    return retained,dict(why)

def evaluate(rows,ref,by,methods=METHODS,original=False,with_auc=True):
    n=len(rows)
    if not n:return dict(n=0,papers=0)
    owners=[v['paper'] for v in rows]
    idx=GroupIndex(owners)
    h=control(by[r['human']] for r in rows)
    sources=[v['paper'] for v in h]
    words=np.array([r['n'] for r in rows])
    out=dict(n=n,papers=idx.n,originals=len(h),words=int(words.sum()),split=sum(r['split'] for r in rows),
             keys=fingerprint([r['id'] for r in rows]),methods={})
    for m in methods:
        config=ref['methods'][m]
        v=out['methods'][m]={}
        scores={k:np.array([r['views'][m][k] for r in rows]) for k in ARMS}
        if not original and with_auc:
            neg={k:np.array([r['views'][m][k] for r in h]) for k in ARMS}
            v['auc']=idx.paired(sources,neg,scores,ARMS)
            v['matched']={b:{k:rate(int(np.sum(neg[k]>config[k]['cuts'][b])),len(h))
                              for k in ARMS} for b in BUDGETS}
        for b in BUDGETS:
            decisions={k:data>config[k]['cuts'][b] for k,data in scores.items()}
            app=np.array([x['views'][m]['app'][b] for x in rows])
            v[b]={k:idx.hits(y,words) for k,y in decisions.items()}
            v[b]['physics']=idx.hits(app,words)
            v[b]['change']=idx.change(decisions['full'],decisions['peak'])
            v[b]['vsApp']=idx.change(decisions['full'],app)
    return out

def subset(offered,by,ref,methods=METHODS,with_auc=True,parents=False):
    kept,skipped=selection(offered,by,parents)
    assert len(kept)+sum(skipped.values())==len(offered)
    return dict(offered=len(offered),skipped=skipped,**evaluate(kept,ref,by,methods,False,with_auc))

def controls(rows,by,ref,methods=METHODS):
    return dict(offered=len(rows),**evaluate([x for x in rows if not x.get('skip')],ref,by,methods,True))

def strata(x):
    yield 'section/'+x['section']
    yield 'field/'+x['disc']
    if x['figure']:yield 'figure'
    if x['cue']:yield 'cue'
    if x['n']>=150:yield 'long'
    if 90<=x['n']<150:yield 'short'
def groups(rows,by,ref,original=False):
    split=defaultdict(list)
    for x in rows:
        h=by[x['human']]
        for k in strata(h):split[k].append(x)
        if not original:
            split['generator/'+x['group']].append(x)
            if x['figure'] and h['figure']:split['bothFigure'].append(x)
            if x['cue'] and h['cue']:split['bothCue'].append(x)
            if h['n'] and abs(h['n']-x['n'])*10<=h['n']:split['similarLength'].append(x)
            if x.get('split') and h.get('split'):split['bothSplit'].append(x)
    result={}
    for name,items in sorted(split.items()):
        special=name in ('section/introduction','figure','cue','field/physics','section/results','bothFigure',
                         'bothCue','similarLength','bothSplit','short','long')
        methods=METHODS if special else [PRIMARY]
        if original:output=controls(items,by,ref,methods)
        else:output=subset(items,by,ref,methods,with_auc=special)
        result[name]=output
    return result

def gate(table,ref):
    main=table['tests']
    controls=table['original']
    def flag(data,b='p05'):return data['methods'][PRIMARY][b]
    def effect(data):return flag(data)['change']
    requirements={'calibration':ref['n']>=250 and ref['papers']>=70,
       'test':controls['n']>=250 and controls['papers']>=70,
       'budget5':flag(controls)['full']['value']<=.07,'budget1':flag(controls,'p01')['full']['value']<=.03,
       'falseDifference':effect(controls)['value']<=.02,
       'gain':effect(main[BOTH])['value']>=.05,'uncertainty':effect(main[BOTH])['ci'][0]>0,
       'paperWeight':effect(main[BOTH])['equalPaper']>0}
    for k in TASKS:
        diff=effect(main[k])['value']
        requirements[k]=diff>0 if k in PAIRED else diff>=-.03
    for k in ['section/introduction','figure']:
        a=table['byOriginal'].get(k,{})
        z=table['bySourceTask'].get(k,{})
        requirements[k+'Enough']=min(a.get('papers',0),z.get('papers',0))>=20
        requirements[k+'Recall']=z.get('papers',0)>0 and effect(z)['value']>=0
        requirements[k+'Control']=a.get('papers',0)>0 and flag(a)['full']['value']<=.1
    return dict(requirements=requirements,enabled=all(requirements.values()),candidate=PRIMARY)

def first(panel,by,ref,counts):
    controls_in=[z for z in panel if z['arm']=='h' and z['part']=='test']
    items=[z for z in panel if z['arm']=='a']
    paired=[z for z in items if z['task'] in PAIRED]
    assert not ({z['paper'] for z in panel if z['part']=='cal'}&{z['paper'] for z in panel if z['part']=='test'})
    out=dict(scores=dh(SCORES),units=dh(UNITS),reference=dh(CUTS),counts=counts,
             original=controls(controls_in,by,ref),tests={},byOriginal=groups(controls_in,by,ref,True))
    for k in TASKS:
        out['tests'][k]=subset([v for v in items if v['task']==k],by,ref)
    out['tests'][BOTH]=subset(paired,by,ref)
    out['tests']['all']=subset(items,by,ref)
    out['bySourceTask']=groups(paired,by,ref)
    out['decision']=gate(out,ref)
    return out

def second(panel,by,ref):
    offered=[x for x in panel if x['arm']=='b']
    assert all(v['task'] in PAIRED for v in offered)
    panel_out=dict(primary=dh(TABLE),tests={})
    for k in [*PAIRED,BOTH]:
        tested=[v for v in offered if k==BOTH or v['task']==k]
        out=panel_out['tests'][k]=subset(tested,by,ref,parents=True)
        grouped=defaultdict(list)
        for v in selection(tested,by,True)[0]:grouped[v['original']].append(v)
        ready=[a for a,group in grouped.items() if len(group)==6 and len({z['second'] for z in group})==6]
        if not ready:continue
        sample=[by[key] for key in ready]
        idx=GroupIndex([v['paper'] for v in sample])
        data=out['common']=dict(n=len(ready),papers=idx.n,originals=len({v['human'] for v in sample}),methods={},
               offered=sum(z['arm']=='a' and (k==BOTH and z['task'] in PAIRED or k==z['task']) for z in panel))
        for m in METHODS:
            cell=data['methods'][m]={}
            for arm in ARMS:
                x=np.array([v['views'][m][arm] for v in sample])
                y=np.array([[v['views'][m][arm] for v in grouped[a]] for a in ready])
                for b,cut in ref['methods'][m][arm]['cuts'].items():
                    before=x>cut;flags=y>cut
                    after=flags.mean(axis=1)
                    all_six=flags.all(axis=1)
                    v=cell[arm+'-'+b]=dict(initial=idx.describe(before),mean=idx.describe(after),
                      allSix=idx.describe(all_six),delta=idx.describe(after-before),
                      detected=int(sum(before)),retained=int(sum(all_six)),any=int(sum(flags.any(axis=1))))
    return panel_out

def run(checking):
    panel,scores=cached()
    check_timing(scores)
    by,counts=expand(panel,scores)
    ref=reference([x for x in panel if x['part']=='cal'])
    save(CUTS,ref,checking)
    result=first(panel,by,ref,counts)
    save(TABLE,result,checking)
    print(result['decision'],dh(TABLE),flush=True)
    follow=second(panel,by,ref)
    save(SECOND,follow,checking)
    print('Complete comparison',dh(SECOND),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    run(p.parse_args().check)
