"""Scientific papers with interspersed, independently labelled alterations."""
import sys,math,hashlib,json,gzip,statistics
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from measure import OUT,ROOT,rate,thresholds,auc,dump
from validation import join,REF
from mixed import sha
GUARD=json.loads((ROOT/'lib/physics-guard.json').read_bytes())
CLASSIFIERS=('quick','desklib','luca')
BUDGETS=('p05','p01')
RULES=('single','local','relative')
NAMES=('original','synonym','paraphrase','summary')
SEED=20261223
R=1600
def load(bench):
    records=OUT/'mixed-scores.jsonl.gz'
    articles=json.loads(gzip.decompress((OUT/'mixed-articles.json.gz').read_bytes()))
    if bench is not None:
        rows=join(bench/'mixed')
        with records.open('wb') as file,gzip.GzipFile(fileobj=file,mode='wb',mtime=0) as stream:
            for r in rows:stream.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
    else:
        with gzip.open(records) as stream:rows=[json.loads(line) for line in stream]
    assert len({(a['part'],a['paper']) for a in articles})==len(articles)==2048
    assert len({r['id'] for r in rows})==len(rows)
    by=defaultdict(list)
    for r in rows:
        by[r['part'],r['paper']].append(r)
        assert sum(r['origin'])==r['n']
    dev={v['paper']:v for v in articles if v['part']=='dev'}
    duplicate=Counter()
    for a in articles:
        portion=by[a['part'],a['paper']]
        assert sum(x['n'] for x in portion)==a['compared']
        assert a['total']==sum(a['words'])
        if a['part']=='test' and a['paper'] in dev:
            assert a['digest']==dev[a['paper']]['digest'] and a['reused']
            duplicate['papers']+=1
            for p,q in zip(portion,by['dev',a['paper']],strict=True):
                assert p['hash']==q['hash'] and p['origin']==q['origin']
                duplicate['windows']+=1
                for m in CLASSIFIERS:
                    duplicate[m+'Different']+=raw(p,m)!=raw(q,m)
                    duplicate[m+'Flip']+=alert(p,m,'physics','p05')!=alert(q,m,'physics','p05')
        a['blocks']=[v for v in portion if v['complete']]
        a['sub']=[v for v in a['blocks'] if v['ref']=='body']
        order=lambda r:sha('control:'+str(a['paper'])+'-'+str(r['slot']))
        for v in a['sub']:v['order']=order(v)
        a['pos']=min((j for j,v in enumerate(a['sub']) if v['origin'][0]+v['origin'][1]==0),
                  key=lambda j:a['sub'][j]['order'],default=None)
        a['neg']=min((j for j,v in enumerate(a['sub']) if v['origin'][0]==v['n']),
                  key=lambda j:a['sub'][j]['order'],default=None)
        cnt=a['labels']
        a['mixed']=bool(cnt[0] and cnt[2]+cnt[3])
    return articles,dict(windows=len(rows),complete=sum(v['complete'] for v in rows),duplicates=dict(duplicate))

def raw(r,m):return r['raw'] if m=='quick' else r[m]
def alert(r,m,d,p):
    e=r['quick'] if m=='quick' else m
    t=REF[r['ref']][e][p]
    if d=='physics':t=max(t,GUARD.get(r['role'],{}).get(e,{}).get(p,t))
    return raw(r,m)>t

def interval(z):
    vals=z[1:]
    if not np.isfinite(z[0]) or not np.any(np.isfinite(vals)):return None
    return [float(z[0]),*np.nanquantile(vals,[.025,.975]).tolist()]
