"""Recheck development and confirmation pairs, natural interventions & locked editorial notes."""
import collections as co,csv,json,subprocess,argparse
from pathlib import Path
import numpy as np
from claim_run import DEST, HERE, LOCK, DATA, SAMPLE, LABELS, PRE, natural, sha, read, cached, encode, save
LOCATIONS=DEST/'locations.json'
OUT=DEST/'evaluation.json'
METHODS=['priorCheck','afterOnly','givenPair','matchedCause']
def notes():
    assert sha(LABELS.read_text('utf8'))=='75ecdb9469a30b3df46839c030ac4b37183569b6faf884c6727a8fb089cc8aee'
    groups=co.defaultdict(list)
    for r in csv.DictReader(LABELS.read_text('utf8').splitlines()):groups[int(r['n'])].append(r)
    assert len(groups)==60 and sum(map(len,groups.values()))==77
    return groups
def positions(d,check):
    labels=notes()
    ids=read(SAMPLE)
    pairs={r['id']:r for r,_ in natural(d) if r['id'] in ids}
    buf=b''.join(encode(dict(n=i,labels=labels[i],x=pairs[k]['x'],y=pairs[k]['y'])) for i,k in enumerate(ids,1))
    lines=subprocess.check_output(['node',str(HERE/'claim-locations.cjs')],input=buf).splitlines()
    save(LOCATIONS,[json.loads(l) for l in lines],check)
def rates(v):
    tp,fp,fn,tn=v.sum(axis=0)
    pre,rec,fpr,f1=tp/(tp+fp),tp/(tp+fn),fp/(fp+tn),2*tp/(2*tp+fp+fn)
    return np.array([pre,rec,fpr,f1])
def press(rows,boot):
    counts={};raw={}
    x=np.array([r['truth'] for r in rows])
    assert len({r['id'] for r in rows})==len(rows)
    assert all((r['strengths'][1]>r['strengths'][0])==r['truth'] for r in rows)
    total=sum(r['n'] for r in rows)
    if boot:
        rng=np.random.default_rng(20261223)
        ids=rng.integers(0,len(rows),size=(5000,len(rows)))
    for m in METHODS:
        y=np.array([r[m] for r in rows])
        cases=np.stack([x&y,~x&y,x&~y,~x&~y],axis=1)
        rec=dict(zip(('tp','fp','fn','tn'),cases.sum(0).tolist()))
        rec['falsePerK']=1000*rec['fp']/sum(r['n'] for r in rows if not r['truth'])
        rec['rates']=rates(cases).tolist()
        if boot:
            sample=np.array([rates(cases[block]) for block in ids])
            rec['interval']=np.quantile(sample,[.025,.975],axis=0).T.tolist()
            raw[m]=sample
        counts[m]=rec
    changes={}
    if boot:
        for main,base in [('givenPair','priorCheck'),('matchedCause','priorCheck'),('givenPair','afterOnly'),('matchedCause','givenPair')]:
            changes[main+' - '+base]=np.quantile(raw[main]-raw[base],[.025,.975],axis=0).T.tolist()
    examples={}
    for m in ('givenPair','matchedCause'):
        examples[m]={}
        for name,a,b in (('tp',True,True),('fp',False,True),('fn',True,False)):
            examples[m][name]=[i+1 for i,r in enumerate(rows) if r['truth']==a and r[m]==b][:5]
    return dict(order=['precision','recall','fpr','f1'],n=len(x),positive=int(sum(x)),words=total,methods=counts,
                pairedIntervals=changes,examples=examples,
                bothLevels=sum(r['before'] is not None and r['after'] is not None for r in rows),
                matched=sum(bool(r['counts']['compared']) for r in rows),
                eligible=sum(bool(r['counts']['candidates']) for r in rows))
def effort(xs):
    info=co.Counter(k for r in xs for k,*_ in r['claims'])
    terms=sum(r['n'] for r in xs)
    return dict(pairs=len(xs),words=terms,flagged=sum(bool(r['claims']) for r in xs),
                warnings=sum(info.values()),perThousand=1000*sum(info.values())/terms,
                generic=sum(bool(r['generic']) for r in xs),breakdown=info,
                byTerms=sum(t[-1] for r in xs for t in r['claims']),
                counts=sum((co.Counter(r['counts']) for r in xs),co.Counter()))
