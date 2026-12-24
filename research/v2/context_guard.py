"""Independent role transfer of per-document context maxima."""
from pathlib import Path
import json
import gzip
import subprocess
import sys
from measure import ROOT,HERE,OUT,dump,load,thresholds,rate
from validation import join
from context_eval import views,getmax,methods,trial
from strict_eval import read

def prepare(d):
    data=[]
    for folder,part in [('verified','physics1'),('strict','strict')]:
        data.extend(dict(set=part,paper=x['paper'],part='v0',origin='base',text=x['text'],gold=[],novel=False)
            for x in load(d/folder/'windows.jsonl') if x['origin']=='abstract' and x['part']==part)
    payload=b'\n'.join(json.dumps(r).encode() for r in data)
    result=subprocess.run(['node',str(HERE/'contexts.cjs')],input=payload,stdout=subprocess.PIPE,check=True)
    rows=[json.loads(b) for b in result.stdout.splitlines()]
    skipped=[r['paper'] for r in rows if 'skip' in r]
    print(len(data),'abstracts',len(skipped),'outside size range',len(rows)-len(skipped),'scored units')
    out=d/'context-check'/'windows.jsonl'
    out.parent.mkdir(exist_ok=True)
    content=b''.join(json.dumps(r,ensure_ascii=False).encode()+b'\n' for r in rows if 'skip' not in r)
    if out.exists() and out.read_bytes()!=content:raise ValueError('Use a new directory for changed data')
    out.write_bytes(content)

def docs(name):
    with gzip.open(OUT/name,'rt',encoding='utf8') as f:return views([json.loads(l) for l in f])

def main(folder):
    archive='context-check-scores.jsonl.gz'
    cached=folder=='--cached'
    if not cached:
        rows=join(Path(folder)/'context-check')
        (OUT/archive).write_bytes(gzip.compress(b''.join(json.dumps(r,separators=(',',':')).encode()+b'\n' for r in rows),mtime=0))
    units=docs(archive)
    prior=docs('contexts-scores.jsonl.gz')
    out={}
    exclusions=read('strict-overlap.json')['exclusions']
    cal=[u for k,u in units.items() if k[0]=='physics1' and k[1] not in read('physics-overlap.json')]
    assert len(cal)>=100
    old=read('context-reference.json')
    bounds={}
    refs={}
    for view in ['whole','coarse','dense']:
        names=methods(view)
        new=thresholds([{m:max(z[m] for z in v[view]) for m in names} for v in cal],names)
        refs[view]=new
        bounds[view]={m:{p:max(old[view][m][p],new[m][p]) for p in ('p05','p01')} for m in names}
    out['cal']=len(cal)
    out['thresholds']=bounds
    out['domains']={}
    for domain,data in [('broad',[v for k,v in prior.items() if k[0]=='physics']),
        ('strict',[v for k,v in units.items() if k[0]=='strict']),
        ('screened',[v for k,v in units.items() if k[0]=='strict' and k[1] not in exclusions])]:
        panel=out['domains'][domain]={}
        n=sum(x['n'] for x in data)
        assert len({x['paper'] for x in data})==len(data)
        for view,settings in bounds.items():
            for m,cfg in settings.items():
                a=getmax(data,view,m)
                rec=panel[view+'-'+m]={}
                for key in ('p05','p01'):
                    rec[key]={}
                    for name,t in [('unadjusted',old[view][m][key]),('guarded',cfg[key])]:
                        k=int((a>t).sum())
                        rec[key][name]=dict(rate=rate(k,len(a)),perK=1000*k/n)
                if domain=='screened':print(domain,view,m,len(a),'%.2f -> %.2f'%tuple(100*rec['p05'][q]['rate'][2] for q in ('unadjusted','guarded')))
    out['panels']={}
    base={k[1]:v for k,v in prior.items() if k[0]=='test' and k[2]=='base'}
    for name,source in [('initial','gpt-5.4'),('new-papers','gemini-2.5-flash')]:
        parts=['v1','v4','v8']
        ids=[p for p in sorted(base) if all(('test',p,source,q) in prior for q in parts) and
            (name=='initial' or (base[p]['novel'] and not base[p]['overlap']))]
        result=out['panels'][name]=dict(n=len(ids))
        for part in parts:
            result[part]=trial([base[p] for p in ids],[prior['test',p,source,part] for p in ids],bounds,True)
            print(name,len(ids),part,[(k,round(v['p05']['fpr'][2]*100,1),round(v['p05']['tpr'][2]*100,1)) for k,v in result[part].items() if k.endswith('luca')])
    app={v:{m:{'general':{k:old[v][m][k] for k in ('p05','p01','n')},'physics':{k:refs[v][m][k] for k in ('p05','p01','n')}} for m in methods(v)} for v in bounds}
    for path,data in [(OUT/'context-guard.json',out),(ROOT/'lib/context-thresholds.json',app)]:
        if cached:assert json.loads(path.read_text(encoding='utf8'))==data
        else:dump(path,data)

if __name__=='__main__':
    if '--prepare' in sys.argv:prepare(Path(sys.argv[1]))
    else:main(sys.argv[1])
