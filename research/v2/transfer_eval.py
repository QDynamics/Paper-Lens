"""Compare frozen signals on the role panels. All statistics use the same eligible groups."""
from pathlib import Path
import collections
import gzip
import json
import sys
import numpy as np
from measure import OUT,ROOT,rate,dump,bootstrap,auc
from validation import REF,join

GUARD=json.loads((ROOT/'lib/physics-guard.json').read_text(encoding='utf8'))
ENGINES=['rank','contrast','desklib','luca']
ROLES=('introduction60','introduction120','abstract0','conclusion120')
SOURCES=('idm','aig','ana')
ORIGINAL='original'
def panel(key):
    return 'abstract' if key=='abstract0' else 'short' if key.endswith('60') else 'body'

def methods(key):
    return [m for m in ENGINES if key!='abstract0' or m!='contrast']

def cutoff(key,engine,p,bound):
    base=REF[panel(key)][engine][p]
    if bound and key in GUARD:return max(base,GUARD[key][engine][p])
    return base

def scalar(values,t,n):
    count=int((values>t).sum())
    return dict(rate=rate(count,len(values)),perK=1000*count/n)

def pair_report(key,h,g,paired,full):
    assert h and g
    if paired:assert [x['paper'] for x in h]==[x['paper'] for x in g]
    result={'h':len(h),'g':len(g),'paired':paired,'methods':{}}
    den=sum(r['n'] for r in h)
    for m in methods(key)+['coverage']:
        x,y=[np.array([r[m] for r in grp]) for grp in (h,g)]
        record=result['methods'][m]=dict(auc=bootstrap(x,y,paired) if full else [auc(x,y)])
        if m=='coverage':
            record['legacy50']=dict(fpr=rate(sum(x>=50),len(x)),tpr=rate(sum(y>=50),len(y)),perK=1000*int(sum(x>=50))/den)
            continue
        for p in ['p05','p01']:
            for use in [False,True]:
                t=cutoff(key,m,p,use)
                a=scalar(x,t,den)
                record[('physics-' if use else 'general-')+p]=dict(t=t,fpr=a['rate'],perK=a['perK'],tpr=rate(sum(y>t),len(y)))
    return result

def paired(h,g,require=()):
    keys=sorted(set(h)&set(g))
    for extra in require:keys=[k for k in keys if k in extra]
    return [h[k] for k in keys],[g[k] for k in keys]

def grouped(rows):
    groups=collections.defaultdict(dict)
    for r in rows:
        key=r['section']+str(r['size'])
        group=groups[(r['set'],key,r['origin'])]
        assert r['paper'] not in group
        group[r['paper']]=r
    return groups

def story(by):
    out={}
    keys=['abstract0','introduction120','conclusion120']
    src=[by['idm',k,'original'] for k in keys]
    rev=[by['idm',k,'reworded'] for k in keys]
    common=sorted(set.intersection(*[set(d) for d in src+rev]))
    for e in ['quick','luca','desklib']:
        out[e]={}
        for domain in ['general','physics']:
            for budget in ['p05','p01']:
                record=out[e][domain+'-'+budget]={}
                for label,items in [('original',src),('reworded',rev)]:
                    bits=[]
                    for role,vals in zip(keys,items):
                        name=('rank' if role=='abstract0' else 'contrast') if e=='quick' else e
                        threshold=cutoff(role,name,budget,domain=='physics')
                        bits.append([vals[i][name]>threshold for i in common])
                    mask=np.asarray(bits,dtype=bool)
                    record[label]={key:rate(int(m.sum()),len(common)) for key,m in zip(keys,mask)}
                    record[label]['any']=rate(int(mask.any(axis=0).sum()),len(common))
                    record[label]['twoOrMore']=rate(int((mask.sum(0)>=2).sum()),len(common))
                    record[label]['byRevision']={}
                    for tag in sorted({items[0][i]['part'] for i in common}):
                        loc=np.asarray([items[0][i]['part']==tag for i in common])
                        record[label]['byRevision'][tag]=rate(int(mask[:,loc].any(axis=0).sum()),int(loc.sum()))
    return out

