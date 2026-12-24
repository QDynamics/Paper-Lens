"""Connect both version controls to the application. Hold every cutoff fixed."""
import argparse,json,math,tempfile,subprocess
from pathlib import Path
from new_revision_input import (HERE,NAME,DEST,ROOT,LOCK,INPUT,REF,data,group,dh,read,save,compact,
    verify_inputs,fingerprint,records)
from timeline_eval import DEV,OUTPUT,BUDGETS
from timeline_prepare import persist
from timeline_score import CLASSIFIERS,OFFSETS
from instrument_score import append_scores
from postedit_input import sessions,SHA
from collections import Counter,defaultdict
TIME=DEST/'time.json'
LEDGER=DEST/'scores.jsonl.gz'
APPLICATION=DEST/'application.json'
SUBMITTED=DEST/'human.json'
INTERIM=HERE/'revision-app-parity.json'
PARITY=HERE/'revision-app-release.json'
def probe(examples,archive=False):
    script='revision-archive.cjs' if archive else 'new-revision-application.cjs'
    with tempfile.TemporaryFile() as a,tempfile.TemporaryFile() as b:
        for x in examples:a.write(compact(x)+b'\n')
        a.seek(0)
        subprocess.run(['node',str(HERE/script)],stdin=a,stdout=b,check=True)
        b.seek(0)
        yield from map(json.loads,b)
def inspect(delta,cuts):
    if 'skip' in delta:return
    assert 80<=delta['a']<=360 and 80<=delta['b']<=360
    assert 0<delta['amount']<=1
    assert abs(delta['half']-(delta['final']-.5*delta['initial']))<1e-10
    for b in BUDGETS:assert delta['settings'][b]==[delta[m]>cuts[m][b] for m in ['half','final']]
def versions(d):
    for row,docs,_ in group(d):
        a=docs.pop('initial')
        yield dict(prior=a,variants=docs)
def checks():
    return {k:dh(ROOT/k) for k in ('lib/version-comparison.js','lib/version-reference.js',
       'lib/version-words.js','research/v2/new-revision-application.cjs','lib/revision.js')}
def collect(d,archive):
    results=[]
    cuts=read(DEV)['cuts']
    for x,edits in zip(verify_inputs(),probe(versions(d),archive),strict=True):
        assert set(edits)==set(x['fields'])-{'initial'}
        for k,r in edits.items():
            inspect(r,cuts)
            target=x['fields'][k]
            if 'skip' in target:assert 'skip' in r
            elif 'skip' not in r:assert (r['a'],r['b'])==(x['fields']['initial']['n'],target['n'])
        results.append(dict(number=x['number'],edits=edits))
    return results
def audit_methods(interim=False):
    names=('research/v2/revision-archive.cjs','lib/manuscript.js','lib/typesetting.js','lib/structure.js',
           'lib/section-scope.js','lib/signals.js','research/v2/new_revision_score.py')
    earlier={'lib/manuscript.js':HERE/'prejournal-manuscript.cjs',
             'research/v2/new_revision_score.py':HERE/'prejournal-score.py'} if interim else {}
    result=dict(checks(),**{name:dh(earlier.get(name,ROOT/name)) for name in names})
    if not interim:result['lib/journal.js']=dh(ROOT/'lib'/'journal.js')
    return result
def compare_apps(old,new,interim=False):
    counts=Counter();changes=[]
    for before,after in zip(old,new,strict=True):
        assert before['number']==after['number'] and before['edits'].keys()==after['edits'].keys()
        for arm,x in before['edits'].items():
            y=after['edits'][arm]
            counts['offered']+=1
            if 'skip' in x or 'skip' in y:
                assert x==y
                counts['skipped']+=1
                continue
            # Check every field, including raw scores, prior, length, amount,
            # term counts and decisions. Store both versions of every difference.
            diff={k:dict(historical=x[k],release=y[k]) for k in x.keys()|y.keys() if x[k]!=y[k]}
            assert set(diff)<= {'alignment','hints'}, (before['number'],arm,sorted(diff))
            counts['scored']+=1
            if diff:changes.append(dict(number=before['number'],arm=arm,difference=diff))
    current=fingerprint(new)
    return dict(archive=dh(APPLICATION),methods=audit_methods(interim),papers=len(old),counts=dict(counts),
                identicalRawAndDecisions=counts['scored'],release=current,changes=changes)
def application(d,check):
    old=collect(d,True)
    save(APPLICATION,dict(lock=dh(LOCK),method=dh(DEV),code=checks(),items=old),check)
    new=collect(d,False)
    audit=compare_apps(old,new)
    save(PARITY,audit,check)
    print('App directions',len(old),dh(APPLICATION),'compared',audit['counts'],'alignment or hints changed',len(audit['changes']))
def verify_apps(old,ledger):
    import copy
    row=read(ledger)
    new=copy.deepcopy(old)
    by={r['number']:r['edits'] for r in new}
    for item in row['changes']:
        ref=by[item['number']][item['arm']]
        for key,changed in item['difference'].items():
            assert ref[key]==changed['historical']
            ref[key]=changed['release']
    assert row==compare_apps(old,new,ledger==INTERIM)
