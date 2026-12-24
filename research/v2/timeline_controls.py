"""Synthetic invariants for the statistics, independent of all observed data."""
from timeline_eval import *
from timeline_test import comparison,subgroup,views,base,gate
import copy
def example(i,split):
    # Score and change amount are deliberately independent.
    x=dict(split=split,role='other',paper=f'{split}-{i}',seenWriter=False,fields={},changes={},
           prompts={k:'1' for k in ['polish','complete','write']})
    for j,name in enumerate(['initial','original','polish1','polish4','complete1','complete4','write1','write4']):
        v=(i%60)/100
        x['fields'][name]=dict(hash=name,n=100,clipped=False,latex=False,values={k:v for k in END})
        if j:
            z=dict(final=v,amount=.1 if i%2==0 else .8,edit=v+int(j>=2),delta=0,half=.5*v)
            x['changes'][name]=z
            if j>1:x['changes']['direct-'+name]=z
    return x
def controls():
    rows=[example(i,split) for split,n in [('cal',200),('validation',60),('test',60)] for i in range(n)]
    dev=develop(rows)
    assert dev['chosen']=='edit'
    test,info=select(rows,'test')
    assert len(test)==info['n']==60
    panel=comparison(dev,test)
    before=panel['arms']['rank']['p05']
    assert before['auc']==before['within']==.5
    assert before['adjusted']['auc']==.5
    assert before['adjusted']['fp']==before['adjusted']['tp']
    assert panel['arms']['amount']['p05']['adjusted']['auc']==.5
    assert panel['arms']['edit']['p05']['auc']==panel['arms']['edit']['p05']['adjusted']['auc']==1
    assert panel['change']['p05']['rank']['tp']['lost']==0
    assert panel['change']['p05']['rank']['tp']['gained']==60-before['human'][0]
    assert sum(x['common'] for x in panel['severity'])==60
    assert panel['severity'][2]['common']==panel['severity'][-1]['common']==30
    assert panel['arms']['edit']['p01']['close']['n']==60
    assert panel['arms']['edit']['p05']['polish'][:2]==[60,60]
    assert subgroup(dev,[])==dict(n=0)
    r=test[0]
    r['fields']['polish1']['clipped']=True
    r['fields']['polish4']['skip']='length'
    test[1]['changes']['original']['amount']=0
    assert why(r)=='polish/clipped' and why(r,'polish',True)=='polish/length'
    assert why(test[1])=='unchanged visible words'
    assert len(select(rows,'test')[0])==58 and len(select(rows,'test','write')[0])==59
    for q in test:
        q['fields']['original']['values']['rank']=1e6
    assert develop(rows)==dev
    for q in [r for r in rows if r['split']=='cal']:
        q['fields']['polish1']['values']['rank']=1e6
    assert develop(rows)==dev
    print('Synthetic version controls passed. No observed score data used.')
if __name__=='__main__':controls()
