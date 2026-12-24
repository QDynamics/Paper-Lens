"""Freeze the candidate frame, then score the same abstract/body links before and after scope checks."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from papers import papers
from strict_eval import table
from evidence_audit import digest, freeze, HERE, OUT
from measure import rate

FOLDER=HERE/'context-claims'
SAMPLE=FOLDER/'sample.json'
RESULT=FOLDER/'comparison.json'
LABELS=FOLDER/'labels.json'
KEYS=('conflict','supported','insufficient')
LABEL=dict(c='conflict',s='supported',i='insufficient')
CANON=lambda obj:digest(json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':')))

def run(rows,live=False):
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g:
        for r in rows:
            f.write(json.dumps({'paper':r['paper'],'text':r['text']},ensure_ascii=True).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'evidence.cjs'),'--context']+(['--live'] if live else []),stdin=f,stdout=g,check=True)
        g.seek(0)
        return list(map(json.loads,g))

def links(d,cohort,live=False,chosen=None):
    data=run(papers(d,True,cohort,include_early=True,chosen=chosen),live)
    byid={}
    for row in data:
        for rec in row['links']:
            if rec['rule']!='abstract-value':continue
            assert rec['key'] not in byid and rec['pairHash']
            assert rec['after']==rec['actual'] or rec['after']=='insufficient' and rec['checks']
            assert not rec['checks'] or rec['triggers']
            for a,b in rec['triggers']:
                assert a<b and any(x<=a and b<=y for x,y in [rec['abstract'],rec['passage']])
            byid[rec['key']]=rec
    return data,byid

def frame(d,create=False):
    older=table('physics-index.csv')+table('strict-index.csv')
    use=[r for r in table('temporal-index.csv') if r['status']=='ok']
    for key in ('paper','doi'):
        u=[r[key].lower() for r in use if r[key]]
        assert len(set(u))==len(u) and not set(u)&{r[key].lower() for r in older if r[key]}
    data,items=links(d,'temporal')
    assert len(use)==len(data)==1379 and {r['paper'] for r in use}=={r['paper'] for r in data}
    if create:assert not any(r['checks'] for r in items.values()),'Only use initial frame'
    selected=[];used=set()
    for label in KEYS:
        n=0
        for k in sorted(items,key=lambda k:digest('scope-select:'+k)):
            z=items[k]
            if z['actual']!=label or z['paper'] in used:continue
            selected.append(k);used.add(z['paper'])
            n+=1
            if n==40:break
    selected.sort(key=lambda k:digest('scope-review:'+k))
    baseline=lambda r:{k:v for k,v in r.items() if k not in ('quote','checks','after','triggers')}
    result=dict(papers=len(data),articleHashes=CANON([(r['paper'],r['checksum']) for r in data]),
                links=len(items),pairDigest=CANON([baseline(items[k]) for k in sorted(items)]),
                eligible=dict(Counter(v['actual'] for v in items.values())),
                selected=[baseline(items[k]) for k in selected])
    freeze(SAMPLE,result,not create)
    print('Scope links',len(items),'papers',len(data),'chosen',len(selected),'frame',CANON(result),flush=True)
    return [items[k] for k in selected],items

def legacy(d):
    results={}
    for source in ('strict','verified'):
        _,items=links(d,source)
        for wave,suffix in ([(1,'-release'),(2,'-notation')] if source=='strict' else [(3,'')]):
            base=json.loads((OUT/f'evidence-wave{wave}{suffix}.json').read_bytes())
            ref={v['key']:v for r in base['rows'] for v in r['links'] if v.get('match')}
            raw=json.loads((OUT/f'evidence-wave{wave}.json').read_bytes())
            audit=json.loads((OUT/f'evidence-audit{wave}{suffix}.json').read_bytes())['judgments']
            assert len(audit)==len(raw['selected'])
            for k,r in ref.items():
                assert {a:items[k][a] for a in r}==r
            paired=[];other=Counter()
            for k,row in zip(raw['selected'],audit,strict=True):
                if row['status'] in ('removed','changed'):
                    other[row['status']]+=1
                    continue
                r=items[k]
                assert row['digest']==r['pairHash'] and row['status']==r['actual']
                paired.append(dict(key=k,id=row['i'],label=row['label'],before=r['actual'],after=r['after'],checks=r['checks']))
            results[str(wave)]=dict(links=len(ref),excluded=dict(other),paired=paired,summary=stats(paired))
    return results

def stats(answers):
    result={}
    for version in ['before','after']:
        a=[v for v in answers if v[version]!='insufficient']
        correct=sum(v[version]==v['label'] for v in answers)
        errors=sum(v[version]!=v['label'] for v in a)
        table={y:{k:sum(v[version]==k and v['label']==y for v in answers) for k in KEYS} for y in KEYS}
        result[version]=dict(matrix=table,correct=rate(correct,len(answers)),determinate=rate(len(a),len(answers)),
                             wrong=rate(errors,len(answers)),wrongAmongDeterminate=rate(errors,len(a)) if a else None)
    result['withheld']=dict(Counter(v['label'] for v in answers if v['before']!=v['after']))
    return result

def compare(d,check):
    targets,allitems=frame(d)
    labels=json.loads(LABELS.read_bytes())
    assert len(targets)==len(labels)
    judgment=[]
    for i,(r,(num,code,why)) in enumerate(zip(targets,labels,strict=True),1):
        assert num==i and why.strip() and code in LABEL
        judgment.append(dict(i=i,key=r['key'],label=LABEL[code],before=r['actual'],after=r['after'],
                           checks=r['checks'],triggers=r['triggers']))
    prev=legacy(d)
    summary=dict(allAfter=dict(Counter(v['after'] for v in allitems.values())),legacy=prev,judgments=judgment,
                 summary=stats(judgment),labelDigest=CANON(labels),frameDigest=CANON(json.loads(SAMPLE.read_bytes())))
    freeze(RESULT,summary,check)
    print(summary['summary'])
    print({w:r['summary']['withheld'] for w,r in prev.items()})

def cached():
    initial=json.loads(SAMPLE.read_bytes())
    out=json.loads(RESULT.read_bytes())
    labels=json.loads(LABELS.read_bytes())
    assert CANON(initial)==out['frameDigest'] and CANON(labels)==out['labelDigest']
    assert sum(out['allAfter'].values())==initial['links']
    assert len(set(r['paper'] for r in initial['selected']))==len(labels)
    for i,(ref,z,l) in enumerate(zip(initial['selected'],out['judgments'],labels,strict=True),1):
        assert ref['key']==z['key'] and ref['actual']==z['before'] and z['i']==l[0]==i
        assert z['label']==LABEL[l[1]]
        assert (z['before']==z['after'] and not z['checks']) or z['after']=='insufficient' and z['triggers']
    assert stats(out['judgments'])==out['summary']
    for z in out['legacy'].values():assert stats(z['paired'])==z['summary']
    print('Checked scope audit',len(labels),'linked pairs')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path,nargs='?')
    group=p.add_mutually_exclusive_group()
    for arg in ('prepare','peek','cached','check'):group.add_argument('--'+arg,action='store_true')
    a=p.parse_args()
    if a.cached:
        if a.path:p.error('No cache path in --cached mode')
        cached()
    elif not a.path:p.error('Prepared cache path is required')
    elif a.prepare:
        FOLDER.mkdir(exist_ok=True)
        frame(a.path,True)
    elif a.peek:
        rows,_=frame(a.path)
        freeze(HERE.parents[1]/'test-output'/'claims-blind.json',[dict(i=i,**r['quote']) for i,r in enumerate(rows,1)])
    else:compare(a.path,a.check)
