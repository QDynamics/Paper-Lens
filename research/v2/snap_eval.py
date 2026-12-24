"""Held-out body and math-prose transfer. Decisions and uncertainty use paper units."""
from collections import Counter,defaultdict
import argparse,gzip,json,math
import numpy as np
from measure import OUT,rate,auc,bootstrap
from matched import save,fingerprint
from matched_lock import read
from paper_eval import readgz
from snap_scores import LENGTHS,PARTS,BUDGETS,RELEASE,FIXED,methods,archived,reference
from snap_sources import INDEX,SCREEN,FORMS

DEST=OUT/'snap-results.json'
GROUPS=('prose','proof')
TASKS=('generated','polished')
BASE={60:'contrast',120:'edits'}
SEED=20261223
R=6000

def diff(x):
    """Paper-paired difference of hit rates. Reuse the three possible outcomes."""
    a=np.array(x,dtype=np.int64)
    if not len(a):return None
    assert np.all(abs(a)<=1)
    p=np.bincount(a+1,minlength=3)/len(a)
    draws=np.random.default_rng(SEED).multinomial(len(a),p,R)
    return [float(a.mean()),*np.quantile((draws[:,2]-draws[:,0])/len(a),[.025,.975,.00625,.99375]).tolist()]

def fractions(h,g,cut):
    f=h>cut
    t=g>cut
    return dict(fpr=rate(int(f.sum()),len(f)),tpr=rate(int(t.sum()),len(t)))

def available(s,n):
    cell=s['cells'][0 if n==60 else 1]
    assert cell['n']==n
    return cell if cell['status']=='ok' and not cell.get('clips') else None

def group(rows,n,task):
    bucket=defaultdict(dict)
    for s in rows:
        k=s['paper']
        assert s['label'] not in bucket[k]
        bucket[k][s['label']]=s
    if task=='generated':
        a=[x for x in bucket.values() if 0 in x and 2 in x]
        z=[x for x in a if available(x[0],n) and available(x[2],n)]
        h=[x[0] for x in z]
        g=[x[2] for x in z]
        raw=[len(a),len(a)]
        assert [r['paper'] for r in h]==[r['paper'] for r in g]
    else:
        a=[x[0] for x in bucket.values() if 1 not in x and 0 in x]
        b=[x[1] for x in bucket.values() if 1 in x]
        h=[s for s in a if available(s,n)]
        g=[s for s in b if available(s,n)]
        raw=[len(a),len(b)]
        assert not set(x['paper'] for x in h)&set(x['paper'] for x in g)
    return h,g,raw

def counts(rows,n):
    eligible=Counter()
    for s in rows:
        cell=s['cells'][0 if n==60 else 1]
        eligible['selected']+=1
        if s['excluded']:eligible['excluded']+=1
        elif cell['status']!='ok':eligible[cell['status']]+=1
        else:
            for name in cell['clips']:eligible[name]+=1
            eligible['clipped' if cell['clips'] else 'eligible']+=1
    assert sum(eligible[k] for k in ['excluded','short','language','clipped','eligible'])==len(rows)
    return {k:eligible[k] for k in ['selected','excluded','short','language','desklib','luca','clipped','eligible']}

def assess(rows,n,task,settings,ref,extended):
    h,g,raw=group(rows,n,task)
    meta=dict(before=raw,used=[len(h),len(g)],ids=fingerprint([[x['id'] for x in a] for a in [h,g]]))
    if not h or not g or not settings:return dict(counts=meta)
    result={};by_src={};changes={}
    for m in methods(n):
        x,y=[np.array([available(s,n)['values'][m] for s in sample]) for sample in [h,g]]
        stats=result[m]={}
        stats['auc']=bootstrap(x,y,task=='generated',n=1000) if extended else [auc(x,y)]
        if task=='generated':stats['greater']=rate(int((y>x).sum()),len(y))
        for p in BUDGETS if extended else ['p05']:
            for scheme,t in [('local',settings[m][p]),('archive',ref[m][p])]:
                if not extended and scheme!='local':continue
                key=scheme+'-'+p
                f,tpr=x>t,y>t
                rec=stats[key]=fractions(x,y,t)
                rec['fpK']=float(1000*f.sum()/(n*len(x)))
                if m in (BASE[n],'cross'):changes[m,key]=(f.astype(int),tpr.astype(int))
                if task=='generated':
                    rec.update(onlyOriginal=int((f&~tpr).sum()),onlyGenerated=int((~f&tpr).sum()))
                if p=='p05' and scheme=='local' and extended:
                    grouped=defaultdict(list)
                    for k,r in enumerate(g):grouped[r['model']].append(k)
                    for src,i in sorted(grouped.items()):
                        a=by_src.setdefault(src,{})
                        a[m]=dict(tpr=rate(int(tpr[i].sum()),len(i)))
                        if task=='generated':a[m]['fpr']=rate(int(f[i].sum()),len(i))
    delta={}
    for key in [s for m,s in changes if m=='cross']:
        f,t=changes['cross',key]
        old,old_t=changes[BASE[n],key]
        delta[key]=dict(fpr=diff(f-old),tpr=diff(t-old_t),gained=int(((t==1)&(old_t==0)).sum()),
                        lost=int(((t==0)&(old_t==1)).sum()))
    return dict(counts=meta,methods=result,changes=delta,origins=by_src)

