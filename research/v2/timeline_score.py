"""Direction counts from the prespecified fit split. No blinded scores printed."""
import argparse,math,json,tempfile,subprocess
from collections import Counter,defaultdict
from pathlib import Path
from timeline_prepare import (NAME,BASE,HERE,ROOT,DATA,dh,read,records,sha,compact,save,persist,verify,fingerprint)
from instrument_score import append_scores
from field_run import CLASSIFIERS,OFFSETS
DIRECTION=BASE/'terms.json'
COUNT=BASE/'changes.json'
PAIR=BASE/'paired.jsonl.gz'
LEDGER=BASE/'margins.jsonl.gz'
TIME=BASE/'time.json'
def assignment(r):
    return ('validation' if int(sha('timeline-validation:'+r['paper'])[:12],16)%3==0 else 'derive') if r['part']=='fit' else r['part']
def inputs(d):
    lines=records(d/NAME/'windows.jsonl')
    for r in verify():
        values={}
        for k,z in r['fields'].items():
            if 'skip' in z:continue
            item=next(lines)
            assert item['id']==z['id'] and sha(item['text'])==z['hash']
            values[k]=item['text']
        yield r,values
    assert next(lines,None) is None
def node(d,only_derive):
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        for r,values in inputs(d):
            part=assignment(r)
            if only_derive:
                if part!='derive':continue
                fields=['initial','original','polish1','polish4']
                if not all(k in values for k in fields):continue
                values={k:values[k] for k in fields}
            f.write(compact(dict(paper=r['paper'],part=part,values=values))+b'\n')
        f.seek(0)
        cmd=['node',str(HERE/'timeline-terms.cjs')]
        subprocess.run(cmd if only_derive else cmd+[str(DIRECTION)],stdin=f,stdout=out,check=True)
        out.seek(0)
        yield from map(json.loads,out)
def methods():
    return {n:dh(ROOT/n) for n in ['lib/version-words.js','lib/phrasing.js','lib/abstract-language.json',
            'research/v2/timeline_score.py','research/v2/timeline-terms.cjs','research/v2/instrument-stats.cjs']}
def derive(d,check):
    index={r['paper']:r for r in verify()}
    counts=Counter()
    movements={k:{v:Counter() for v in ('insert','remove')} for k in ['other','quantum']}
    for x in node(d,True):
        r=index.pop(x['paper'])
        assert assignment(r)=='derive'
        g=r['role'];counts[g]+=1
        before=set(x['original'])
        for prompt in ['one','four']:
            after=set(x[prompt])
            movements[g]['insert'].update(after-before)
            movements[g]['remove'].update(before-after)
    all_terms=sorted(set().union(*(z.keys() for dct in movements.values() for z in dct.values())))
    weights={};detail={}
    for term in all_terms:
        def event(g):return [movements[g][k][term]/2 for k in ['insert','remove']]
        a,b=event('quantum'),event('other')
        w,z=a[0]+b[0],a[1]+b[1]
        total=w+z
        if (a[0]-a[1])*(b[0]-b[1])<=0 or total<8 or abs(w-z)<.15*total:continue
        change=math.log((w+4)/(z+4))*total/(total+16)
        weights[term]=round(max(-2,min(2,change))*(.65 if ' ' in term else 1),12)
        detail[term]=[a,b]
    assert counts['quantum']>0 and counts['other']>0 and weights
    save(DIRECTION,weights,check)
    return dict(input=dh(DATA),algorithms=methods(),n=dict(counts),terms=len(weights),
                observed=detail,reference=dh(DIRECTION))
def pairs(d,check):
    spec=derive(d,check)
    persist(PAIR,node(d,False),check)
    save(COUNT,dict(**spec,paired=dh(PAIR)),check)
    print('Direction',spec['terms'],spec['n'],dh(COUNT))
def absolute(d,check,timing):
    windows=[]
    for r,texts in inputs(d):
        for k,t in texts.items():
            x=r['fields'][k]
            windows.append(dict(id=x['id'],hash=x['hash'],n=x['n'],text=t,role='abstract'))
    append_scores(d,NAME,windows)
    persist(LEDGER,windows,check)
    if timing:
        components={}
        for key in CLASSIFIERS:
            rows=list(records(d/NAME/(key+'.jsonl')))
            m=read(d/NAME/(key+'-component.json'))
            total=math.fsum(x['ms'] for x in rows)
            components[key]=dict(**m,n=len(rows),setup=sorted(set(x['setup'] for x in rows)),
                 seconds=total/1000,averageMs=total/len(rows),clipped=sum(x['clipped'] for x in rows))
        save(TIME,dict(ledger=dh(LEDGER),inputs=dh(DATA),components=components),False)
    print('Version score inputs',len(windows),dh(LEDGER))
def cached():
    assay=read(COUNT);times=read(TIME)
    assert assay['algorithms']==methods() and assay['input']==times['inputs']==dh(DATA)
    assert assay['paired']==dh(PAIR) and assay['reference']==dh(DIRECTION)
    assert times['ledger']==dh(LEDGER) and assay['terms']==len(read(DIRECTION))
    rows=verify()
    margins=records(LEDGER)
    clipped=Counter();n=0
    for r,x in zip(rows,records(PAIR),strict=True):
        assert x['paper']==r['paper']
        r.update(changes=x['scores'],split=assignment(r))
        for key,v in r['fields'].items():
            if 'skip' in v:continue
            z=next(margins)
            assert (z['id'],z['hash'],z['n'])==(v['id'],v['hash'],v['n']) and 'text' not in z
            n+=1
            v.update(clipped=False,values=z['values'])
            for m in CLASSIFIERS:
                item=z[m];clipped[m]+=item['clipped']
                assert type(item['clipped']) is bool
                assert abs(item['margin']-max(q-p for p,q in zip(OFFSETS[m],item['raw'],strict=True)))<1e-8
                if item['clipped']:v['clipped']=True
                else:v['values'][m]=item['margin']
            assert all(math.isfinite(t) for t in v['values'].values())
        for name,v in r['changes'].items():
            direct=name.startswith('direct-')
            before=r['fields']['original' if direct else 'initial']
            after=r['fields'][name.removeprefix('direct-')]
            assert before['n']==v['removed']+v['retained'] and after['n']==v['added']+v['retained']
            assert abs(v['amount']-(v['added']+v['removed'])/(before['n']+after['n']))<1e-10
            assert all(math.isfinite(t) for t in v.values())
    assert next(margins,None) is None and n==read(DATA)['rows']
    for key in CLASSIFIERS:
        m=times['components'][key]
        assert m['n']==n and clipped[key]==m['clipped'] and min(m['setup'])>0
        assert abs(m['seconds']*1000/n-m['averageMs'])<1e-7
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['pairs','scores','both','cached'])
    p.add_argument('cache',type=Path,nargs='?')
    a=p.add_mutually_exclusive_group()
    a.add_argument('--check',action='store_true')
    a.add_argument('--timing',action='store_true')
    v=p.parse_args()
    if v.action!='cached' and not v.cache:p.error('Expected the public source cache')
    if v.action in ('pairs','both'):pairs(v.cache,v.check)
    if v.action in ('scores','both'):absolute(v.cache,v.check,v.timing)
    if v.action!='pairs':print('Reconciled',len(cached()))
