"""Compare eligible panels at the agreed FP budgets. Keep clipped-input sensitivity results."""
from pathlib import Path
import csv
import collections
import gzip
import hashlib
import io
import json
import math
import subprocess
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
OUT=HERE/'results'
METHODS=('coverage','rank','contrast','desklib','luca')
ABSTRACT=('coverage','rank','desklib','luca')
ORIG={'original','arxiv','hgt','none'}

def load(p):
    return [json.loads(line) for line in p.read_bytes().splitlines()]

def dump(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf8',
                    newline='\n' if path.parent.name=='lib' else None)

def merged(d):
    rows=load(d/'windows.jsonl')
    for e in ['desklib','luca']:
        scored=load(d/(e+'.jsonl'))
        for r,s in zip(rows,scored,strict=True):
            assert r['id']==s['id'] and hashlib.sha256(r['text'].encode()).hexdigest()==s['hash']
            r[e]=s['margin']
            r[e+'_clip']=int(s['clipped'])
            r[e+'_raw']=' '.join(map(str,s['raw']))
            r[e+'_ms']=s['ms']
            r[e+'_setup']=s['setup']
            r['hash']=s['hash']
    subset=[r for r in rows if r['set'] in ['body','short','stress','span']]
    raw=subprocess.run(['node',str(HERE/'portable.cjs')],input=''.join(json.dumps({'text':r['text'],'n':r['n'],'id':r['id']})+'\n' for r in subset).encode(),stdout=subprocess.PIPE,check=True)
    for line,r in zip(raw.stdout.splitlines(),subset,strict=True):
        key,val,ms=json.loads(line)
        assert key==r['id']
        r.update(contrast=val,contrast_ms=ms)
    for r in rows:
        r['complete']=not (r['luca_clip'] or r['desklib_clip'])
        r.pop('text')
    return rows

def ledger(rows):
    columns=['set','part','paper','domain','id','origin','n','y','tokens','hash','complete','old','rank','coverage','contrast',
             'desklib','luca','desklib_clip','luca_clip','desklib_raw','luca_raw']
    f=io.StringIO(newline='')
    w=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore',lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    (OUT/'scores.csv.gz').write_bytes(gzip.compress(f.getvalue().encode(),compresslevel=9,mtime=0))

def rate(k,n):
    if not n:return None
    z=1.95996398454
    p=k/n
    a=1+z*z/n
    m=(p+z*z/(2*n))/a
    diff=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/a
    return [int(k),int(n),p,max(0,m-diff),min(1,m+diff)]

