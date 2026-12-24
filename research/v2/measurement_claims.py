"""Keep the original blind anchor pairs, including losses when a rule changes retrieval."""
import argparse
from collections import Counter
import json
from pathlib import Path
from claim_context import links,freeze,digest,stats,CANON,SAMPLE,LABELS,RESULT,LABEL,KEYS,HERE,OUT
from measurement_sources import EXTRA,INDEX,validate,table
from measure import rate

TRACK=EXTRA/'claim-sample.json'
BLIND=EXTRA/'claim-labels.json'
FILE=EXTRA/'claim-comparison.json'
PREVIOUS=SAMPLE.parent/'final.json'

def initial(d,create=False):
    validate()
    cohort,items=links(d,'measurement')
    assert {r['paper'] for r in cohort}=={r['paper'] for r in table(INDEX) if r['status']=='ok'}
    selected=[];used=set()
    for target in KEYS:
        count=0
        for k in sorted(items,key=lambda k:digest('scope-select:'+k)):
            r=items[k]
            if r['paper'] in used or r['actual']!=target:continue
            used.add(r['paper']);selected.append(k)
            count+=1
            if count==40:break
    selected.sort(key=lambda k:digest('scope-review:'+k))
    clean=lambda k:{a:b for a,b in items[k].items() if a!='quote'}
    frame=dict(papers=len(cohort),articles=CANON([(r['paper'],r['checksum']) for r in cohort]),
               eligible=dict(Counter(r['actual'] for r in items.values())),links=len(items),
               allDigest=CANON([clean(k) for k in sorted(items)]),selected=[clean(k) for k in selected])
    freeze(TRACK,frame,not create)
    print('Frozen candidates',len(items),'selected',len(selected),'sha256',CANON(frame))
    return [items[k] for k in selected]

def selected(source,labelFile):
    ref=json.loads(source.read_bytes())['selected']
    labels=json.loads(labelFile.read_bytes())
    for i,(r,(n,k,reason)) in enumerate(zip(ref,labels,strict=True),1):
        assert n==i and reason.strip() and k in LABEL
        yield {**r,'label':LABEL[k],'i':i}

def summary(rows):
    judged=[r for r in rows if r['after'] in KEYS]
    s=stats(judged)
    for val in ('before','initial','after'):
        s[val+'Exact']=rate(sum(r['label']==r[val] for r in rows),len(rows))
        s[val+'Wrong']=rate(sum(r[val] in KEYS[:2] and r['label']!=r[val] for r in rows),len(rows))
        s[val+'Definite']=rate(sum(r[val] in KEYS[:2] for r in rows),len(rows))
    s['total']=len(rows)
    s['losses']=dict(Counter(r['after'] for r in rows if r['after'] not in KEYS))
    s['labels']=dict(Counter(r['label'] for r in rows))
    return s

def compare(d,cohort,refs):
    src,items=links(d,cohort,True,{r['paper'] for r in refs})
    assert {p['paper'] for p in src}=={r['paper'] for r in refs}
    pairs=[]
    for r in refs:
        candidate=items.get(r['key'])
        same=candidate is not None and candidate['pairHash']==r['pairHash'] and candidate['match']==r['match'] and candidate['target']==r['target']
        status=candidate['after'] if same else 'changed' if candidate else 'removed'
        item=dict(i=r['i'],key=r['key'],label=r['label'],before=r['actual'],initial=r['after'],after=status,
                  checks=candidate['checks'] if same else [],triggers=candidate['triggers'] if same else [])
        pairs.append(item)
    return dict(rows=pairs,summary=summary(pairs))

def earlier(d,check):
    old=json.loads(RESULT.read_bytes())
    history={}
    for wave,suffix in [(1,'-release'),(2,'-notation'),(3,'')]:
        ref=json.loads((OUT/f'evidence-wave{wave}{suffix}.json').read_bytes())
        bykey={v['key']:v for a in ref['rows'] for v in a['links'] if v.get('match')}
        targets=[]
        # Keep the published removals and replacements separate from retained links.
        for row in old['legacy'][str(wave)]['paired']:
            k=row['key']
            targets.append({**bykey[k],'i':row['id'],'label':row['label'],'after':row['after']})
        result=compare(d,'verified' if wave==3 else 'strict',targets)
        result['previouslyExcluded']=old['legacy'][str(wave)]['excluded']
        history[str(wave)]=result
    temporal=list(selected(SAMPLE,LABELS))
    for r,x in zip(temporal,old['judgments'],strict=True):
        assert x['key']==r['key']
        r['after']=x['after']
    history['temporal']=compare(d,'temporal',temporal)
    freeze(PREVIOUS,history,check)
    for name,block in history.items():
        z=block['summary']
        print(name,z['total'],z['losses'],[z[p+'Exact'][0] for p in ('before','initial','after')],z['after']['matrix'])

def measure(d,check):
    initial(d)
    refs=list(selected(TRACK,BLIND))
    current=compare(d,'measurement',refs)
    current['sample']=CANON(json.loads(TRACK.read_bytes()))
    current['labels']=CANON(json.loads(BLIND.read_bytes()))
    freeze(FILE,current,check)
    print(current['summary'])

def cached():
    all_reports=json.loads(PREVIOUS.read_bytes())
    for z in json.loads((SAMPLE.parent/'updated.json').read_bytes()).values():assert summary(z['rows'])==z['summary']
    final=json.loads(FILE.read_bytes())
    all_reports['measurement']=final
    assert final['sample']==CANON(json.loads(TRACK.read_bytes())) and final['labels']==CANON(json.loads(BLIND.read_bytes()))
    for k,z in all_reports.items():
        assert summary(z['rows'])==z['summary']
        if k not in ('temporal','measurement'):continue
        refs=selected(TRACK,BLIND) if k=='measurement' else selected(SAMPLE,LABELS)
        for a,b in zip(z['rows'],refs,strict=True):
            assert (a['i'],a['key'],a['label'],a['before'])==(b['i'],b['key'],b['label'],b['actual'])
            if k=='measurement':assert a['initial']==b['after']
    print('Checked',len(all_reports),'numeric comparisons')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path,nargs='?')
    mode=p.add_mutually_exclusive_group()
    for flag in ('prepare','peek','cached','previous'):mode.add_argument('--'+flag,action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.cached:
        if a.path:p.error('No source path with --cached')
        cached()
    elif not a.path:p.error('Supply a prepared source cache path')
    elif a.previous:earlier(a.path,a.check)
    elif a.prepare:initial(a.path,True)
    elif a.peek:
        pairs=initial(a.path)
        out=HERE.parents[1]/'test-output'
        out.mkdir(exist_ok=True)
        freeze(out/'devices-blind.json',[dict(i=i,**r['quote']) for i,r in enumerate(pairs,1)])
    else:measure(a.path,a.check)