def summarize(group):
    subset=[r for a in group for r in a['blocks']]
    cnt=lambda key:np.array([a[key] for a in group]).sum(axis=0).tolist()
    return dict(papers=len(group),mixed=sum(a['mixed'] for a in group),
        originalOnly=sum(a['labels'][0]==a['supplied'] for a in group),supplied=cnt('labels'),prose=cnt('words'),
        windows=len(subset),words=np.array([r['origin'] for r in subset]).sum(axis=0).tolist(),
        compared=sum(r['n'] for r in subset),active=sum(bool(a['blocks']) for a in group),
        eligible=sum(len(a['sub'])>=5 for a in group),overlap={k:sum(a[k] for a in group) for k in ('reused','fitted','seen')})

def tally(blocks,alerts):
    # Ground-truth counts per article. Each row contributes exactly once.
    a=np.zeros(13,dtype=float)
    for b,hit in zip(blocks,alerts,strict=True):
        y=b['origin']
        a[:4]+=y
        if hit:a[4:8]+=y
        if y[0]==b['n']:a[8]+=hit
        if y[0]>0 and y[2]+y[3]:
            a[9]+=y[2]+y[3]
            a[10]+=y[0]
            if hit:
                a[11]+=y[2]+y[3]
                a[12]+=y[0]
    return a

