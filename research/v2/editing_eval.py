"""Recompute paired origin and editing-transfer measures from a no-prose score ledger."""
from collections import Counter
from pathlib import Path
import gzip
import json
import sys
import numpy as np
from measure import OUT,ROOT,dump,rate,bootstrap,auc,reload
from validation import join,REF
from strict_eval import read
from shift_scores import insert,loadshift
from editing import digest

AP=['rank','shift','combined','desklib','luca']
BP=['rank','contrast','desklib','luca']
G=json.loads((ROOT/'lib/physics-guard.json').read_bytes())
P=read('phrase-settings.json')

def limit(m,p,guard,size):
    if size:return REF['short' if size==60 else 'body'][m][p]
    if m in ('shift','combined'):
        plain=P['base'][m][p]
        return max(plain,P['physics'][m][p]) if guard else plain
    plain=REF['abstract'][m][p]
    return max(plain,G['abstract0'][m][p]) if guard else plain

def ci(delta):
    rng=np.random.default_rng(20261223)
    vals=delta[rng.integers(len(delta),size=(1500,len(delta)))].mean(axis=1)
    return [float(delta.mean()),*np.quantile(vals,[.025,.975]).tolist()]

def choose(rows):
    # A cell carries at most one version per original. This policy never sees a detector value.
    best={}
    for x in rows:
        h=digest('panel:'+x['id'])
        if x['paper'] not in best or h<best[x['paper']][0]:best[x['paper']]=(h,x)
    return {k:x for k,(h,x) in best.items()}

def pair_results(h,g,size,full,scientific=True):
    assert len(h)==len(g)>0 and [x['paper'] for x in h]==[x['paper'] for x in g]
    methods=BP if size else AP
    result={}
    for m in methods:
        a,b=[np.array([r[m] for r in points]) for points in [h,g]]
        rec=result[m]={}
        if scientific:rec['auc']=bootstrap(a,b,True) if full else [auc(a,b)]
        for p in ['p05','p01']:
            for guard in ([False] if size else [False,True]):
                t=limit(m,p,guard,size)
                left,right=a>t,b>t
                cell=rec[('physics-' if guard else 'general-')+p]=dict(cutoff=t,
                    before=rate(int(left.sum()),len(a)),after=rate(int(right.sum()),len(b)),
                    beforePerK=1000*int(left.sum())/sum(x['n'] for x in h),
                    lost=int((left&~right).sum()),gained=int((~left&right).sum()))
                if full and m in ('shift','combined') and guard and p=='p05':
                    base=limit('rank',p,guard,size)
                    cell['detectionGain']=ci(right.astype(int)-np.array([x['rank']>base for x in g],dtype=int))
                    cell['originalGain']=ci(left.astype(int)-np.array([x['rank']>base for x in h],dtype=int))
    return result

def report(rows,clean):
    out={}
    for src in ('apt','gen','mixset'):
        rec=out[src]={}
        for n in ([0] if src!='mixset' else [60,120]):
            available=[x for x in rows if x['set']==src and x['size']==n]
            eligible=[x for x in available if x['complete'] and (not clean or x['clean'])]
            originals={x['paper']:x for x in eligible if x['origin']=='original'}
            other=[x for x in eligible if x['origin']!='original']
            rec[str(n)]=dict(units=len(available),clipped=sum(not x['complete'] for x in available),eligible=len(eligible),
                             originalCount=len(originals),versions=len(other),comparisons={})
            by=rec[str(n)]['comparisons']
            def panel(tag,items,full=True,scientific=True):
                selected=choose(items)
                ids=sorted(originals.keys()&selected.keys())
                if not ids:return
                h=[originals[k] for k in ids]
                g=[selected[k] for k in ids]
                ratios=[float(x['ratio']) for x in g if x.get('ratio') is not None]
                sampleKey=digest('\n'.join(x['id'] for x in g))
                val=by[tag]=dict(items=len(items),paired=len(g),pairHash=sampleKey,
                    methods=pair_results(h,g,n,full and clean,scientific))
                if ratios:val['ratios']=np.quantile(ratios,[.25,.5,.75]).tolist()
                if clean and tag in ['generated','grammar_and_mechanics','structure_and_organization','1','75','major','MGT_polish_sentence','MGT_polish_token']:
                    setting='physics-p05' if not n else 'general-p05'
                    print(src,n,tag,len(g),' | '.join(m+' %.1f/%.1f'%(x[setting]['before'][2]*100,x[setting]['after'][2]*100) for m,x in val['methods'].items()),flush=True)
            if src=='gen':
                generated=[x for x in other if x['part']=='generated']
                edits=[x for x in other if x['part']=='edited']
                panel('generated',generated)
                panel('edited',edits)
                for model in sorted(set(x['stream'] for x in generated)):
                    panel('generation-'+model,[x for x in generated if x['stream']==model])
                for value in [30,50,70]:panel('target-'+str(value),[x for x in edits if x['target']==value])
                for op in sorted(set(x['operation'] for x in edits)):
                    subset=[x for x in edits if x['operation']==op]
                    panel(op,subset)
                    for value in [30,50,70]:
                        panel(op+'-'+str(value),[x for x in subset if x['target']==value],False)
                    for model in sorted(set(x['stream'] for x in subset)):
                        panel(op+'-'+model,[x for x in subset if x['stream']==model],False)
            else:
                if src=='apt':panel('all',other)
                for op in sorted(set(x['operation'] for x in other)):
                    subset=[x for x in other if x['operation']==op]
                    panel(op,subset,True,src=='apt')
                    if src=='apt':
                        for ed in sorted(set(x['stream'] for x in subset)):
                            panel(op+'-'+ed,[x for x in subset if x['stream']==ed],False)
    return out

