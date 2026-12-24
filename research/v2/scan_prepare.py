"""Make a stable, classifier-only request list from both renderings."""
import argparse,hashlib,json,tempfile,subprocess
from pathlib import Path
from collections import Counter
from scan_input import NAME,HERE,BASE,PANEL,ROOT,validate,load,sha,save,dh,read,ranges,codeunits
from paragraph_score import records,install
from paragraph_prepare import ordered
INPUTS=BASE/'inputs.json'
UNITS=BASE/'units.jsonl.gz'
PROGRAMS=['lib/structure.js','lib/signals.js','lib/scan-windows.js','research/v2/scan-windows.cjs',
          'research/v2/scan_prepare.py']
def pieces(docs):
    with tempfile.TemporaryFile() as q,tempfile.TemporaryFile() as o:
        for _,r,k in docs:
            item=[r[k],ranges(r,k) if k=='mixed' else []]
            q.write(json.dumps(item,ensure_ascii=True).encode()+b'\n')
        q.seek(0)
        subprocess.run(['node',str(HERE/'scan-windows.cjs')],stdin=q,stdout=o,check=True)
        o.seek(0)
        yield from map(json.loads,o)
def signatures():return {p:dh(ROOT/p) for p in PROGRAMS}
def prepare(d,check):
    slots={k:v for v in validate() for k in v['pairs']}
    folder=d/NAME
    if check:assert UNITS.is_file() and (folder/'windows.jsonl').is_file()
    docs=[]
    for row in load(d):
        pair=row['pair']
        panel=slots[pair]
        assert panel['group']==row['group'] and panel['article']==sha('scan-article:'+row['g'])
        if panel['reason']!='ok':continue
        for view,r in row['views'].items():
            for kind in ('original','mixed'):
                meta=dict(group=panel['group'],article=panel['id'],pair=pair,primary=pair==panel['primary'],
                          cohort=row['cohort'],backend=row['backend'],view=view,kind=kind)
                docs.append((meta,r,kind))
    rows=[];contents={};totals=Counter()
    for (meta,r,k),units in zip(docs,pieces(docs),strict=True):
        assert units['length']==codeunits(r[k])
        meta.update(units,hash=sha(r[k]))
        for h in ('base','sliding'):
            for b in units[h]:
                raw=b.pop('text')
                key=sha(raw)
                assert contents.setdefault(key,raw)==raw
                b['slot']=key
                totals[h]+=1
        rows.append(meta)
    slots={v:i for i,v in enumerate(sorted(contents))}
    seq=hashlib.sha256()
    with tempfile.TemporaryFile() as inputs,tempfile.TemporaryFile() as out:
        for key,n in slots.items():
            ident='p'+str(n)
            seq.update((ident+' '+key+'\n').encode())
            inputs.write(json.dumps(dict(id=ident,text=contents[key]),ensure_ascii=True,separators=(',',':')).encode()+b'\n')
        for r in rows:
            for h in ('base','sliding'):
                for b in r[h]:b['slot']=slots[b['slot']]
            out.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
        install(inputs,folder/'windows.jsonl')
        install(out,UNITS,True)
    data=dict(panel=dh(PANEL),methods=signatures(),ordered=seq.hexdigest(),requested=ordered(rows),
              rows=len(slots),documents=len(rows),counts=totals)
    save(INPUTS,data,check)
    print('Requests',len(rows),totals,len(slots),dh(INPUTS))
def cached():
    p=validate()
    x=read(INPUTS)
    assert x['panel']==dh(PANEL) and x['methods']==signatures()
    rows=list(records(UNITS))
    assert ordered(rows)==x['requested'] and len(rows)==x['documents']==sum(4*len(v['pairs']) for v in p if v['reason']=='ok')
    ids=set()
    for r in rows:
        v=p[r['article']-1]
        assert v['group']==r['group'] and r['pair'] in v['pairs'] and r['primary']==(v['primary']==r['pair'])
        assert v['reason']=='ok' and r['view'] in ('original','neutral') and r['kind'] in ('original','mixed')
        tag=r['pair'],r['view'],r['kind']
        assert tag not in ids
        ids.add(tag)
        assert r['kind']=='mixed' or not r['truth']
        for a,b in r['truth']:assert 0<=a<b<=r['n']
        for h in ('base','sliding'):
            start=-1
            for b in r[h]:
                assert 0<=b['start']<b['end']<=r['length'] and start<b['first']<=r['n']-b['n']
                assert 0<=b['slot']<x['rows'] and b['n']>=45 and (h=='base' or b['n']==120)
                start=b['first']
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args();prepare(a.cache,a.check);cached()
