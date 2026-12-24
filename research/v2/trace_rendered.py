"""Apply fixed thresholds to corrected request strings. Keep the original adjudication unchanged."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,copy,hashlib,json
import trace_strings as strings,trace_eval as long,brief_eval as brief
from trace_scores import CLASSIFIERS,records,checkrow
from trace_input import read,dh,save,sha
LEDGER=strings.BASE/'rendered-scores.json'
RESULT=strings.BASE/'rendered-comparison.json'
def score(d,check):
    y=strings.cached()
    sub=d/strings.NAME
    ledger=[]
    for i,(h,w,*chan) in enumerate(zip(y['requests'],records(sub/'windows.jsonl'),
             *[records(sub/(k+'.jsonl')) for k in CLASSIFIERS],strict=True)):
        assert h==sha(w['text']) and w['id']=='p'+str(i)
        row=dict(id=w['id'],hash=h)
        for k,r in zip(CLASSIFIERS,chan,strict=True):
            assert h==r['hash'] and w['id']==r['id']
            row[k]={p:r[p] for p in ('clipped','raw','margin')}
        ledger.append(row)
    save(LEDGER,dict(inputs=dh(strings.PLAN),scores=ledger),check)
def mapped():
    y=strings.cached()
    v=read(LEDGER);out={}
    assert v['inputs']==dh(strings.PLAN)
    for i,(h,r) in enumerate(zip(y['requests'],v['scores'],strict=True)):
        assert h==r['hash'] and r['id']=='p'+str(i)
        for k in CLASSIFIERS:
            x=r[k]
            assert not x['clipped']
            assert len(x['raw'])==len(strings.sc.OFFSETS[k])
            assert abs(x['margin']-max(q-t for q,t in zip(x['raw'],strings.sc.OFFSETS[k])))<1e-8
        out[h]={k:r[k]['margin'] for k in CLASSIFIERS}
    assert len(out)==len(y['requests'])
    return out,y['index']
def replace_main(y,index):
    rows,old=long.cached()
    hashes=[r['hash'] for r in records(strings.sc.SCORES)]
    assert len(hashes)==len(old)
    docs={r['key']:r for r in rows if r['reason']=='ok'}
    c=Counter()
    for a in index:
        if a['sample']!='long':continue
        r=docs[a['key']];i=a['at']
        if i:
            j,k=divmod(i-1,3);key=k;target=r['lines'][j]['views']
        else:key='base';target=r
        slot=target[key]
        assert hashes[slot]==a['before'] and a['spacing']
        old.append(dict(old[slot],**y[a['after']]))
        target[key]=len(old)-1
        c[r['part']+'/'+('whole' if not i else 'view')]+=1
    return rows,old,dict(c)
def replace_brief(y,index):
    rows,_=brief.cached()
    items={(r['paper'],name):(r,u) for r in rows for name,u in r['views'].items()}
    c=Counter()
    for a in index:
        if a['sample']!='short':continue
        r,u=items[a['key'],a['at']]
        assert u['hash']==a['before'] and a['spacing']
        u['score'].update(y[a['after']])
        c[r['part']+'/'+r['group']]+=1
    return rows,dict(c)
def test_long(y,index):
    p=read(long.PICK)
    outputs=read(long.RESULT)
    st=long.select(long.readings(*long.cached(),'test'),p['normal'])
    assert long.fingerprint(st)==outputs['sampled']
    rows,s,c=replace_main(y,index)
    results={}
    val=long.select(long.readings(rows,s,'test'),p['normal'])
    for m in long.NAMES:
        if m.split('-')[0] not in CLASSIFIERS:continue
        q={'firstMove':sum(a['where'][m]!=b['where'][m] for a,b in zip(st,val,strict=True))}
        for budget in long.BUDGETS:
            t=p['thresholds'][m][budget]
            assert long.metrics(st,m,t)==outputs['data']['methods'][m][budget]
            changed=Counter()
            for a,b in zip(st,val,strict=True):
                assert a['key']==b['key']
                change=lambda r:r['score'][m]>t
                if change(a)!=change(b):changed[b['label']]+=1
            q[budget]=dict(transfer=long.metrics(val,m,t),flips=dict(changed))
        results[m]=q
    return dict(affected=c,results=results)
def test_brief(y,index):
    r=read(brief.REF);cfg=read(brief.RESULT)
    prev=brief.cached()[0];rows,c=replace_brief(y,index)
    start={(r['paper'],k):v for r in prev for k,v in r['views'].items()}
    updates=defaultdict(Counter)
    for a in rows:
        if a['part']!='test':continue
        for k,u in a['views'].items():
            if u['reason']!='ok':continue
            before=start[a['paper'],k]
            for name in ('pooled','trace'):
                for m in CLASSIFIERS:
                    for p in long.BUDGETS:
                        t=r[name][m][p]
                        key='/'.join([a['group'],k,name,m,p])
                        counter=updates[key]
                        counter['n']+=1
                        old=before['score'][m]>t;new=u['score'][m]>t
                        counter['old']+=old;counter['new']+=new;counter['flips']+=int(old!=new)
    for group,data in cfg['results'].items():
        for m in CLASSIFIERS:
            for p in long.BUDGETS:
                name='human' if group=='trace' else 'original'
                x=updates['/'.join([group,name,'pooled',m,p])]
                assert [x['old'],x['n']]==data['controls']['rates']['pooled'][m][p]['alerts'][:2]
    return dict(affected=c,comparisons={k:dict(v) for k,v in updates.items()})
def run(check):
    y,items=mapped()
    v=dict(scores=dh(LEDGER),assessedAt='original frozen thresholds',long=test_long(y,items),brief=test_brief(y,items))
    save(RESULT,v,check)
    print('Differences',v['long']['affected'],v['brief']['affected'],dh(RESULT))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('root',nargs='?',type=Path)
    a.add_argument('--check',action='store_true')
    p=a.parse_args()
    if p.root:score(p.root,p.check)
    run(p.check)
