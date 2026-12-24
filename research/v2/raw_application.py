"""Re-evaluate exactly the archived identities from unprocessed source drafts."""
from pathlib import Path
import sys, json, gzip, subprocess
from measure import HERE,OUT,bootstrap,dump,rate
from editing import arxiv,polishing,digest
from editing_eval import choose,limit,ci
from strict_eval import read

def run(d):
    with gzip.open(OUT/'editing-scores.jsonl.gz','rt',encoding='utf8') as f:
        rows=[x for line in f if (x:=json.loads(line))['set']!='mixset' and x['clean'] and x['complete']]
    papers={x['paper']:x for x in rows if x['origin']=='original'}
    panels={}
    samples={}
    for tag,src in [('generated','gen'),('structure_and_organization','gen'),('grammar_and_mechanics','gen'),('major','apt'),('minor','apt')]:
        available=[x for x in rows if x['set']==src and (x['part']=='generated' if tag=='generated' else x.get('operation')==tag)]
        chosen=choose(available)
        ids=sorted(papers.keys()&chosen.keys())
        panels[tag]=[(papers[i]['id'],chosen[i]['id']) for i in ids]
        for k in ids:
            for r in (papers[k],chosen[k]):samples[r['id']]=r
    assert [len(v) for v in panels.values()]==[997,195,195,51,51]
    cache=OUT/'raw-scores.jsonl.gz'
    if d=='--cached':
        with gzip.open(cache,'rt',encoding='utf8') as f:processed=[json.loads(line) for line in f]
    else:
        data=[]
        for r in list(arxiv(Path(d),{}))+list(polishing(Path(d),{})):
            k=r['paper']+'-'+r['origin']+'-abstract-0'
            if k in samples:data.append(dict(id=k,text=r['text']))
        assert len(data)==len(samples)
        result=subprocess.run(['node',str(HERE/'raw-application.cjs')],input=b'\n'.join(json.dumps(r).encode() for r in data),check=True,stdout=subprocess.PIPE)
        processed=[json.loads(b) for b in result.stdout.splitlines()]
        for r,v in zip(data,processed,strict=True):assert v['id']==r['id'] and v['rawHash']==digest(r['text'])
        cache.write_bytes(gzip.compress(result.stdout,mtime=0))
    by={x['id']:x for x in processed}
    assert by.keys()==samples.keys()
    result={}
    for tag,pairs in panels.items():
        a,b=zip(*[(by[i],by[j]) for i,j in pairs])
        rec=result[tag]=dict(requested=len(pairs),eligibleOriginals=sum('rank' in r for r in a),
             eligibleVariants=sum('rank' in r for r in b),artifactOriginals=sum(r['artifact'] for r in a),
             artifactVariants=sum(r['artifact'] for r in b))
        for name,clean in [('regular',False),('sensitivity',True)]:
            group=[(u,v) for u,v in zip(a,b) if 'rank' in u and 'rank' in v and (not clean or not (u['artifact'] or v['artifact']))]
            import numpy as np
            n=len(group)
            panel=rec[name]=dict(n=n,changedInputs=sum(r['viewHash']!=samples[r['id']]['hash'] for p in group for r in p),methods={})
            for m in ['rank','shift','combined']:
                x,y=[np.array([p[j][m] for p in group]) for j in [0,1]]
                stats=panel['methods'][m]=dict(auc=bootstrap(x,y,True))
                for budget in ['p05','p01']:
                    t=limit(m,budget,True,0)
                    hits=y>t
                    base=np.array([p[1]['rank']>limit('rank',budget,True,0) for p in group])
                    stats[budget]=dict(fpr=rate(int((x>t).sum()),n),tpr=rate(int(hits.sum()),n),
                        gain=ci(hits.astype(int)-base.astype(int)))
            print(tag,name,n,*[m+' %.1f/%.1f'%(100*z['p05']['fpr'][2],100*z['p05']['tpr'][2]) for m,z in panel['methods'].items()])
    if d=='--cached':assert read('raw-application.json')==result
    else:dump(OUT/'raw-application.json',result)
if __name__=='__main__':run(sys.argv[1])
