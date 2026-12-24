"""Freeze additional compact TeX inputs without changing the original evaluation."""
import argparse,collections,json,subprocess,tempfile
from pathlib import Path
import trace_input as t,trace_prepare as tp,trace_scores as sc,trace_rendered as render

NAME='local-check'
BASE=t.HERE/NAME
PLAN=BASE/'requests.json'
SCORES=BASE/'scores.json'
REPORT=BASE/'report.json'

def feed(d,rows):
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out:
        tasks=[]
        for (_,txt,_),r in zip(t.included(d),rows,strict=True):
            assert t.sha(txt)==r['hash']
            if r['reason']!='ok':continue
            inp.write(json.dumps(txt).encode()+b'\n')
            tasks.append(r)
        inp.seek(0)
        subprocess.run(['node',str(t.HERE/'local-probe.cjs')],stdin=inp,stdout=out,check=True)
        out.seek(0)
        yield from zip(tasks,map(json.loads,out),strict=True)

def originals():
    return {(r['key'],r['at']):r for r in render.mapped()[1] if r['sample']=='long'}

def prepare(d,check):
    BASE.mkdir(exist_ok=True)
    folder=d/NAME;folder.mkdir(exist_ok=True)
    rows,_=sc.cached()
    values=[r['hash'] for r in sc.records(sc.SCORES)]
    patch=originals()
    data={};changes=[];counts=collections.Counter()
    for r,x in feed(d,rows):
        assert x['n']==len(r['lines'])
        counts['documents']+=1
        counts['sentences']+=x['n']
        if x['changes']:counts['affected']+=1
        for v in x['changes']:
            at=v['n']*3
            h=values[r['lines'][v['n']-1]['views'][2]]
            prev=patch.get((r['key'],at))
            assert v['before']==(prev['after'] if prev else h)
            assert v['before']!=v['after']==t.sha(v['text'])
            assert data.setdefault(v['after'],v['text'])==v['text']
            changes.append(dict(key=r['key'],part=r['part'],at=at,before=v['before'],after=v['after']))
    order=sorted(data)
    with tempfile.TemporaryFile() as f:
        for i,k in enumerate(order):
            f.write(json.dumps(dict(id='p'+str(i),text=data[k]),separators=(',',':')).encode()+b'\n')
        tp.install(f,folder/'windows.jsonl')
    state=dict(totals=dict(counts),changes=changes,order=order,
               original=t.dh(sc.SCORES),prior=t.dh(render.LEDGER))
    t.save(PLAN,state,check)
    print(state['totals'],len(order),'unique',dict(collections.Counter(r['part'] for r in changes)))

def scores(d,check):
    index=t.read(PLAN)
    folder=d/NAME
    raw=[sc.records(folder/(k+'.jsonl')) for k in sc.CLASSIFIERS]
    values=[]
    for i,(h,r,*rows) in enumerate(zip(index['order'],sc.records(folder/'windows.jsonl'),*raw,strict=True)):
        assert h==t.sha(r['text']) and r['id']=='p'+str(i)
        value=dict(hash=h)
        for k,v in zip(sc.CLASSIFIERS,rows,strict=True):
            assert h==v['hash'] and r['id']==v['id']
            value[k]={a:v[a] for a in ('clipped','margin','raw')}
        values.append(value)
    t.save(SCORES,dict(plan=t.dh(PLAN),values=values),check)
    return cached()

def cached():
    p=t.read(PLAN);s=t.read(SCORES)
    assert p['original']==t.dh(sc.SCORES) and p['prior']==t.dh(render.LEDGER) and s['plan']==t.dh(PLAN)
    assert p['order']==[v['hash'] for v in s['values']]==sorted({v['after'] for v in p['changes']})
    assert len(p['changes'])==len({(v['key'],v['at']) for v in p['changes']})
    for entry in s['values']:
        for k in sc.CLASSIFIERS:
            y=entry[k]
            assert not y['clipped']
            assert abs(y['margin']-max(v-q for v,q in zip(y['raw'],sc.OFFSETS[k],strict=True)))<1e-8
    return {(v['key'],v['at']):v for v in p['changes']},{v['hash']:v for v in s['values']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('op',choices=('prepare','score','cached'))
    p.add_argument('root',type=Path,nargs='?')
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    if args.op=='prepare':prepare(args.root,args.check)
    elif args.op=='score':scores(args.root,args.check)
    else:
        a,b=cached();print(len(a),'occurrences',len(b),'unique')