def participant(d,check):
    people,meta=sessions(d)
    def pairs():
        for x in people:yield dict(prior=x['start'],variants=dict(human=x['end']))
    cuts=read(DEV)['cuts']
    rows=[]
    for x,v in zip(people,probe(pairs()),strict=True):
        z=v['human']
        inspect(z,cuts)
        # No free text, session ID, name, key strokes, timing or map to a published article.
        entry={k:x[k] for k in ('article','person','arm')}
        if 'skip' in z:entry['skip']=z['skip']
        else:entry.update(amount=z['amount'],a=z['a'],b=z['b'],half=z['half'],final=z['final'],settings=z['settings'])
        rows.append(entry)
    stats={}
    for arm in ('Human','AI'):
        subset=[r for r in rows if r['arm']==arm]
        good=[r for r in subset if 'skip' not in r]
        clusters={}
        for field in ['article','person']:
            counts=defaultdict(Counter)
            for y in good:
                c=counts[y[field]]
                c['n']+=1
                for b in BUDGETS:
                    for i,m in enumerate(['half','final']):
                        c[m+'_'+b]+=int(y['settings'][b][i])
            clusters[field]=sorted(map(dict,counts.values()),key=lambda x:json.dumps(x,sort_keys=True))
        stats[arm]=dict(total=len(subset),evaluated=len(good),papers=len(set(v['article'] for v in subset)),
             participants=len(set(v['person'] for v in subset)),missing=dict(Counter(v['skip'] for v in subset if 'skip' in v)),
             clusters=clusters)
    save(SUBMITTED,dict(inputs=SHA,method=dh(DEV),participants=meta['participants'],eligible=len(rows),stats=stats),check)
    print('Published sessions',len(rows),dh(SUBMITTED))
def score(d,check,measure):
    windows=[]
    for r,texts in data(d):
        for k,t in texts.items():
            v=r['fields'][k]
            windows.append(dict(id=v['id'],n=v['n'],text=t,hash=v['hash'],role='abstract'))
    append_scores(d,NAME,windows)
    persist(LEDGER,windows,check)
    if measure:
        times={}
        for m in CLASSIFIERS:
            rows=list(records(d/NAME/(m+'.jsonl')))
            spec=read(d/NAME/(m+'-component.json'))
            ms=math.fsum(v['ms'] for v in rows)
            times[m]=dict(**spec,n=len(rows),setup=sorted(set(r['setup'] for r in rows)),clipped=sum(r['clipped'] for r in rows),
                  seconds=ms/1000,mean=ms/len(rows))
        save(TIME,dict(inputs=dh(INPUT),ledger=dh(LEDGER),components=times),False)
    print('Pinned component rows',len(windows),dh(LEDGER))
def cached():
    rows=verify_inputs()
    table=read(APPLICATION)
    assert table['lock']==dh(LOCK) and table['method']==dh(DEV) and table['code']==checks()
    for ledger in (INTERIM,PARITY):verify_apps(table['items'],ledger)
    c=read(SUBMITTED)
    assert c['inputs']==SHA and c['method']==dh(DEV)
    assert sum(t['total'] for t in c['stats'].values())==c['eligible']==867
    for v in c['stats'].values():
        assert v['total']-v['evaluated']==sum(v['missing'].values())
        assert sum(r['n'] for r in v['clusters']['article'])==sum(r['n'] for r in v['clusters']['person'])==v['evaluated']
        for col in ['half_p05','half_p01','final_p05','final_p01']:
            assert sum(r[col] for r in v['clusters']['article'])==sum(r[col] for r in v['clusters']['person'])
    ref=read(TIME)
    assert ref['ledger']==dh(LEDGER) and ref['inputs']==dh(INPUT)
    values=records(LEDGER)
    cnt=0;clips=Counter()
    cuts=read(DEV)['cuts']
    for row,app in zip(rows,table['items'],strict=True):
        assert row['number']==app['number']
        for k,x in row['fields'].items():
            if 'skip' in x:continue
            y=next(values)
            assert (y['id'],y['hash'],y['n'])==(x['id'],x['hash'],x['n']) and 'text' not in y
            cnt+=1
            x['clipped']=False
            x['scores']={'combined':y['values']['combined']}
            for m in CLASSIFIERS:
                z=y[m];clips[m]+=z['clipped']
                assert type(z['clipped']) is bool and abs(z['margin']-max(q-p for p,q in zip(OFFSETS[m],z['raw'],strict=True)))<1e-8
                if z['clipped']:x['clipped']=True
                else:x['scores'][m]=z['margin']
            if k!='initial':
                pair=app['edits'][k]
                inspect(pair,cuts)
                if 'skip' in pair:x['skip']=pair['skip']
                else:
                    for m in ['half','final','amount']:x['scores'][m]=pair[m]
                    x['clues']=pair['hints'];x['counts']=pair['alignment']
            assert all(math.isfinite(q) for q in x['scores'].values())
    assert next(values,None) is None and cnt==read(INPUT)['n']
    for k,d in ref['components'].items():
        assert d['n']==cnt and clips[k]==d['clipped'] and min(d['setup'])>0 and abs(d['mean']*cnt/1000-d['seconds'])<1e-8
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path,nargs='?')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--timing',action='store_true')
    mode.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.source:
        application(a.source,a.check)
        participant(a.source,a.check)
        score(a.source,a.check,a.timing)
    print('Reconciled papers',len(cached()))
