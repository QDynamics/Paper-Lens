"""Abstract-level error control and location with overlap used only for context."""
import collections
import gzip
import json
from pathlib import Path
import sys
import numpy as np
from measure import ROOT,OUT,dump,bootstrap,rate,thresholds
from validation import join,papercis

def views(rows):
    # One document unit with three readings, whose target intervals partition its tokens.
    docs={}
    for r in rows:
        k=(r['set'],r['paper'],r['origin'],r['part'])
        if k not in docs:docs[k]={'whole':[],'coarse':[],'dense':[],'complete':True}
        u=docs[k]
        if r['span']==-1:u['whole'].append(dict(r,words=r['n']))
        else:
            u['dense'].append(r)
            if r['coarseWords']:u['coarse'].append(dict(r,words=r['coarseWords'],y=r['coarseY']))
        u['complete']&=r['complete']
    for unit in docs.values():
        a,=unit['whole']
        unit['paper']=a['paper']
        unit['overlap']=a['overlap']
        unit['novel']=a['novel']
        unit['n']=a['n']
        for k in ['coarse','dense']:
            assert sum(x['words'] for x in unit[k])==a['n']
            assert sum(x['y'] for x in unit[k])==a['y']
    return {k:v for k,v in docs.items() if v['complete']}

def getmax(units,view,m):
    return np.array([max(x[m] for x in u[view]) for u in units])

def methods(view):
    return ['rank','desklib','luca']+([] if view=='whole' else ['contrast'])

def detection(a,b,thr):
    return {'fpr':rate(int((a>thr).sum()),len(a)),'tpr':rate(int((b>thr).sum()),len(b))}

def location(units,view,m,thr,uncertainty):
    collection=[]
    for u in units:
        matched=[x for x in u[view] if x[m]>thr]
        collection.append(dict(paper=u['paper'],gold=u['whole'][0]['y'],n=u['n'],
            tp=sum(x['y'] for x in matched),fp=sum(x['words']-x['y'] for x in matched)))
    out={k:sum(x[k] for x in collection) for k in ('tp','fp','gold','n')}
    if uncertainty:out.update(papercis(collection))
    else:
        denom=out['tp']+out['fp']
        out.update(precision=[out['tp']/denom] if denom else None,recall=[out['tp']/out['gold']] if out['gold'] else None)
    out['fpTokensPerK']=1000*out['fp']/out['n']
    return out

def trial(h,g,reference,uncertainty):
    out={}
    assert all(x['paper']==y['paper'] for x,y in zip(h,g,strict=True))
    for view,configs in reference.items():
        for m,cfg in configs.items():
            a,b=getmax(h,view,m),getmax(g,view,m)
            key=view+'-'+m
            rec=out[key]={}
            from measure import auc
            rec['auc']=bootstrap(a,b,True) if uncertainty else [auc(a,b)]
            for budget in ['p05','p01']:
                t=cfg[budget]
                rec[budget]=detection(a,b,t)
                rec[budget]['fpK']=1000*int((a>t).sum())/sum(x['n'] for x in h)
                rec[budget]['location']=location(g,view,m,t,uncertainty and budget=='p05')
                rec[budget]['onOriginals']=location(h,view,m,t,False)
    return out

def main(folder):
    archive=OUT/'contexts-scores.jsonl.gz'
    cached=folder=='--cached'
    if cached:
        with gzip.open(archive,'rt',encoding='utf8') as f:rows=[json.loads(l) for l in f]
    else:
        rows=join(Path(folder)/'contexts')
        content=b''.join(json.dumps(r,separators=(',',':')).encode()+b'\n' for r in rows)
        archive.write_bytes(gzip.compress(content,mtime=0))
    docs=views(rows)
    cal=[v for k,v in docs.items() if k[0]=='cal']
    assert len(cal)>=500
    physics=[v for k,v in docs.items() if k[0]=='physics']
    refs={}
    results=dict(windows=len(rows),clipped=sum(not r['complete'] for r in rows),cal=len(cal),physics={},panels={})
    for view in ['whole','coarse','dense']:
        methods_=methods(view)
        ref=refs[view]=thresholds([dict((m,max(z[m] for z in v[view])) for m in methods_) for v in cal],methods_)
        for m,cfg in ref.items():
            x=getmax(physics,view,m)
            results['physics'][view+'-'+m]={p:rate(int(sum(x>cfg[p])),len(x)) for p in ('p05','p01')}
    if not cached:dump(OUT/'context-reference.json',refs)
    else:assert json.loads((OUT/'context-reference.json').read_text(encoding='utf8'))==refs
    papers={k[1]:v for k,v in docs.items() if k[0]=='test' and k[2]=='base'}
    for src in ['gpt-5.4','gpt-5.4-nano','gemini-2.5-flash','qwen3-8b']:
        keys=['v1','v4','v8']
        complete=[p for p in sorted(papers) if all(('test',p,src,part) in docs for part in keys)]
        samples={src:complete}
        if src=='gemini-2.5-flash':
            samples['new-papers']=[p for p in complete if papers[p]['novel'] and not papers[p]['overlap']]
            samples['no-overlap']=[p for p in complete if not papers[p]['overlap']]
        for name,ids in samples.items():
            assert ids
            result=results['panels'][name]=dict(n=len(ids),affected=sum(papers[p]['overlap'] for p in ids))
            for part in keys:
                original=[papers[p] for p in ids]
                edited=[docs['test',p,src,part] for p in ids]
                result[part]=trial(original,edited,refs,name!='no-overlap')
                if name in ['new-papers','gpt-5.4']:
                    print(name,part,len(ids),' | '.join(k+' %.1f/%.1f'%(v['p05']['fpr'][2]*100,v['p05']['tpr'][2]*100)
                        for k,v in result[part].items() if k.endswith(('luca','contrast'))),flush=True)
    if not cached:dump(OUT/'contexts.json',results)
    else:
        assert json.loads((OUT/'contexts.json').read_text(encoding='utf8'))==results
        print('All context statistics reproduced')

if __name__=='__main__':main(sys.argv[1])