def existing(idx):
    normal=P['normal']
    result={}
    def negative(name,rows,tag):
        rows=insert(rows,idx,tag,normal)
        rec=result[name]={}
        for m in AP:
            entry=rec[m]={}
            for p in ['p05','p01']:
                for guard in [True,False]:
                    bound=limit(m,p,guard,0)
                    k=sum(r[m]>bound for r in rows)
                    entry[('physics-' if guard else 'general-')+p]=dict(rate=rate(k,len(rows)),perK=1000*k/sum(r['n'] for r in rows))
    with gzip.open(OUT/'strict-scores.jsonl.gz','rt') as f:
        bad=set(read('strict-overlap.json')['exclusions'])
        negative('strict',[x for l in f if (x:=json.loads(l))['origin']=='abstract' and x['complete'] and 80<=x['n']<=360 and x['paper'] not in bad],'strict')
    negative('historical',[r for r in read('physics-scores.json') if r['origin']=='abstract' and r['part']=='physics2' and r['complete'] and 80<=r['n']<=360],'physics')
    ledger=reload(OUT/'scores.csv.gz')
    for dataset,base,target,tag in [('abstract','original','gpt-3.5-0301','archive'),('revised','hgt','art','drafts'),('revised','hgt','agt','drafts')]:
        raw=[x for x in ledger if x['set']==dataset and (dataset!='abstract' or x['part']=='quantum')]
        groups={x['id' if dataset=='abstract' else 'paper'] for x in raw if not x['complete']}
        for x in raw:
            if dataset=='abstract':x['paper']=x['id']
        matched=Counter(x['paper'] for x in raw)
        subset=[x for x in raw if x['paper'] not in groups and matched[x['paper']]==(2 if dataset=='abstract' else 3)]
        valid=insert(subset,idx,tag,normal)
        a,b=[{x['paper']:x for x in valid if x['origin']==t} for t in (base,target)]
        ids=sorted(a.keys()&b.keys())
        result[target]=dict(n=len(ids),methods=pair_results([a[p] for p in ids],[b[p] for p in ids],0,True))
    return result

def decide(result):
    by=result['screened']['gen']['0']['comparisons']
    negatives=result['other']['strict']
    stats={}
    for m in ('combined','shift'):
        def c(tag):return by[tag]['methods'][m]['physics-p05']
        gain=c('generated')['detectionGain']
        change=c('structure_and_organization')['detectionGain']
        grammar=c('grammar_and_mechanics')['detectionGain']
        fp=c('generated')['originalGain']
        transfer=negatives[m]['physics-p05']['rate'][2]-negatives['rank']['physics-p05']['rate'][2]
        ok=gain[1]>0 and change[0]>0 and grammar[0]>=0 and fp[0]<=.01 and transfer<=.01
        stats[m]=dict(generated=gain,structure=change,grammar=grammar,falseOriginal=fp,strictDifference=transfer,passGate=bool(ok))
        print('Acceptance',m,stats[m])
    return stats

def main(d):
    cached=d=='--cached'
    archive=OUT/'editing-scores.jsonl.gz'
    idx=loadshift()
    if cached:
        with gzip.open(archive,'rt',encoding='utf8') as f:rows=[json.loads(l) for l in f]
    else:
        rows=join(Path(d)/'editing')
        assert len(rows)==read('editing-input.json')['windows']
        archive.write_bytes(gzip.compress(b''.join(json.dumps(r,separators=(',',':')).encode()+b'\n' for r in rows),mtime=0))
    insert([r for r in rows if r['set'] in ('gen','apt')],idx,'editing',P['normal'])
    result={'other':existing(idx),'screened':report(rows,True),'unfiltered':report(rows,False)}
    result['decision']=decide(result)
    path=OUT/'editing.json.gz'
    if cached:
        with gzip.open(path,'rt',encoding='utf8') as f:assert result==json.load(f)
    else:
        path.write_bytes(gzip.compress(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),mtime=0))
        small={'other':result['other'],'decision':result['decision']}
        for src in ('gen','apt','mixset'):
            small[src]={}
            for key,sample in result['screened'][src].items():
                small[src][key]={tag:{'n':c['paired'],'stats':{m:dict(auc=v.get('auc'),**{k:v[k] for k in v if k.endswith('p05')}) for m,v in c['methods'].items()}}
                    for tag,c in sample['comparisons'].items() if tag in ('generated','edited','structure_and_organization','grammar_and_mechanics','fluency_and_flow','paraphrasing','concision','1','75','minor','major','MGT_polish_sentence','MGT_polish_token')}
        dump(OUT/'editing-summary.json',small)
if __name__=='__main__':main(sys.argv[1])