def aggregate(rows):
    # Paper bootstrap on totals, not on repeated token labels.
    rows=np.asarray(rows,dtype=float)
    h,u,p,s,H,U,P,S,fp,bpos,bneg,bhit,bfalse=rows.sum(axis=0)
    counts=dict(words=[int(x) for x in (h,u,p,s)],flagged=[int(x) for x in (H,U,P,S)],
        originalAlerts=int(fp),falseWindowsPerK=float(fp*1000/h) if h else None,
        boundary=[int(x) for x in (bpos,bneg,bhit,bfalse)])
    totals=[rows.sum(axis=0,keepdims=True)]
    rng=np.random.default_rng(SEED)
    for _ in range(R//100):
        totals.append(rows[rng.integers(len(rows),size=(100,len(rows)))].sum(axis=1))
    h,u,p,s,H,U,P,S,fp,bpos,bneg,bhit,bfalse=np.vstack(totals).T
    with np.errstate(divide='ignore',invalid='ignore'):
        rates=dict(originalFP=H/h,synonym=U/u,paraphrase=P/p,summary=S/s,precision=(P+S)/(P+S+H),
          strictPrecision=(P+S)/(P+S+H+U),recall=(P+S)/(p+s),boundaryRecall=bhit/bpos,boundaryFP=bfalse/bneg)
    return dict(articles=len(rows),counts=counts,**{k:interval(v) for k,v in rates.items()}),rates

def shipped(group):
    output={}
    for m in CLASSIFIERS:
        modes=output[m]={}
        for domain in ('physics','general'):
            for p in BUDGETS:
                alerts=[[alert(b,m,domain,p) for b in a['blocks']] for a in group]
                values=[tally(a['blocks'],q) for a,q in zip(group,alerts)]
                sel=[i for i,a in enumerate(group) if a['mixed']]
                originals=[i for i,a in enumerate(group) if a['labels'][0]==a['supplied']]
                allrows=aggregate(values)[0]
                mixed=aggregate([values[i] for i in sel])[0]
                coverage=[sum(a['words'][j] for a in group) for j in (2,3)]
                allrows['recallIncludingSkippedProse']=sum(allrows['counts']['flagged'][2:])/sum(coverage)
                allrows['unchangedAny']=rate(sum(any(alerts[i]) for i in originals),len(originals))
                modes[domain+'-'+p]=dict(all=allrows,mixed=mixed)
    return output

def scores(blocks,m):
    points=[raw(r,m) for r in blocks]
    median=statistics.median(points)
    smoothed=[]
    for i,x in enumerate(blocks):
        linked=[j for j in (i-1,i+1) if 0<=j<len(blocks) and abs(blocks[j]['slot']-x['slot'])==1
            and blocks[j]['section']==x['section'] and blocks[j]['kind']==x['kind']]
        smoothed.append((2*points[i]+sum(points[j] for j in linked))/(2+len(linked)))
    return dict(single=points,local=smoothed,relative=[v-median for v in points])

def roc(a,b):
    # One clean and/or modified block per article. Missing arms remain missing
    # when a paper is resampled, retaining the coupling of both arms.
    n=len(a)
    rng=np.random.default_rng(SEED)
    def metric(h,g):
        h=h[np.isfinite(h)]
        g=g[np.isfinite(g)]
        return auc(h,g) if len(h) and len(g) else np.nan
    v=[metric(a,b)]
    for _ in range(1000):
        i=rng.integers(n,size=n)
        v.append(metric(a[i],b[i]))
    return interval(np.asarray(v))

def improve(cal,test):
    fit=[r for r in cal if len(r['sub'])>=5 and r['neg'] is not None]
    panel=[r for r in test if len(r['sub'])>=5]
    mix=[i for i,a in enumerate(panel) if a['mixed']]
    out=dict(cal=len(fit),test=len(panel),mixed=len(mix),methods={})
    if len(fit)<300:return out
    for m in CLASSIFIERS:
        refs=[{k:v[a['neg']] for k,v in scores(a['sub'],m).items()} for a in fit]
        cut=thresholds(refs,RULES)
        data=[scores(x['sub'],m) for x in panel]
        result=out['methods'][m]={}
        for name in RULES:
            g=result[name]={}
            ps=[r[name] for r in data]
            arm=lambda k:np.array([values[a[k]] if a[k]!=None else np.nan for a,values in zip(panel,ps)])
            h,e=arm('neg'),arm('pos')
            g['auc']=roc(h,e)
            for p in BUDGETS:
                th=cut[name][p]
                cells=[tally(panel[j]['sub'],[v>th for v in ps[j]]) for j in mix]
                met,boots=aggregate(cells)
                score=lambda v:rate(int(sum(v>th)),int(sum(np.isfinite(v))))
                g[p]=dict(cutoff=th,fp=score(h),tp=score(e),mixed=met)
                if p!='p05':continue
                if name=='single':base=boots;continue
                delta={k:interval(boots[k]-base[k]) for k in ('precision','recall','strictPrecision','originalFP')}
                lower=float(np.nanquantile((boots['recall']-base['recall'])[1:],.025/6))
                fp=g[p]['fp'][2]
                passed=bool(lower>0 and delta['recall'][1]>0 and delta['precision'][0]>0
                    and fp<=.06 and fp<=result['single'][p]['fp'][2]+.01)
                g['decision']=dict(delta=delta,adjustedLower=lower,passGate=passed)
    return out
def main(d):
    data,summary=load(d)
    select=lambda target,screen:[a for a in data if a['part']==target and (not screen or not any(a[k] for k in ('reused','fitted','seen')))]
    fit=select('dev',True)
    summary['calibration']=summarize(fit)
    for k,screen in [('screened',True),('unfiltered',False)]:
        test=select('test',screen)
        result=summary[k]=summarize(test)
        print(k,'papers',result['papers'],'mixed',result['mixed'],'prose',result['prose'],'compared',result['words'],flush=True)
        result['shipped']=shipped(test)
        result['candidates']=improve(fit,test)
        for m,run in result['shipped'].items():
            s=run['physics-p05']['mixed']
            print(m,*[f'{v}={s[v][0]:.4f}' for v in ('precision','recall','originalFP','paraphrase','summary')],flush=True)
        for m,run in result['candidates']['methods'].items():
            for key in RULES:
                r=run[key]['p05']
                print(m,key,'fp/tp',*[round(r[j][2],4) for j in ('fp','tp')],'P/R',*[round(r['mixed'][j][0],4) for j in ('precision','recall')],run[key].get('decision',{}).get('passGate'),flush=True)
    dest=OUT/'mixed-summary.json'
    if d is None or dest.exists():assert json.loads(dest.read_bytes())==summary
    else:dump(dest,summary)
if __name__=='__main__':main(None if sys.argv[1]=='--cached' else Path(sys.argv[1]))
