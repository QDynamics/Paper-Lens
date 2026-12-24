"""Common-control, paired evaluation of the additional score-only component."""
from collections import Counter,defaultdict
import gzip,json,hashlib,sys,math
import numpy as np
from measure import OUT,thresholds,rate,bootstrap
from matched import save,fingerprint
from conpara_component import CUT,REVISION
from conpara_data import ROLES,COMMON,LOCK
from matched_eval import BUDGETS,interval

def load(part):
    data=json.loads(gzip.decompress((OUT/('conpara-'+part+'.json.gz')).read_bytes()))
    assert data['revision']==REVISION
    rows=data['rows'];seen=set()
    assert len({r['hash'] for r in rows})==data['inputs']
    for r in rows:
        assert r['role'] in ROLES and 'text' not in r and (part=='cal')==(r['group']=='early')
        assert r['overlap']==(r['paper'] in data['overlapPapers'])
        if part=='cal':assert not r['positive']
        for name in ['conpara','preserved']:
            assert len(r[name])==2 and abs(r[name][1]-r[name][0]-r['values'][name])<1e-5
        assert r['changed'] or r['conpara']==r['preserved']
        assert set(r['values'])==set(COMMON) and all(map(math.isfinite,r['values'].values()))
        key=r['paper'],r['role'],r['positive'],r['group']
        assert key not in seen
        seen.add(key)
    return rows

def freeze(cal,check=True):
    out=dict(reference=fingerprint(cal),revision=REVISION,settings={})
    for role in ROLES:
        keep=[v['values'] for v in cal if v['role']==role and not v['clipped']]
        assert len(keep)>300
        c=thresholds(keep,COMMON)
        for m,t in c.items():
            del t['centiles']
            t['rates']={p:rate(sum(r[m]>t[p] for r in keep),len(keep)) for p in BUDGETS}
        out['settings'][role]=c
    save(LOCK,out,check)
    return out['settings']

def pairs(rows,negative):
    by=defaultdict(dict)
    for r in rows:by[r['paper']][r['positive']]=r
    papers=sorted(by)
    withpair=[k for k in papers if False in by[k] and (negative or True in by[k])]
    unclipped=[k for k in withpair if all(not v['clipped'] for v in by[k].values())]
    clean=[k for k in unclipped if all(not v['overlap'] for v in by[k].values())]
    stats=dict(rows=len(rows),papers=len(by),original=sum(not r['positive'] for r in rows),variants=sum(r['positive'] for r in rows),
        aligned=len(withpair),withoutClips=len(unclipped),clean=len(clean),comparedHash=fingerprint(clean))
    return [by[k][False] for k in clean],[by[k][True] for k in clean if not negative],stats

def difference(c):
    if not c.size:return None
    rng=np.random.default_rng(20261223)
    # Counts of -1/0/+1 suffice for the paired paper bootstrap of this mean.
    assert set(c).issubset({-1,0,1})
    samples=rng.multinomial(len(c),np.bincount(c+1,minlength=3)/len(c),size=1500)
    return interval(c.mean(),(samples[:,2]-samples[:,0])/len(c))

def cross(rows,cutoffs,negative):
    h,g,info=pairs(rows,negative)
    if not h:return dict(sample=info)
    words=sum(x['n'] for x in h)
    methods={}
    pred={}
    for m in (*COMMON,'published'):
        k='conpara' if m=='published' else m
        a=np.array([r['values'][k] for r in h])
        b=np.array([r['values'][k] for r in g])
        row=methods[m]={}
        if not negative and m!='published':
            row['auc']=bootstrap(a,b,True,n=1200)
        for p in (BUDGETS if m!='published' else ['fixed']):
            t=cutoffs[m][p] if m!='published' else CUT
            f=a>t;s=b>t
            pred[m,p]=(f,s)
            metrics=row[p]=dict(fpr=rate(int(f.sum()),len(h)),fpK=float(1000*f.sum()/words),tpr=rate(int(s.sum()),len(g)))
            if m=='published':continue
            if not negative:
                metrics.update(onlyOriginal=int((f&~s).sum()),onlyVariant=int((s&~f).sum()),gap=difference(s.astype(int)-f))
    differences={}
    for p in BUDGETS:
        f,s=pred['conpara',p];new={}
        for q in ('desklib','luca','preserved'):
            a,b=pred[q,p]
            new[q]=dict(fpDelta=difference(f.astype(int)-a),tpDelta=difference(s.astype(int)-b),
                        originalFlips=int((f!=a).sum()),generatedFlips=int((s!=b).sum()))
        for name,i in [('original',0),('generated',1)]:
            if i==1 and not g:continue
            other=np.logical_or.reduce([pred[q,p][i] for q in ['base','phrase','desklib','luca']])
            c=pred['conpara',p][i]
            new[name]=dict(oldAny=int(other.sum()),extra=int((c&~other).sum()),none=int((~other&~c).sum()))
        differences[p]=new
    return dict(sample=info,methods=methods,difference=differences)

def analyze(cal,test,config):
    ids={r['paper'] for r in cal}
    assert not ids.intersection({r['paper'] for r in test})
    meta={}
    for group,rows in [('cal',cal),('test',test)]:
        unique={r['hash']:r for r in rows}
        z=meta[group]=dict(rows=len(rows),unique=len(unique),clipped=sum(bool(v['clipped']) for v in unique.values()),
            changed=sum(v['changed'] for v in unique.values()),greek=sum(v['greek'] for v in unique.values()),
            overlap=len(set(r['paper'] for r in rows if r['overlap'])))
        z['changes']={}
        for name,ls in [('all',unique.values()),('greek',[r for r in unique.values() if r['greek']])]:
            a=[r for r in ls if not r['clipped']]
            delta=np.array([abs(r['values']['conpara']-r['values']['preserved']) for r in a])
            z['changes'][name]=dict(n=len(a),distance=np.quantile(delta,[.5,.95,1]).tolist(),
              flips=sum((r['values']['conpara']>CUT)!=(r['values']['preserved']>CUT) for r in a))
    groups=defaultdict(list)
    for t in test:
        key=t['group'],t['role']
        groups[key].append(t)
        if t['group']=='intro' and t.get('quantum'):groups['quant-ph',t['role']].append(t)
    return dict(summary=meta,default=CUT,panels={key+'/'+role:cross(rows,config[role],key=='later')
            for (key,role),rows in groups.items()})
if __name__=='__main__':
    cal=load('cal');cfg=freeze(cal,'--freeze' not in sys.argv)
    if '--freeze' in sys.argv:
        print('Frozen',fingerprint(cfg),{k:r['conpara']['n'] for k,r in cfg.items()})
    else:
        result=analyze(cal,load('test'),cfg)
        save(OUT/'conpara-comparison.json',result,'--cached' in sys.argv)
        print(result['summary'])
        for k,z in result['panels'].items():
            print(k,z['sample']['clean'],end='   ')
            for m in ['desklib','luca','conpara','preserved','published']:
                row=z['methods'][m];p=row.get('p05',row.get('fixed'))
                print('%s %d/%s'%(m,p['fpr'][0],p['tpr'][0] if p['tpr'] else '-'),end=' ')
            print()
