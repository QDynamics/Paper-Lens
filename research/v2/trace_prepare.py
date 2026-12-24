"""Build only aligned scoring requests. The offline archive stores counts, hashes and offsets."""
import argparse,subprocess,json,collections,tempfile,hashlib,math
from pathlib import Path
from trace_input import BASE,NAME,HERE,ROOT,PANEL,dh,read,sha,panel,included,save,codeunits
from paragraph_score import records,install
from paragraph_prepare import ordered
UNITS=BASE/'units.jsonl.gz'
META=BASE/'inputs.json'
PROGRAMS=['lib/'+k for k in ['structure.js','prose.js','signals.js','context.js','phrasing.js','abstract-language.json']]
PROGRAMS+=['research/v2/trace-pieces.cjs','research/v2/trace_prepare.py']
def signature():return {k:dh(ROOT/k) for k in PROGRAMS}
def split(rows):
    with tempfile.TemporaryFile() as q,tempfile.TemporaryFile() as o:
        for _,t,b in rows:q.write(json.dumps([t,b],separators=(',',':')).encode()+b'\n')
        q.seek(0)
        subprocess.run(['node',str(HERE/'trace-pieces.cjs')],stdin=q,stdout=o,check=True)
        o.seek(0)
        yield from map(json.loads,o)
def prepare(d,check):
    a=list(included(d))
    data=[];cache={};stats=collections.Counter()
    def ref(t):
        h=sha(t)
        assert cache.setdefault(h,t)==t
        return h
    for (r,t,bounds),v in zip(a,split(a),strict=True):
        r.update(v)
        if r['reason']=='ok':
            if r['label']=='mixed' and r['total'] in (0,r['count']):
                r={k:v for k,v in r.items() if k not in ('lines','base','phrasing','threshold')}
                r['reason']='truth'
            else:
                r['base']=ref(r['base'])
                for l in r['lines']:
                    l['views']=[ref(s) for s in l['views']]
                    assert 0<=l['start']<l['end']<=codeunits(t)
                if r['label']!='mixed':assert r['total']==(r['count'] if r['label']=='ai' else 0)
        data.append(r)
        stats[r['part']+'/'+r['reason']]+=1
    folder=d/NAME
    slots={k:i for i,k in enumerate(sorted(cache))}
    h=hashlib.sha256()
    if check:assert UNITS.exists()
    with tempfile.TemporaryFile() as a,tempfile.TemporaryFile() as b:
        for key,i in slots.items():
            name='p'+str(i)
            h.update((name+' '+key+'\n').encode())
            a.write(json.dumps(dict(id=name,text=cache[key]),separators=(',',':')).encode()+b'\n')
        for r in data:
            if r['reason']=='ok':
                r['base']=slots[r['base']]
                for l in r['lines']:l['views']=[slots[k] for k in l['views']]
            b.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
        install(a,folder/'windows.jsonl')
        install(b,UNITS,True)
    save(META,dict(topics=dh(PANEL),methods=signature(),units=ordered(data),requests=h.hexdigest(),
                   stats=dict(stats),rows=len(cache)),check)
    print('Abstracts',len(data),'inputs',len(cache),dict(stats),dh(META),flush=True)
def cached():
    rows=list(records(UNITS));x=read(META)
    assert x['topics']==dh(PANEL) and x['methods']==signature() and ordered(rows)==x['units']
    used=set()
    for u,r in zip((k for k in panel() if k['reason']=='ok'),rows,strict=True):
        for j in ('key','owner','label','hash','part','condition'):assert r[j]==u[j]
        if r['reason']!='ok':continue
        assert 80<=r['count']<=360 and len(r['lines'])>=2
        used.add(r['base'])
        assert 0<=r['total']<=r['count'] and math.isfinite(r['phrasing'])
        at=0
        for l in r['lines']:
            assert at<=l['start']<l['end']
            assert 0<=l['y']<=l['n'] and l['n']>=6 and r['count']-l['n']>=30 and len(l['views'])==3
            at=l['end'];used.update(l['views'])
        assert sum(l['n'] for l in r['lines'])<=r['count'] and sum(l['y'] for l in r['lines'])<=r['total']
    assert used==set(range(x['rows']))
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path,nargs='?')
    p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.root:prepare(a.root,a.check)
    print('Checked',len(cached()),flush=True)
