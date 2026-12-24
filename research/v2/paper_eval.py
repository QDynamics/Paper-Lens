"""Group scores by manuscript, using the application's segmentation and cutoffs."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,bisect,gzip,json
import numpy as np
from measure import OUT,ROOT,rate,thresholds,dump,bootstrap,auc
from validation import REF,join
from strict_eval import read

GUARD=json.loads((ROOT/'lib/physics-guard.json').read_bytes())
METHODS=('quick','desklib','luca')
ROLES=('paper','introduction','figure')
MEASURES=('fraction','mean','upper')
BUDGETS=('p05','p01')

def readgz(p):
    with gzip.open(OUT/p,'rt',encoding='utf8') as f:return [json.loads(l) for l in f]

def tally(rows,method,domain):
    if not rows:return None
    n=sum(x['n'] for x in rows)
    percentiles=[]
    counts={p:[0,0] for p in BUDGETS}
    for r in rows:
        raw=r['raw'] if method=='quick' else r[method]
        engine=r['quick'] if method=='quick' else method
        base=REF[r['ref']][engine]
        cfg=GUARD.get(r['role'],{}).get(engine,base) if domain=='physics' else base
        centile=min(100,bisect.bisect_left(cfg['centiles'],raw))
        percentiles.append((centile,r['n']))
        for p in BUDGETS:
            if raw>max(cfg[p],base[p]):
                counts[p][0]+=1
                counts[p][1]+=r['n']
    k=(n+3)//4
    need=k
    total=0
    for point,words in sorted(percentiles,reverse=True):
        total+=point*min(need,words)
        need-=min(need,words)
        if not need:break
    return dict(n=n,blocks=len(rows),mean=sum(a*b for a,b in percentiles)/n,upper=total/k,
       **{p:dict(hits=v[0],fraction=v[1]/n) for p,v in counts.items()})

def bundle(views,windows):
    drop={x['paper'] for x in views if any(x['overlap'].values())}
    by=defaultdict(list)
    for r in windows:
        if r['complete']:by[r['paper'],r['origin']].append(r)
    bundles=[]
    for info in views:
        key=info['paper'],info['origin']
        allrows=by[key]
        datasets={'paper':allrows,'introduction':[x for x in allrows if x['kind']=='introduction'],
                'figure':[x for x in allrows if x['role'] and x['role'].startswith('figure')]}
        for role,rows in datasets.items():
            if role=='figure' and info['part']=='idm':continue
            n=sum(x['n'] for x in rows)
            eligible=(len(rows)>=5 and n>=600) if role=='paper' else (len(rows)>=2 and n>=150)
            rec={k:info[k] for k in ('paper','part','origin','domain','edited') if k in info}
            rec.update(role=role,n=n,total=info['n'],clean=info['paper'] not in drop,eligible=eligible,blocks=len(rows))
            if rows:
                rec['values']={m+'-'+d:tally(rows,m,d) for m in METHODS for d in ['physics','general']}
            bundles.append(rec)
    return bundles

def scalar(r,tag,p,name):
    c=r['values'][tag]
    return c[p][name] if name=='fraction' else c[name]

def calibrate(data):
    result={}
    for role in ROLES:
        candidates=[x for x in data if x['part']=='physics1' and x['clean'] and x['role']==role and x['eligible']]
        out=result[role]=dict(n=len(candidates),estimates={})
        if len(candidates)<100:continue
        for source in METHODS:
            for domain in ('physics','general'):
                tag=source+'-'+domain
                stats=out['estimates'][tag]={}
                for p in BUDGETS:
                    sample=[{m:scalar(r,tag,p,m) for m in MEASURES} for r in candidates]
                    estimates=thresholds(sample,MEASURES)
                    stats[p]={k:v[p] for k,v in estimates.items()}
    return result

def describe(rows,tag,p,config):
    n=len(rows)
    if not n:return {}
    c=[r['values'][tag] for r in rows]
    scores=[x[p] for x in c]
    result={'any':rate(sum(x['hits']>0 for x in scores),n),
       'perK':1000*sum(x['hits'] for x in scores)/sum(x['n'] for x in c),
       'windows':rate(sum(x['hits'] for x in scores),sum(x['blocks'] for x in c))}
    for m,t in config.items():
        result[m]=rate(sum(scalar(x,tag,p,m)>t for x in rows),n)
    return result

def report(data,clean,config):
    summary={}
    pairs={}
    for role in ROLES:
        raw=[x for x in data if x['role']==role]
        available=[x for x in raw if x['eligible'] and (not clean or x['clean'])]
        by=defaultdict(dict)
        for r in available:by[r['part'],r['origin']][r['paper']]=r
        controls={name:list(by[name,'original'].values()) for name in ('physics1','physics2','strict')}
        for name in ['physics2','strict']:
            for a,b in ([(0,1200),(1200,3600),(3600,10**12)] if role=='paper' else [(0,360),(360,720),(720,10**12)]):
                controls[name+'-'+str(a)]=[r for r in controls[name] if a<=r['n']<b]
        if role!='figure':
            originals=by['idm','original']
            generated=list(by['idm','generated'].values())
            rev=by['idm','reworded']
            controls['idm-original']=list(originals.values())
            controls['idm-reworded']=list(rev.values())
            controls['idm-generated']=generated
            if generated and originals:pairs[role,'generation']=(list(originals.values()),generated,False)
            for k in ['edited','quantum','control']:
                if k=='control' and role=='paper':continue
                names=[p for p in sorted(originals.keys()&rev.keys()) if
                    ((role=='paper' or role in rev[p]['edited'])==(k!='control')) and (k!='quantum' or rev[p]['domain']=='quant-ph')]
                if not names:continue
                a,b=[originals[p] for p in names],[rev[p] for p in names]
                pairs[role,k]=(a,b,True)
                controls['idm-'+k+'-original']=a
                controls['idm-'+k+'-variant']=b
        out=summary[role]={'coverage':{},'sample':{}}
        keys=sorted(set((x['part'],x['origin']) for x in raw))
        for k in keys:
            allrows=[x for x in raw if (x['part'],x['origin'])==k]
            good=[r for r in allrows if not clean or r['clean']]
            out['coverage']['-'.join(k)]=dict(total=len(allrows),clean=len(good),eligible=len(by[k]),
               allWords=sum(r['total'] for r in good),words=sum(r['n'] for r in good),anyWindow=sum(r['blocks']>0 for r in good))
        for name,rows in controls.items():
            if not rows:continue
            sample=out['sample'][name]=dict(n=len(rows),words=sum(r['n'] for r in rows),methods={})
            for m in METHODS:
                for domain in ['physics','general']:
                    tag=m+'-'+domain
                    settings=config[role]['estimates'].get(tag,{})
                    sample['methods'][tag]={p:describe(rows,tag,p,settings.get(p,{})) for p in BUDGETS}
    for (role,name),(h,g,paired) in pairs.items():
        if not clean:continue
        out=summary[role].setdefault('comparisons',{}).setdefault(name,dict(nh=len(h),ng=len(g),paired=paired,methods={}))
        for m in METHODS:
            stats=out['methods'][m]={}
            for metric in MEASURES:
                for p in (BUDGETS if metric=='fraction' else ['p05']):
                    a,b=[np.array([scalar(x,m+'-physics',p,metric) for x in arm]) for arm in (h,g)]
                    stats[metric+('-'+p if metric=='fraction' else '')]=bootstrap(a,b,paired)
    return summary

def main(folder):
    cached=folder=='--cached'
    views=readgz('paper-views.jsonl.gz')
    ledger='paper-scores.jsonl.gz'
    if cached:
        rows=readgz(ledger)
    else:
        rows=join(Path(folder)/'papers')
        assert len(rows)==read('paper-input.json')['windows']
        raw=b''.join(json.dumps(x,separators=(',',':')).encode()+b'\n' for x in rows)
        (OUT/ledger).write_bytes(gzip.compress(raw,mtime=0))
    assert len(rows)==sum(v['checked'] for v in views)
    assert len({r['id'] for r in rows})==len(rows)
    data=bundle(views,rows)
    cfg=calibrate(data)
    result={'cutoffs':cfg,'n':len(rows),'complete':sum(r['complete'] for r in rows)}
    for title,screen in [('screened',True),('unfiltered',False)]:
        result[title]=report(data,screen,cfg)
    for role,entry in result['screened'].items():
        print(role,'calibration',cfg[role]['n'])
        for k in ('physics2','strict','idm-edited-original','idm-edited-variant','idm-generated'):
            group=entry['sample'].get(k)
            if group is None:continue
            def show(m):
                st=group['methods'][m+'-physics']['p05']
                return m+' '+' / '.join('%.1f'%(100*st[a][2]) if a in st else 'na' for a in ('any','fraction','mean','upper'))
            print(k,group['n'],' | '.join(show(m) for m in METHODS),flush=True)
    if cached:assert read('paper-summary.json')==result
    else:dump(OUT/'paper-summary.json',result)
if __name__=='__main__':main(sys.argv[1])
