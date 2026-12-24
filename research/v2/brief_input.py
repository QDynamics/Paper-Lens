"""Independent 30–79 word abstracts. Select and screen new paper families before any probes."""
import argparse,collections,hashlib,json,subprocess,tempfile
from pathlib import Path
from field_input import split,clean,month,papers,SETS,public_ids,TASKS,content,RECEIPT,PIN
from field_run import prompt
from trace_input import HERE,ROOT,sha,save,dh,read,overlap,fingerprint,old,ts,rows as original,included,PANEL as TRACE
from timeline_sources import public
from new_revision_source import verify
from paragraph_prepare import ordered
from paragraph_score import records,install
from trace_prepare import UNITS as LONG
NAME='brief'
BASE=HERE/NAME
PANEL=BASE/'papers.json'
UNITS=BASE/'units.jsonl.gz'
PLAN=BASE/'requests.json'
FUNCTION=HERE/'brief-pieces.cjs'
def signature():
    files=[FUNCTION,Path(__file__),RECEIPT,PIN,TRACE,LONG]+[ROOT/'lib'/k for k in
             ['signals.js','prose.js','structure.js','detect.js','phrasing.js','abstract-language.json']]
    return {p.name:dh(p) for p in files}
def parse(items,mode='check'):
    with tempfile.TemporaryFile() as q,tempfile.TemporaryFile() as out:
        for item in items:q.write(json.dumps(item,separators=(',',':')).encode()+b'\n')
        q.seek(0)
        subprocess.run(['node',str(FUNCTION),mode],stdin=q,stdout=out,check=True)
        out.seek(0)
        yield from map(json.loads,out)
def short(d):
    previous={r['code'] for r in public()}|{r['code'] for r in verify()}|public_ids(d)
    fields={v['paper'] for v in read(RECEIPT)['panel']}
    records=[];c=collections.Counter();seen=collections.defaultdict(collections.Counter)
    for g in SETS:
        for k,v in papers(d,g).items():
            tags=v.get('categories','').split()
            group='cs' if g=='CS' else ('quantum' if tags[0]=='quant-ph' else 'cross' if 'quant-ph' in tags else 'physics')
            o=v['id'].casefold();t=v['abstract']
            row=dict(identity=o,title=sha(clean(v['title'])),abstract=sha(clean(t)),dataset=g,key=k,group=group,
                     part='cal' if int(sha('brief-split:'+o)[0],16)<8 else 'test',
                     paper=sha('field-id:'+o),text=t,month=month(o))
            records.append(row)
            for p in ('identity','title','abstract'):seen[p][row[p]]+=1
    assert len(records)==100000
    pool=[]
    for r in records:
        s=r['identity']
        reason=('cross' if r['group']=='cross' else 'month' if not r['month'] else 'probe' if r['key']=='0'
            else 'known' if s in previous or r['paper'] in fields else 'duplicate' if
            any(seen[p][r[p]]>1 for p in seen) else 'prefilter' if not 0<len(r['text'].split())<=150 else None)
        if reason:c[reason]+=1
        else:pool.append(r)
    print(len(pool),'new raw candidates',flush=True)
    selected=[]
    for r,v in zip(pool,parse(r['text'] for r in pool),strict=True):
        c[v['reason']]+=1
        if v['reason']!='ok':continue
        r['n']=v['n'];r['owner']=len(selected)+1
        del r['text']
        selected.append(r)
    assert sum(c.values())==100000 and len(selected)==len({v['identity'] for v in selected})
    return selected,dict(c)
def references(d):
    yield from old(d)
    for _,v in original(d):yield dict(reference='historical',text=v['text'])
    # Include every field version, even those that had no usable full-length window.
    chosen,_=split(d)
    for _,doc in content(d,chosen):
        for t in doc.values():yield dict(reference='historical',text=t)