def thresholds(rows,methods):
    result={}
    for e in methods:
        x=sorted([float(r[e]) for r in rows],reverse=True)
        result[e]={'n':len(x),'p05':x[len(x)//20],'p01':x[len(x)//100],
                   'centiles':[x[min(len(x)-1,len(x)*(100-i)//100)] for i in range(101)]}
    return result

def auc(h,g):
    ordered=np.sort(h)
    return float(((np.searchsorted(ordered,g,'left')+np.searchsorted(ordered,g,'right'))*.5).mean()/len(h))

def bootstrap(h,g,paired,n=1000):
    rng=np.random.default_rng(20261223)
    if paired: assert len(h)==len(g)
    out=[]
    for i in range(n):
        a=rng.integers(len(h),size=len(h))
        b=a if paired else rng.integers(len(g),size=len(g))
        out.append(auc(h[a],g[b]))
    return [auc(h,g),*np.quantile(out,[.025,.975]).tolist()]

def decisions(rows,e,t):
    return np.array([r[e]>t for r in rows],dtype=int)

def evaluate(h,g,ref,paired=True,boot=True):
    if paired:assert [r.get('paper',r['id']) for r in h]==[r.get('paper',r['id']) for r in g]
    result={}
    for e,thresholds_ in ref.items():
        a=np.array([x[e] for x in h])
        b=np.array([x[e] for x in g])
        assert np.isfinite(a).all() and np.isfinite(b).all()
        row=result[e]={'auc':bootstrap(a,b,paired) if boot else [auc(a,b)]}
        def rates(fp,tp):
            return dict(fpr=rate(fp,len(a)),tpr=rate(tp,len(b)),fpK=1000*int(fp)/sum(r['n'] for r in h))
        for budget in ('p05','p01'):
            t=thresholds_[budget]
            row[budget]=rates(int(sum(a>t)),int(sum(b>t)))
        if e=='coverage':
            row['legacy50']=rates(int(sum(a>=50)),int(sum(b>=50)))
    return result

def pairing(rows,n,full=False):
    groups=collections.defaultdict(list)
    for r in rows:groups[r.get('paper',r['id'])].append(r)
    return [r for group in groups.values() if len(group)==n and (full or all(r['complete'] for r in group)) for r in group]

def select(rows,**match):
    return [r for r in rows if all(r.get(k)==v for k,v in match.items())]

def series(rows,ref):
    a=select(rows,part='v0')
    return {f'v{i}':evaluate(a,select(rows,part=f'v{i}'),ref,boot=i in (1,4,8)) for i in range(1,9)}

def short_tests(rows,ref):
    return {k:{'n':len(g),**{e:sum(1 for x in g if x[e]>config['p05']) for e,config in ref.items()},
               'legacy50':sum(x['coverage']>=50 for x in g)}
            for k in ['all',*dict.fromkeys(x['part'] for x in rows)]
            if (g:=(rows if k=='all' else select(rows,part=k)))}

def localization(rows,ref):
    result={}
    for part in ['v0','v1','v4','v8','all']:
        group=rows if part=='all' else select(rows,part=part)
        result[part]={}
        for e in (*ref.keys(),'legacy50'):
            selected=[r for r in group if (r['coverage']>=50 if e=='legacy50' else r[e]>ref[e]['p05'])]
            total=sum(r['tokens'] for r in group)
            truth=sum(r['y'] for r in group)
            tp=sum(r['y'] for r in selected)
            pred=sum(r['tokens'] for r in selected)
            fp=pred-tp
            result[part][e]=dict(papers=len(set(x['paper'] for x in group)),windows=len(group),tokens=total,
                detected=pred,gold=truth,tp=tp,fp=fp,precision=tp/pred if pred else None,recall=tp/truth if truth else None,
                falseWindowsPerK=1000*sum(r['y']==0 for r in selected)/total,
                falseTokensPerK=1000*fp/total)
    return result

def summary(rows,write=True):
    result={'counts':dict(collections.Counter(r['set'] for r in rows)), 'timing':{},'eligible':{},'unclipped':{},'full':{}}
    for e in ['desklib','luca']:
        result['timing'][e]=dict(firstStart=rows[0][e+'_setup'],warmMean=float(np.mean([r[e+'_ms'] for r in rows])),
                                 batchPerItemP95=float(np.quantile([r[e+'_ms'] for r in rows],.95)))
    for name in result['counts']:
        part=select(rows,set=name)
        result['eligible'][name]=dict(n=len(part),complete=sum(r['complete'] for r in part),
            desklibClipped=sum(r['desklib_clip'] for r in part),lucaClipped=sum(r['luca_clip'] for r in part))
    refs={}
    for name in ['abstract','body','short']:
        points=select(rows,set=name)
        group=pairing(points,2) if name=='abstract' else select(points,complete=True)
        cal=[r for r in group if r['part']=='cal' and r['origin'] in ORIG]
        ref=refs[name]=thresholds(cal,ABSTRACT if name=='abstract' else METHODS)
        result.setdefault('calibration',{})[name]={e:{k:rate(int(decisions(cal,e,config[k]).sum()),len(cal)) for k in ['p05','p01']} for e,config in ref.items()}
        if name=='abstract':
            for p,key in [(group,'unclipped'),(points,'full')]:
                test=select(p,part='quantum')
                result[key]['quantum']=evaluate(select(test,origin='original'),select(test,origin='gpt-3.5-0301'),ref)
        else:
            for source in ('gpt-3.5-turbo','gemini-2.0-flash'):
                h=select(group,origin='arxiv',part='test')
                g=select(group,origin=source,part='test')
                result['unclipped'][name+'-'+source]=evaluate(h,g,ref,paired=False)
                if len(group)!=len(points):
                    result['full'][name+'-'+source]=evaluate(select(points,origin='arxiv',part='test'),select(points,origin=source,part='test'),ref,paired=False)
    stress=select(rows,set='stress')
    result['stress']={k:short_tests(stress,ref) for k,ref in refs.items()}
    result['combo']=short_tests(select(rows,set='combo'),{e:refs['body'][e] for e in ABSTRACT})
    for full in (False,True):
        revised=pairing(select(rows,set='revised'),3,full)
        key='full' if full else 'unclipped'
        for name in ['art','agt']:
            result[key]['scihra-'+name]=evaluate(select(revised,origin='hgt'),select(revised,origin=name),refs['abstract'],boot=not full)
        if not full:
            for field in ['cond-mat','nlin','astro-ph']:
                fieldRows=select(revised,domain=field)
                result[key]['scihra-'+field]=evaluate(select(fieldRows,origin='hgt'),select(fieldRows,origin='art'),refs['abstract'],boot=False)
    mixture=pairing(select(rows,set='mix'),9)
    result['trajectory']=series(mixture,refs['abstract'])
    spans=[r for r in rows if r['set']=='span' and r['complete']]
    result['localization']=localization(spans,refs['short'])
    result['abstractMaskChanges']=sum(r['set']=='abstract' and r['old']!=r['coverage'] for r in rows)
    if not write:assert json.loads((ROOT/'lib/budgets.json').read_bytes())==refs
    if write:
        dump(ROOT/'lib/budgets.json',refs)
        dump(OUT/'metrics.json',result)
    return result

def print_table(result):
    print('panel   method    fpr %   tpr %   auc   (eligible original, generated)')
    for name,methods in result['unclipped'].items():
        for e,row in methods.items():
            x=row['p05']
            print(name,e,'%.2f %.2f %.4f'%(100*x['fpr'][2],100*x['tpr'][2],row['auc'][0]),x['fpr'][1],x['tpr'][1])
    print('Stress (60)',result['stress']['short'])

def reload(path):
    with gzip.open(path,'rt',encoding='utf8') as f:
        rows=list(csv.DictReader(f))
    for r in rows:
        for key in list(r):
            if not r[key]:del r[key]
            elif key=='complete':r[key]=r[key]=='True'
            elif key in ['n','y','tokens','luca_clip','desklib_clip']:r[key]=int(r[key])
            elif key in ['old',*METHODS]:r[key]=float(r[key])
    return rows

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    if sys.argv[1]=='--cached':
        scores=reload(OUT/'scores.csv.gz')
        ref=json.loads((OUT/'metrics.json').read_text(encoding='utf8'))
        for r in scores:
            for e in ['luca','desklib']:
                r[e+'_ms']=r[e+'_setup']=0
        result=summary(scores,False)
        assert all(ref[k]==v for k,v in result.items() if k!='timing')
        print('Cached performance reproduced')
    else:
        folder=Path(sys.argv[1])
        scores=merged(folder)+merged(folder/'extra')
        ledger(scores)
        result=summary(scores)
    print_table(result)
