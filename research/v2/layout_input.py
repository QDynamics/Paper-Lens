"""Test typesetting changes on public historical language windows with all filters fixed."""
from pathlib import Path
import argparse,subprocess,re,json,tempfile,hashlib
from collections import Counter
from timeline_sources import HERE,read,sha,dh,save
from scan_input import ROOT
from paragraph_score import records,install
from paragraph_prepare import ordered
NAME='layout-check'
BASE=HERE/NAME
PILOT=BASE/'pilot.json'
PLAN=BASE/'inputs.json'
PREP=BASE/'items.jsonl.gz'
FORMS=['wrap','emphasis','link','color','cite','citeOption','math','mathWrap']
FILES=['research/v2/layout_input.py','research/v2/layout-panels.cjs','lib/structure.js','lib/prose.js','lib/signals.js']
def signatures(test):return {p:dh(ROOT/p) for p in FILES+(['lib/typesetting.js'] if test else [])}
def documents(d,test,skips):
    for r in records(d/('strict' if test else 'verified')/'windows.jsonl'):
        t,k,n=r['text'],r['origin'],r['n']
        if k not in ('abstract','introduction','figure') or (n!=120 if k!='abstract' else not 80<=n<=360):continue
        if re.search(r'[$\\{}%_^#&~\x60<>]',t):
            skips[k+'/syntax']+=1;continue
        yield dict(owner=sha(r['paper']),code=sha(r['id']),kind=k,n=n,text=t)
def pairs(d,test,skips):
    meta=[]
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        for r in documents(d,test,skips):
            f.write(json.dumps(r).encode()+b'\n')
            r.pop('text');meta.append(r)
        f.seek(0)
        subprocess.run(['node',str(HERE/'layout-panels.cjs'),'both' if test else 'old'],stdin=f,stdout=out,check=True)
        out.seek(0)
        for r,x in zip(meta,map(json.loads,out),strict=True):
            h=x['base']
            if h.get('skip') or h['n']!=r['n']:
                skips[r['kind']+'/scope']+=1;continue
            yield r,x
def counts(rows,modern=False):
    summary={}
    for k in FORMS:
        panel=[x['variants'] for x in rows if k in x['variants']]
        g='new-'+k if modern else k
        z=Counter(seen=len(rows),transformed=len(panel),missing=len(rows)-len(panel))
        for v in panel:
            a,b=v['base'],v[g]
            if b.get('skip'):z['skip']+=1;continue
            z['input']+=a['slot']!=b['slot']
            for field in ['terms','n','breaks','cites','eq','role','ref']:z[field]+=a[field]!=b[field]
        summary[k]=dict(z)
    return summary
def prepare(d,test,check):
    BASE.mkdir(exist_ok=True)
    bad=Counter();contents={};rows=[]
    for r,pan in pairs(d,test,bad):
        for key,item in pan.items():
            if 'skip' in item:continue
            t=item.pop('value');h=sha(t)
            assert contents.setdefault(h,t)==t
            item['slot']=h
        rows.append(dict(**r,variants=pan))
    if not test:
        obj=dict(methods=signatures(False),diagnostics=counts(rows),skips=bad,sample=ordered(rows))
        save(PILOT,obj,check)
        print('Pilot',len(rows),bad,dh(PILOT),obj['diagnostics'])
        return
    dst=d/NAME
    dst.mkdir(exist_ok=True)
    if check:assert (dst/'windows.jsonl').exists() and PREP.exists()
    slots={h:i for i,h in enumerate(sorted(contents))}
    seq=hashlib.sha256()
    with tempfile.TemporaryFile() as q,tempfile.TemporaryFile() as out:
        for h,i in slots.items():
            key='p'+str(i)
            seq.update((key+' '+h+'\n').encode())
            q.write(json.dumps(dict(id=key,text=contents[h]),separators=(',',':')).encode()+b'\n')
        for r in rows:
            for item in r['variants'].values():
                if 'skip' not in item:item['slot']=slots[item['slot']]
            out.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
        install(q,dst/'windows.jsonl')
        install(out,PREP,True)
    obj=dict(methods=signatures(True),pilot=dh(PILOT),skips=bad,requested=ordered(rows),ordered=seq.hexdigest(),
             rows=len(slots),sample=len(rows),owners=len({r['owner'] for r in rows}),roles=Counter(v['kind'] for v in rows))
    save(PLAN,obj,check)
    print('Prepared',len(rows),len(slots),bad,dh(PLAN))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('kind',choices=['pilot','generate'])
    p.add_argument('source',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    prepare(a.source,a.kind=='generate',a.check)
