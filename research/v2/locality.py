"""Transfer and numerical checks for the optional neighboring-window view."""
import sys,json,hashlib,gzip
from collections import defaultdict
import numpy as np
from mixed_eval import scores
from paper_eval import readgz,read
from measure import rate,dump,ROOT,OUT

def key(s):return hashlib.sha256(s.encode()).hexdigest()

def historical(thresholds):
    views=readgz('paper-views.jsonl.gz')
    allowed={r['paper']:r['part'] for r in views if r['part'] in ('physics2','strict') and not any(r['overlap'].values())}
    groups=defaultdict(list)
    for row in readgz('paper-scores.jsonl.gz'):
        if row['paper'] not in allowed or row['ref']!='body' or row['desklib_clip']:continue
        row['slot']=int(row['id'].split('-')[-1])
        groups[row['paper']].append(row)
    result={}
    for part in ['physics2','strict']:
        papers=[k for k,v in allowed.items() if v==part]
        panel={k:groups[k] for k in papers if len(groups[k])>=5}
        idx={k:min(range(len(v)),key=lambda j:key('control:'+str(k)+'-'+str(v[j]['slot']))) for k,v in panel.items()}
        v={k:scores(a,'desklib') for k,a in panel.items()}
        n=sum(len(a) for a in panel.values())
        words=sum(r['n'] for a in panel.values() for r in a)
        result[part]=dict(papers=len(papers),eligible=len(panel),blocks=n,words=words)
        for mode,threshold in thresholds.items():
            result[part][mode]={}
            for p,t in threshold.items():
                hit={k:[x>t for x in v[k][mode]] for k in v}
                control=rate(sum(r[idx[k]] for k,r in hit.items()),len(panel))
                any_hit=rate(sum(any(h) for h in hit.values()),len(panel))
                fp=sum(sum(h) for h in hit.values())
                positive=sum(r['n'] for k,a in panel.items() for r,flag in zip(a,hit[k]) if flag)
                result[part][mode][p]=dict(control=control,any=any_hit,hit=fp,perThousand=1000*fp/words,highlighted=positive,share=positive/words)
    return result
def repeated(thresholds):
    paired=defaultdict(list)
    for row in readgz('mixed-scores.jsonl.gz'):
        if row['ref']=='body' and not row['desklib_clip']:paired[row['part'],row['paper']].append(row)
    keys=[k for phase,k in paired if phase=='test' and ('dev',k) in paired and len(paired[phase,k])>=5]
    out=dict(eligible=len(keys))
    for mode,threshold in thresholds.items():
        vals=[]
        for k in keys:
            a,b=paired['dev',k],paired['test',k]
            assert [r['hash'] for r in a]==[r['hash'] for r in b]
            vals.extend(zip(scores(a,'desklib')[mode],scores(b,'desklib')[mode]))
        x,y=np.array(vals).T
        z=np.abs(x-y)
        out[mode]=dict(blocks=len(x),diff=int(np.sum(z>0)),max=float(z.max()),median=float(np.median(z)),
            p95=float(np.quantile(z,.95)),flips={k:int(np.sum((x>t)!=(y>t))) for k,t in threshold.items()})
    return out
def keep(file,data):
    if file.exists() or '--check' in sys.argv:assert json.loads(file.read_bytes())==data
    else:dump(file,data)
if __name__=='__main__':
    q=read('mixed-summary.json')['screened']['candidates']
    options=[(name,stat) for name,v in q['methods'].items() for stat,item in v.items() if item.get('decision',{}).get('passGate')]
    assert options==[('desklib','local')]
    tests=q['methods']['desklib']
    th={m:{p:tests[m][p]['cutoff'] for p in ('p05','p01')} for m in ('single','local')}
    report=dict(calibration=q['cal'],cutoffs=th,transfer=historical(th),repeated=repeated(th))
    keep(OUT/'locality.json',report)
    print('Repeated',report['repeated'])
    ref=dict(calibration=q['cal'],cutoffs=th,measured={})
    for p in ('p05','p01'):
        hit=tests['local'][p]
        m=hit['mixed']
        ref['measured'][p]=dict(articles=m['articles'],control=hit['fp'],precision=m['precision'],strictPrecision=m['strictPrecision'],
              recall=m['recall'],paraphrase=m['paraphrase'],summary=m['summary'],boundary=m['boundaryRecall'],boundaryFP=m['boundaryFP'],
              historical=report['transfer']['strict']['local'][p])
        print(p,ref['measured'][p]['historical'])
    keep(ROOT/'lib/mixed-reference.json',ref)