def source(d,check):
    selected,c=short(d)
    print('Check reuse across',len(selected),'new complete short originals',flush=True)
    z=overlap(((r['owner'],t) for r,doc in content(d,selected) for t in doc.values()),references(d))
    a=set(z['earlier']);b=set(z['other'])
    groups=collections.Counter()
    stubs=[]
    for r in selected:
        r['exclude']='prior' if r['owner'] in a else 'shared' if r['owner'] in b else None
        groups['/'.join([r['group'],r['part'],r['exclude'] or 'ok'])]+=1
        stubs.append({k:v for k,v in r.items() if k not in ('identity','key','title','abstract')})
    BASE.mkdir(exist_ok=True)
    save(PANEL,dict(sources=signature(),history=z,counts=c,fingerprint=fingerprint(selected),summary=dict(groups),records=stubs),check)
    print('Screened',c,'kept',dict(groups),dh(PANEL),flush=True)
    return [r for r in selected if not r['exclude']]
def gpa(d,panel):
    for r,doc in content(d,panel):
        x={k:r[k] for k in ('paper','group','part','month')}
        x['prompts']={k:prompt(r['paper'],k) for k in TASKS}
        x['expected']=r['n']
        choices={'original':doc['original']}
        if r['part']=='test':choices.update({k:doc[k+x['prompts'][k]] for k in TASKS})
        yield x,choices
def trace(d):
    items=list(included(d))
    related={(r['part'],r['owner']) for r in records(LONG) if r['reason']=='ok'}
    for (v,t,_),z in zip(items,parse(t for _,t,_ in items),strict=True):
        if z['reason']!='ok':continue
        yield dict(group='trace',part='cal' if v['part'] in ('cal','derive') else v['part'],
                   related=(v['part'],v['owner']) in related,condition=v['condition'],paper=v['owner'],
                   key=v['key'],views={v['label']:z})
def prepare(d,panel,check):
    data=list(gpa(d,panel))
    rows=[]
    for (r,_),z in zip(data,parse((v for _,v in data),'sets'),strict=True):
        assert z['original']['reason']=='ok' and z['original']['n']==r['expected']
        rows.append(dict(**r,views=z))
    rows.extend(trace(d))
    content={}
    for r in rows:
        for v in r['views'].values():
            if v['reason']=='ok':
                t=v.pop('text');v['hash']=sha(t)
                assert content.setdefault(v['hash'],t)==t
    if check:assert UNITS.exists()
    folder=d/NAME;folder.mkdir(exist_ok=True)
    keys={h:i for i,h in enumerate(sorted(content))}
    digest=hashlib.sha256()
    with tempfile.TemporaryFile() as w,tempfile.TemporaryFile() as u:
        for h,i in keys.items():
            name='p'+str(i)
            digest.update((name+' '+h+'\n').encode())
            w.write(json.dumps(dict(id=name,text=content[h]),separators=(',',':')).encode()+b'\n')
        for r in rows:
            for v in r['views'].values():
                if v['reason']=='ok':v['slot']=keys[v['hash']]
            u.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
        install(w,folder/'windows.jsonl')
        install(u,UNITS,True)
    save(PLAN,dict(papers=dh(PANEL),inputs=len(content),ordered=digest.hexdigest(),units=ordered(rows),rows=len(rows)),check)
    print('Short abstracts',len(rows),'inputs',len(content),dh(PLAN))
def cached():
    cfg=read(PLAN);p=read(PANEL)
    assert cfg['papers']==dh(PANEL) and p['sources']==signature()
    units=list(records(UNITS));assert ordered(units)==cfg['units'] and len(units)==cfg['rows']
    used={};names={};cases=set()
    ids={v['paper'] for v in p['records'] if not v['exclude']}
    assert ids=={r['paper'] for r in units if r['group']!='trace'}
    for r in units:
        assert names.setdefault(r['paper'],(r['group'],r['part']))==(r['group'],r['part'])
        if r['group']!='trace':assert set(r['views'])==({'original'} if r['part']=='cal' else {'original',*TASKS})
        for k,v in r['views'].items():
            assert (r['paper'],k) not in cases
            cases.add((r['paper'],k))
            if v['reason']=='ok':
                assert 30<=v['n']<80 and used.setdefault(v['slot'],v['hash'])==v['hash']
            else:assert 'slot' not in v
    assert set(used)==set(range(cfg['inputs']))
    return units,used
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path,nargs='?')
    p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.root:prepare(a.root,source(a.root,a.check),a.check)
    print('Verified short entries',len(cached()[0]))
