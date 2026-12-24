"""Freeze-checked physical science transfer. No selection of thresholds here."""
import argparse,hashlib
from collections import Counter
from fresh_physics import LEDGER,SEQUENCE,META,ROLES,read,verify,dh,ordered,ROOT,BASE,records,save
from fresh_eval import reason,ARMS,DEVELOP,REPORT,readings,summary,lock,GroupIndex,FROZEN
from measure import rate
from paper_intervals import interval
RESULT=BASE/'transfer.json'
def checked():
    spec=read(META)
    for name,h in spec['hashes'].items():assert dh(ROOT/name)==h
    docs=list(records(SEQUENCE))
    assert spec['requested']==ordered(docs)
    assert len(docs)==spec['entries']
    scores=list(records(LEDGER))
    seq=hashlib.sha256()
    for i,r in enumerate(scores):verify(r,i,seq)
    assert seq.hexdigest()==spec['ordered'] and len(scores)==spec['rows']
    for r in docs:
        if 'skip' in r:continue
        for v in r['paragraphs']:
            if 'skip' not in v:
                assert scores[v['raw']]['n']==v['n'] and v['raw']==v['tidy']
        if r['group']=='original':assert r['paragraphs'][1]==r['paragraphs'][2]
    return docs,scores
def study(rows,scores,group,dev):
    names=[*ARMS,dev['candidate']]
    why=Counter(v.get('skip') or reason(v,scores) for v in rows)
    x=[v for v in rows if not v.get('skip') and reason(v,scores)=='ok']
    owners=[r['paper'] for r in x]
    assert len(set(owners))==len(owners)
    info=dict(n=len(rows),evaluated=len(x),valid=why)
    if not x:return info
    idx=GroupIndex(owners)
    measures={}
    for m in names:
        measures[m]={}
        for b in ('p05','p01'):
            d=readings(x,scores,'raw',m,dev['thresholds']['raw'][m][b],True)
            if group=='original':
                assert (d['hit']==d['pureHit']).all() and (d['fp']==d['alert']).all()
                metrics=dict(fpr=rate(int(d['fp'].sum()),len(x)),center=rate(int(d['pureHit'].sum()),len(x)),
                     perK=int(d['extra'].sum())*1000/int(d['original'].sum()),words=int(d['original'].sum()))
            else:
                metrics=summary(d)
                metrics['aucCI']=idx.compare(owners,d['rawH'],d['rawG'])['ci']
                metrics['withMissing']=rate(int(d['hit'].sum()),len(rows))
            measures[m][b]=metrics
    info['measures']=measures
    return info
def run(check):
    lock()
    dev=read(DEVELOP);conf=read(REPORT)
    assert conf['reference']==dh(FROZEN)
    docs,scores=checked()
    data=dict(raw=dh(LEDGER),primary=dh(REPORT),roster=dh(META),baseline=dev['strongest'],candidate=dev['candidate'])
    control=[v for v in docs if v['group']=='original']
    written=[v for v in docs if v['group']=='draft']
    assert not {r['paper'] for r in control}&{r['paper'] for r in written}
    for key,values in [('original',control),('draft',written)]:
        results={r:study([v for v in values if v.get('role')==r],scores,key,dev)
                 for r in (ROLES if key=='original' else ROLES[:2])}
        if key=='original':results['one']=study([v for v in values if v['main']],scores,key,dev)
        data[key]=results
    main=data['original']['one']
    data['sufficientControls']=main['evaluated']>=300
    data['falseAlarmLimit']=main['measures'][dev['candidate']]['p05']['fpr'][2]<=.075
    data['externalPhysicalPositives']=False
    data['extendToPhysics']=all((data['sufficientControls'],data['falseAlarmLimit'],
                                  data['externalPhysicalPositives'],conf['decision']['cs']))
    save(RESULT,data,check)
    print(main['evaluated'],data['falseAlarmLimit'],data['extendToPhysics'],dh(RESULT))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    run(p.parse_args().check)
