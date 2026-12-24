"""Post-test error accounting only. These results cannot choose any method or cutoff."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,statistics
from trace_eval import read,dh,BASE,PICK,RESULT,cached,select,readings,hit,rate,save,fingerprint,full
PATH=BASE/'errors.json'
TAGS=['shift-whole','desklib-whole','desklib-near','luca-whole']
def summarize(v):
    n=len(v);h=sum(r['alarm'] for r in v)
    return dict(n=n,alarms=h,success=sum(r['alarm'] and r['hit'] for r in v),
        misses=sum(not r['alarm'] for r in v),wrong=sum(r['alarm'] and not r['hit'] for r in v),
        conditional=rate(sum(r['hit'] for r in v if r['alarm']),h),
        present=sum(r['hit'] for r in v),proportion=statistics.fmean(r['portion'] for r in v),
        expected=statistics.fmean(r['random'] for r in v))
def analyze():
    s=read(PICK)
    x=read(RESULT)
    data=select(readings(*cached(),'test'),s['normal'])
    assert fingerprint(data)==x['sampled'] and x['selection']==dh(PICK)
    mixed=[v for v in data if v['label']=='mixed']
    output={};examples=[]
    for key in TAGS:
        cut=s['thresholds'][key]['p05']
        props=[];groups=defaultdict(list)
        for r in mixed:
            i=r['where'][key]
            z=r['lines'][i];yes=r['score'][key]>cut
            item=dict(alarm=yes,hit=hit(r,key),portion=r['total']/r['n'],
                      random=sum(full(q) for q in r['lines'])/len(r['lines']))
            props.append(item)
            g='under25' if r['total']*4<r['n'] else 'under50' if r['total']*2<r['n'] else 'atLeast50'
            groups[g].append(item);groups[r['condition']].append(item)
            examples.append(dict(key=r['key'],owner=r['owner'],method=key,task=r['condition'],
              n=r['n'],gold=r['total'],i=z['i'],selected=z['n'],overlap=z['y'],alarm=yes,
              hit=item['hit'],position=[z['start'],z['end']],score=r['score'][key]))
        overall=summarize(props);exp=x['data']['methods'][key]['p05']['mixed']
        assert exp['alert'][0]==overall['alarms'] and exp['located'][0]==overall['success']
        assert overall['misses']+overall['wrong']+overall['success']==len(props)
        output[key]=dict(all=overall,groups={k:summarize(v) for k,v in groups.items()})
    return dict(source=dh(RESULT),disposition='retrospective only',methods=output,items=examples)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true')
    result=analyze()
    save(PATH,result,p.parse_args().check)
    for k,v in result['methods'].items():print(k,v['all']['success'],v['all']['wrong'],v['all']['misses'])