def evaluate(rows):
    lookup={r['id']:r for r in rows if r['version'] in ('archive','B')}
    res=[];stats=co.Counter();kinds=co.defaultdict(co.Counter)
    for id,entry,(n,group) in zip(read(SAMPLE),read(LOCATIONS),notes().items(),strict=True):
        assert entry['n']==n
        z=lookup[id]
        assert z['version']=='archive' and z['part']!='cal' or z['version']=='B' and z['number']>60
        pos='hitPool' if z['claims'] else 'controlPool'
        recorded=[]
        for note,(earlier,current) in zip(group,entry['spans'],strict=True):
            assert note['increased'] in ('yes','no','unsure')
            if note['increased']=='no':continue
            label=note['category']
            status=note['increased']
            recorded.append(dict(key=label,truth=status,new=current,old=earlier,
                  anchor=[int(note['currentStart']),int(note['currentEnd'])]))
            if status=='unsure':stats['unsure']+=1
            else:
                stats[pos+'Markers']+=1
                stats['withFormer' if earlier is not None else 'newOnly']+=1
                kinds[label]['markers']+=1
        current=[q for q in recorded if q['truth']=='yes']
        stats[pos]+=1
        stats[pos+'Positive']+=bool(current)
        stats[pos+'Unknown']+=bool(recorded) and not current
        alerts=[];used=set();inline=set();both=set()
        for key,a,b,span,_,remote in z['claims']:
            def match(q):
                if q['key']!=key:return False
                return q['anchor'][0]<span[1] and q['anchor'][1]>span[0]
            choices=[i for i,q in enumerate(current) if match(q) and i not in used]
            line=[i for i,q in enumerate(current) if q['key']==key and b in q['new'] and i not in inline]
            linked=[i for i in line if a in (current[i]['old'] or []) and i not in both]
            if choices:used.add(choices[0])
            if linked:both.add(linked[0])
            if line:inline.add(linked[0] if linked else line[0])
            stats['alerts']+=1
            kinds[key]['alerts']+=1
            kinds[key]['exact']+=bool(choices)
            kinds[key]['line']+=bool(line)
            stats['exact']+=bool(choices)
            stats['line']+=bool(line)
            stats['both']+=bool(linked)
            stats['ambiguousExact']+=not choices and any(match(q) for q in recorded if q['truth']=='unsure')
            alerts.append(dict(key=key,previous=a,current=b,span=span,distant=remote,
                               sameTypeSpan=bool(choices),sameTypeLine=bool(line),bothLines=bool(linked)))
        stats['papersWithExact']+=bool(used)
        stats['papersWithLine']+=bool(inline)
        res.append(dict(n=n,source=id,dataset=z['version'],alerts=alerts,observations=recorded))
    assert stats['hitPool']==40 and stats['controlPool']==20
    return dict(counts=stats,byType=kinds,records=res)
def main(check):
    rows=cached()
    old=read(PRE)['rows']
    panels={part:[r for r in rows if r['version']==part] for part in ['train','test','archive','B','L','R']}
    assert [(r['id'],r['source'],r['draft'],r['truth']) for r in panels['train']]==[(r['id'],r['source'],r['draft'],r['truth']) for r in old]
    manual=evaluate(rows)
    groups={k:effort(panels[k]) for k in ('B','L','R','archive')}
    for part in ('cal','fit','test'):groups[part]=effort([r for r in panels['archive'] if r['part']==part])
    train=press(panels['train'],False)
    test=press(panels['test'],True)
    result=dict(pilot=press(old,False),dev=train,confirmation=test,physics=groups,manual=manual)
    save(OUT,result,check)
    print('Target and both-end matches',manual['counts'])
    print('Positive examples',test['positive'],'given',test['methods']['givenPair']['tp'],'matched',test['methods']['matchedCause']['tp'])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.source:positions(a.source,a.check)
    main(a.check)