def rendering(rows,n,cuts,role,archive):
    by={r['id']:r for r in rows if r['register']==role and not r['excluded'] and available(r,n)}
    a={form:cuts[form+'/'+role+'/'+str(n)]['cuts'] for form in FORMS}
    report={}
    for label in [0,1,2]:
        linked=[]
        for r in by.values():
            if r['form']!='latex' or r['label']!=label or r.get('dice',0)<.5 or r.get('other') not in by:continue
            b=by[r['other']]
            assert b['other']==r['id'] and b['paper']==r['paper'] and b['model']==r['model']
            assert b['label']==r['label'] and r['multiplicity']==b['multiplicity']==1
            linked.append([r,b])
        count=len(linked)
        assert len({x['paper'] for x,y in linked})==count
        report[str(label)]=row=dict(pairs=count,layout=dict(sorted(Counter(y['layout'] for x,y in linked).items())))
        if not count:continue
        row['medianDice']=float(np.median([x['dice'] for x,y in linked]))
        row['settings']=settings={}
        for scheme in ['same','separate']:
            if scheme=='separate' and not all(a.values()):continue
            settings[scheme]=scores={}
            for m in methods(n):
                x,y=np.array([[available(r,n)['values'][m] for r in pair] for pair in linked]).T
                fixed=archive[m]['p05']
                j=x>(fixed if scheme=='same' else a['latex'][m]['p05'])
                k=y>(fixed if scheme=='same' else a['text'][m]['p05'])
                scores[m]=dict(latex=rate(int(j.sum()),count),text=rate(int(k.sum()),count),
                        flips=rate(int((j!=k).sum()),count),gain=int((~j&k).sum()),loss=int((j&~k).sum()),
                        difference=diff(k.astype(int)-j))
    return report

def assess_physics(raw,cfg):
    stats={}
    for n in LENGTHS:
        for role in ('figure','introduction'):
            later=[s for s in raw if s['n']==n and s['role']==role and s['group']=='later']
            assert len(later)==len({s['paper'] for s in later})
            settings=cfg[str(n)]['physics'][role]
            stats[role+str(n)]=row={}
            for p in BUDGETS:
                flags={m:np.array([r['values'][m]>settings[m][p] for r in later]) for m in methods(n)}
                row[p]={m:rate(int(f.sum()),len(f)) for m,f in flags.items()}
                row[p]['change']=diff(flags['cross'].astype(int)-flags[BASE[n]])
    return stats

def gate(panels,holdout,n):
    verdict={}
    for task in TASKS:
        d=panels['latex/prose/'+str(n)]['screened'][task]
        if 'changes' not in d:return dict(ready=False,reasons=['missing '+task])
        r=d['changes']['local-p05'];arch=d['changes']['archive-p05']
        ok=(r['tpr'][0]>=.02 and r['tpr'][3]>0)
        verdict[task]=dict(enough=min(d['counts']['used'])>=150,primaryGain=ok,
             noLargeLoss=r['tpr'][0]>=-.01,controlledFP=d['methods']['cross']['local-p05']['fpr'][2]<=.07 and r['fpr'][0]<=.015,
             archivedGain=arch['tpr'][0]>0 and d['methods']['cross']['archive-p05']['fpr'][2]<=.07)
    guard={role:holdout[role+str(n)]['p05']['change'][0]<=.02 for role in ['introduction','figure']}
    chosen=[k for k,v in verdict.items() if v['primaryGain'] and v['archivedGain']]
    requirements=dict(adequate=all(v['enough'] for v in verdict.values()),gain=bool(chosen),
                      loss=all(v['noLargeLoss'] for v in verdict.values()),
                      fpr=all(v['controlledFP'] for v in verdict.values()),physics=all(guard.values()))
    return dict(ready=all(requirements.values()),perTask=verdict,physics=guard,requirements=requirements)

def analyze():
    source=read(SCREEN)
    cuts=read(FIXED)
    ref=read(RELEASE)
    raw=readgz('snap-archive.jsonl.gz')
    assert reference(raw)==ref
    physics=assess_physics(raw,ref)
    panel=list(archived('test'))
    assert len(panel)==source['split']['test']['selected']
    assert len({(r['paper'],r['form'],r['label'],r['register']) for r in panel})==len(panel)
    assert sum(not r['excluded'] for r in panel)==source['split']['test']['clean']
    results={};formatting={}
    for register in GROUPS:
        for n in LENGTHS:
            fixed=ref[str(n)]['archive']
            for form in FORMS:
                key='/'.join([form,register,str(n)])
                subset=[s for s in panel if s['form']==form and s['register']==register]
                screened=[s for s in subset if not s['excluded']]
                unique=[s for s in screened if s['multiplicity']==1]
                by=results[key]=dict(eligibility={str(i):counts([s for s in subset if s['label']==i],n) for i in [0,1,2]})
                for label,s in [('originalSelection',subset),('screened',screened),('unique',unique)]:
                    by[label]={task:assess(s,n,task,cuts[key]['cuts'],fixed,label=='screened') for task in TASKS}
                print(key,'done',flush=True)
            formatting[register+str(n)]=rendering(panel,n,cuts,register,fixed)
    tests={str(n):gate(results,physics,n) for n in LENGTHS}
    return dict(panels=results,formatting=formatting,physics=physics,gate=tests,draws=R,archive=fingerprint(ref),
                frozen=fingerprint(cuts),screen=fingerprint(source))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cached',action='store_true')
    a=p.parse_args()
    result=analyze()
    save(DEST,result,a.cached)
    for k,v in result['panels'].items():
        for task,data in v['screened'].items():
            print(k,task,data['counts']['used'],end=' ')
            for name,z in data.get('methods',{}).items():
                row=z['local-p05']
                print('%s %.2f/%.2f'%(name,row['fpr'][2]*100,row['tpr'][2]*100),end=' ')
            print()
    print(result['gate'])
