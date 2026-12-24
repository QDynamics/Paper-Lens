"""Compare frozen scoring inputs with actual application parsing and review export."""
from collections import Counter
from pathlib import Path
import argparse,tempfile,subprocess,json
import trace_input as t,trace_scores as sc,brief_input as b,brief_scores as bs
FIRST=t.BASE/'runtime.json'
DEST=t.BASE/'runtime-portable.json'
JS=t.HERE/'trace-product.cjs'
def codes():
    p=[JS,Path(__file__),t.ROOT/'lib/omissions.js',sc.SCORES,bs.SCORES,t.PANEL,b.PLAN]
    return {f.relative_to(t.ROOT).as_posix():t.dh(f) for f in p}
def feed(tasks):
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out:
        for x in tasks:inp.write(json.dumps(x,separators=(',',':')).encode()+b'\n')
        inp.seek(0)
        subprocess.run(['node',str(JS)],stdin=inp,stdout=out,check=True)
        out.seek(0)
        yield from map(json.loads,out)
def baseline(d):
    data,_=sc.cached()
    raws=list(t.included(d));values=list(sc.records(sc.SCORES))
    requests=[]
    docs=[]
    for (v,text,_),x in zip(raws,data,strict=True):
        assert x['hash']==v['hash']==t.sha(text)
        if x['reason']!='ok':continue
        requests.append(dict(main=text));docs.append(x)
    counts=Counter();issues=[]
    for r,v in zip(docs,feed(requests),strict=True):
        failure=[]
        if 'reason' in v:failure.append(v['reason'])
        else:
            if v['hash']!=values[r['base']]['hash']:failure.append('input')
            if v['count']!=r['count'] or v.get('threshold')!=r['threshold']:failure.append('comparison')
            if abs(v['raw']-r['phrasing'])>1e-9:failure.append('initial score')
            q=[(x['i'],x['start'],x['end'],x['n'],x['delta']) for x in r['lines']]
            k=v['lines']
            if [a[:4] for a in k]!=[list(a[:4]) for a in q]:failure.append('locations')
            elif any(abs(a[-1]+b[-1])>1e-9 for a,b in zip(k,q)):failure.append('score difference')
            else:counts['sentences']+=len(k)
        counts['all']+=1
        counts['exact']+=not failure
        if failure:
            issues.append(dict(key=r['key'],problems=failure))
            counts.update('different/'+x for x in failure)
    return dict(summary=dict(counts),exceptions=issues)
def originals(d,docs):
    want={v['paper']:v for v in docs if v['group']!='trace'}
    panel=[];found=set()
    for group in b.SETS:
        for k,r in b.papers(d,group).items():
            s=r['id'].casefold();p=t.sha('field-id:'+s)
            if p in want:
                assert p not in found and want[p]['group'] in (['cs'] if group=='CS' else ['physics','quantum'])
                panel.append(dict(identity=s,key=k,paper=p,owner=len(panel)+1,dataset=group))
                found.add(p)
    assert set(want)==found
    for v,a in b.content(d,panel):
        r=want[v['paper']]
        document={k:a[k+r['prompts'].get(k,'')] for k,u in r['views'].items() if u['reason']=='ok'}
        yield r,dict(original=a['original'],doc=document)
    texts={v['key']:s for v,s,_ in t.included(d)}
    for v in docs:
        if v['group']!='trace':continue
        yield v,dict(doc={k:texts[v['key']] for k,u in v['views'].items() if u['reason']=='ok'})
def shorter(d):
    data,_=bs.cached()
    todo=list(originals(d,data))
    reasons=Counter();issues=[]
    for (v,_),x in zip(todo,feed(a for _,a in todo),strict=True):
        for k,z in x.items():
            q=v['views'][k];problem=[]
            if 'reason' in z:problem.append(z['reason'])
            else:
                if z['hash']!=q['hash']:problem.append('input')
                if z['count']!=q['n']:problem.append('length')
                if z['check'] or z['engine']!='rank':problem.append('comparison')
                if abs(z['raw']-q['score']['rank'])>1e-9:problem.append('score')
            reasons['all']+=1
            reasons['exact']+=not problem
            if problem:
                reasons.update('different/'+l for l in problem)
                issues.append(dict(paper=v['paper'],kind=k,problems=problem))
    assert reasons['all']==sum(v['reason']=='ok' for r in data for v in r['views'].values())
    return dict(summary=dict(reasons),exceptions=issues)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('root',type=Path,nargs='?')
    a.add_argument('--check',action='store_true');p=a.parse_args()
    if p.root:
        a=baseline(p.root);print('Long',a['summary'],flush=True)
        bshort=shorter(p.root)
        t.save(DEST,dict(methods=codes(),long=a,short=bshort),p.check)
    current=t.read(DEST)
    assert current['methods']==codes()
    first=t.read(FIRST)
    # Original Windows ledger retained. Identical outputs, portable keys.
    assert all(first[k]==current[k] for k in ('long','short'))
    for k,h in first['methods'].items():
        k=k.replace(chr(92),'/')
        if k!='research/v2/trace_runtime.py':assert current['methods'][k]==h
    for k in ('long','short'):
        v=current[k]
        assert v['summary']['exact']+len(v['exceptions'])==v['summary']['all']
        print(k,v['summary'],flush=True)
