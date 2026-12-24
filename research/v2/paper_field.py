"""Deployment bridge for the pre-registered aggregate and each individual runtime.
Only the matched, complete-window sample supplies the aggregate cutoffs.
Evaluate the shipping single-engine pipeline separately with its own clipping.
"""
from collections import defaultdict
import sys,json
from paper_eval import readgz,read,ROLES,METHODS,BUDGETS,tally
from measure import OUT,ROOT,dump,rate

def usable(r,method):
    return method=='quick' or not r[method+'_clip']

def eligible(role,n,k):
    return (k>=5 and n>=600) if role=='paper' else (k>=2 and n>=150)

def bridge():
    views=readgz('paper-views.jsonl.gz')
    scores=readgz('paper-scores.jsonl.gz')
    summary=read('paper-summary.json')
    thresholds=summary['cutoffs']
    dropped={v['paper'] for v in views if any(v['overlap'].values())}
    bypaper=defaultdict(list)
    for r in scores:
        if r['paper'] not in dropped:bypaper[r['paper'],r['origin']].append(r)
    entries={}
    for group in ('strict','physics2','physics1','idm-original','idm-reworded','idm-generated'):
        candidates=[v for v in views if v['paper'] not in dropped and (v['part']==group or v['part']+'-'+v['origin']==group)]
        assert candidates and all(v['part']!='idm' or group.startswith('idm') for v in candidates)
        for role in ROLES:
            if role=='figure' and group.startswith('idm'):continue
            for method in METHODS:
                for domain in ('physics','general'):
                    tag=method+'-'+domain
                    records=[]
                    for v in candidates:
                        rows=bypaper[v['paper'],v['origin']]
                        def selected(x):
                            if role=='introduction':return x['kind']=='introduction'
                            if role=='figure':return (x.get('role') or '').startswith('figure')
                            return True
                        subset=[x for x in rows if selected(x) and usable(x,method)]
                        if not eligible(role,sum(x['n'] for x in subset),len(subset)):continue
                        s=tally(subset,method,domain)
                        records.append(s)
                    if not records:continue
                    n=len(records)
                    panel=entries.setdefault(role,{}).setdefault(tag,{})
                    for p in BUDGETS:
                        limit=thresholds[role]['estimates'].get(tag,{}).get(p,{}).get('fraction')
                        rec=panel.setdefault(p,{'threshold':limit,'calibration':thresholds[role]['n'],'samples':{}})
                        rec['samples'][group]=dict(available=len(candidates),eligible=n,
                            any=rate(sum(r[p]['hits']>0 for r in records),n),
                            aggregate=None if limit is None else rate(sum(r[p]['fraction']>limit for r in records),n))
    return entries

def public(records):
    import copy
    data=copy.deepcopy(records)
    for methods in data.values():
        for metrics in methods.values():
            for setting in metrics.values():
                setting['historical']=setting.pop('samples')['strict']
    return data

if __name__=='__main__':
    entries=bridge()
    for path,data in ((OUT/'paper-runtime.json',entries),(ROOT/'lib/paper-reference.json',public(entries))):
        if '--check' in sys.argv:assert json.loads(path.read_bytes())==data
        else:dump(path,data)
    for role,methods in entries.items():
        for key,item in methods.items():
            if not key.endswith('-physics'):continue
            r=item['p05']
            c=r['samples']['strict']
            print(role,key,r['calibration'],r['threshold'],c['any'][:2],c['aggregate'] and c['aggregate'][:2])
