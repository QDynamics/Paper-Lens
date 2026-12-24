"""Rebuild every request, including subwindows, and isolate all changed classifier strings."""
import argparse,collections,hashlib,json,subprocess,tempfile
from pathlib import Path
from trace_runtime import DEST,originals
import trace_input as t,trace_scores as sc,brief_input as b,brief_scores as bs
BASE=t.BASE
NAME='trace-rendered'
SCRIPT=t.HERE/'trace-strings.cjs'
PLAN=BASE/'rendered-inputs.json'
def source():
    return {p.relative_to(t.ROOT).as_posix():t.dh(p) for p in [DEST,SCRIPT,Path(__file__),t.ROOT/'lib/typesetting.js']}
def feed(items):
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g:
        for r in items:f.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(SCRIPT)],stdin=f,stdout=g,check=True)
        g.seek(0)
        yield from map(json.loads,g)
def prepare(d,check):
    folder=d/NAME;folder.mkdir(exist_ok=True)
    additions={};index=[];counts=collections.Counter()
    def put(name,key,at,old,new):
        counts[name+'Total']+=1
        if old==new:return
        counts[name+'Different']+=1
        k=t.sha(new)
        assert additions.setdefault(k,new)==new
        index.append(dict(sample=name,key=key,at=at,before=t.sha(old),after=k,
            spacing=''.join(old.split())==''.join(new.split()),lengthChange=len(new)-len(old)))
    main=[(r,dict(main=txt)) for (_,txt,_),r in zip(t.included(d),sc.cached()[0],strict=True) if r['reason']=='ok']
    raw=[v['text'] for v in sc.records(d/t.NAME/'windows.jsonl')]
    for (r,_),v in zip(main,feed(q for _,q in main),strict=True):
        want=[r['base']]+[i for line in r['lines'] for i in line['views']]
        for j,(slot,after) in enumerate(zip(want,v,strict=True)):
            put('long',r['key'],j,raw[slot],after)
    todo=list(originals(d,bs.cached()[0]))
    raw=[v['text'] for v in sc.records(d/b.NAME/'windows.jsonl')]
    for (r,_),v in zip(todo,feed(q for _,q in todo),strict=True):
        for k,after in v.items():
            put('short',r['paper'],k,raw[r['views'][k]['slot']],after)
    prev=t.read(DEST)
    for name in ['long','short']:
        assert sum(v['sample']==name and (name=='short' or v['at']==0) for v in index)==prev[name]['summary']['different/input']
    req=sorted(additions)
    with tempfile.TemporaryFile() as f:
        for i,k in enumerate(req):f.write(json.dumps(dict(id='p'+str(i),text=additions[k]),separators=(',',':')).encode()+b'\n')
        sc.install(f,folder/'windows.jsonl')
    t.save(PLAN,dict(signature=source(),requests=req,index=index,counts=dict(counts),
                     nonspace=sum(not v['spacing'] for v in index)),check)
    print(dict(counts),len(req),'changed inputs')
def cached():
    a=t.read(PLAN)
    assert a['signature']==source()
    assert sorted({v['after'] for v in a['index']})==a['requests']
    assert all(v['before']!=v['after'] for v in a['index'])
    for name in ('short','long'):
        assert a['counts'][name+'Different']==sum(v['sample']==name for v in a['index'])
    return a
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('root',type=Path,nargs='?');a.add_argument('--check',action='store_true')
    p=a.parse_args()
    if p.root:prepare(p.root,p.check)
    print('Non-space differences',cached()['nonspace'])
