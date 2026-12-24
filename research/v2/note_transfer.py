"""Scope stress test on archived 120-word prose from other generators."""
from pathlib import Path
from collections import Counter
import argparse,gzip,json,subprocess,tempfile
import numpy as np
from instrument_lock import EXTRA,validate_fixed,read,fingerprint,save,HERE
from snap_scores import archived,windows,PARTS
from snap_eval import FORMS,group,available,TASKS,SEED
from measure import rate,auc,bootstrap,load,thresholds

RAW=EXTRA/'transfers.json.gz'
REPORT=EXTRA/'transfer-analysis.json'
ROLES=('introduction','figure')
def subjects(part):
    return [s for s in archived(part) if not s['excluded'] and s['register']=='prose' and available(s,120)]

def raw(data,d,check):
    required={k:{available(s,120)['hash'] for s in v} for k,v in data.items()}
    if d:
        scores={}
        with tempfile.TemporaryFile() as f:
            for k in PARTS:
                for r in load(windows(d,k)):
                    if r['id'] not in required[k]:continue
                    from hashlib import sha256
                    assert r['id']==sha256(r['text'].encode()).hexdigest()
                    f.write(json.dumps(r).encode()+b'\n')
            f.seek(0)
            z=subprocess.run(['node',str(HERE/'note-transfer.cjs')],stdin=f,stdout=subprocess.PIPE,check=True)
            for line in z.stdout.splitlines():
                k,a,b=json.loads(line)
                assert k not in scores
                scores[k]=[a,b]
        if RAW.is_file() or check:
            assert scores==json.loads(gzip.decompress(RAW.read_bytes()))
        else:
            with RAW.open('xb') as f:f.write(gzip.compress(json.dumps(scores,separators=(',',':')).encode(),mtime=0))
    scores=json.loads(gzip.decompress(RAW.read_bytes()))
    assert set(scores)==required['test']|required['validation']
    assert not required['test']&required['validation']
    for rows in data.values():
        for s in rows:
            c=available(s,120)
            c['values'].update(dict(zip(ROLES,scores[c['hash']],strict=True)))
    return scores

def run(d,check):
    ref=validate_fixed()['calibration']
    data={k:subjects(k) for k in PARTS}
    scores=raw(data,d,check)
    out=dict(scores=fingerprint(scores),panels={})
    for form in FORMS:
        a=[s for s in data['validation'] if s['label']==0 and s['form']==form]
        assert len(a)==len({s['paper'] for s in a})
        test=[s for s in data['test'] if s['form']==form]
        assert not {r['paper'] for r in a}&{r['paper'] for r in test}
        methods=['contrast','cross',*ROLES]
        row=out['panels'][form]=dict(n=len(a),tasks={},validation=fingerprint([s['id'] for s in a]))
        cuts=thresholds([available(r,120)['values'] for r in a],methods)
        row['cuts']={k:{p:v[p] for p in ('p05','p01')} for k,v in cuts.items()}
        for task in TASKS:
            h,g,_=group(test,120,task)
            z=row['tasks'][task]=dict(originals=len(h),drafts=len(g),methods={},sources={},
                 ids=fingerprint([[s['id'] for s in r] for r in (h,g)]))
            if not h or not g:continue
            for method in methods:
                x,y=[np.array([available(s,120)['values'][method] for s in r]) for r in (h,g)]
                rec=z['methods'][method]=dict(auc=bootstrap(x,y,task=='generated',1000))
                options={'validation':row['cuts'][method]}
                if method in ROLES:options['originalScale']=ref[method]['methods']['note']['common']
                for key,cut in options.items():
                    rec[key]={}
                    for p,t in cut.items():
                        f=x>t;flags=y>t
                        rec[key][p]=dict(fpr=rate(int(f.sum()),len(f)),tpr=rate(int(flags.sum()),len(flags)))
                for model in sorted({s['model'] for s in g}):
                    idx=[i for i,s in enumerate(g) if s['model']==model]
                    r=z['sources'].setdefault(model,{})
                    r[method]=rate(int((y[idx]>row['cuts'][method]['p05']).sum()),len(idx))
            print(form,task,len(h),len(g),{k:round(t['auc'][0],3) for k,t in z['methods'].items()},flush=True)
    save(REPORT,out,check)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',nargs='?',type=Path)
    p.add_argument('--cached',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.cached==bool(a.path):p.error('Specify cache path or --cached')
    run(a.path,a.cached or a.check)