def summarize(rows,clean):
    by=grouped([r for r in rows if r['complete'] and (not clean or r['clean'])])
    results={}
    for role in ROLES:
        h=by['idm',role,ORIGINAL]
        g=by['idm',role,'generated']
        rev=by['idm',role,'reworded']
        a,b=paired(h,{k:x for k,x in rev.items() if x['edit']})
        results['idm-edit-'+role]=pair_report(role,a,b,True,clean)
        results['idm-draft-'+role]=pair_report(role,list(h.values()),list(g.values()),False,clean)
        if not clean:continue
        c,d=paired(h,{k:x for k,x in rev.items() if not x['edit']})
        results['idm-control-'+role]=pair_report(role,c,d,True,False)
        q,t=paired(h,{k:x for k,x in rev.items() if x['edit'] and x['domain']=='quant-ph'})
        results['idm-quant-'+role]=pair_report(role,q,t,True,True)
        if role.startswith('introduction'):
            other='introduction120' if role.endswith('60') else 'introduction60'
            q,t=paired(h,{k:x for k,x in rev.items() if x['edit']},[by['idm',other,ORIGINAL],by['idm',other,'reworded']])
            results['idm-length-'+role]=pair_report(role,q,t,True,True)
    for length in [60,120]:
        role='introduction'+str(length)
        h,b,c=[by['aig',role,z] for z in [ORIGINAL,'reworded','mixed']]
        for kind,version in [('edit',b),('mixed',c)]:
            x,y=paired(h,version,[b,c])
            results['aig-'+kind+'-'+role]=pair_report(role,x,y,True,clean)
            if clean:
                x,y=paired({k:r for k,r in h.items() if r['domain']=='Astrophysics and Astronomy'},version,[b,c])
                results['aig-astro-'+kind+'-'+role]=pair_report(role,x,y,True,True)
        key='figure'+str(length)
        data=list(by['ana',key,'expert'].values())
        rec=results['ana-'+key]=dict(h=len(data),methods={})
        for e in methods(key):
            rec['methods'][e]={}
            for p in ['p05','p01']:
                for use in [False,True]:
                    t=cutoff(key,e,p,use)
                    raw=np.array([x[e] for x in data])
                    fp=scalar(raw,t,length*len(data))
                    rec['methods'][e][('physics-' if use else 'general-')+p]=dict(t=t,fpr=fp['rate'],perK=fp['perK'])
    return results,story(by)

def main(folder):
    archive=OUT/'transfer-scores.jsonl.gz'
    cached=folder=='--cached'
    if cached:
        with gzip.open(archive,'rt',encoding='utf8') as f:rows=[json.loads(l) for l in f]
    else:
        rows=join(Path(folder)/'transfer')
        data=b''.join(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()+b'\n' for x in rows)
        archive.write_bytes(gzip.compress(data,mtime=0))
    inp=json.loads((OUT/'transfer-input.json').read_text(encoding='utf8'))
    assert len(rows)+sum(inp['skipped'].values())==inp['totalExcerpts']
    results={'n':len(rows),'complete':sum(r['complete'] for r in rows),'clean':sum(r['clean'] and r['complete'] for r in rows)}
    for k,clean in [('all',False),('screened',True)]:
        out,story_report=summarize(rows,clean)
        results[k]=out
        results[k+'-article']=story_report
    for name,z in results['screened'].items():
        print(name,z['h'],z.get('g',''), ' '.join(m+' %.1f/%.1f'%(100*rec['physics-p05']['fpr'][2],100*rec['physics-p05'].get('tpr',[0,0,0])[2])
              for m,rec in z['methods'].items() if m!='coverage'))
    path=OUT/'transfer.json'
    if cached:
        assert results==json.loads(path.read_text(encoding='utf8'))
        print('Transfer statistics reproduced')
    else:dump(path,results)

if __name__=='__main__':main(sys.argv[1])
