"""Screen prior public writing by article and reconstruct versioned abstracts off line."""
import argparse,json,subprocess,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from timeline_sources import (NAME,BASE,RECEIPTS,HERE,raw,public,cached,masked,read,dh,
    stream,sha,compact,fingerprint,save,papers)
from field_input import content,previous
from paragraph_source import overlap,LIST,table,record
from paragraph_prepare import ROOT
from fresh_input import PART as FRESH
from dual_articles import PARAGRAPHS,PART as DUAL
from paragraph_score import records
from quarters import install

FRAME=BASE/'screen.json'
SAMPLE=BASE/'planned.jsonl.gz'
UNITS=BASE/'units.jsonl.gz'
DATA=BASE/'inputs.json'
ALGORITHMS=['research/v2/timeline_sources.py','research/v2/timeline_prepare.py','research/v2/field-overlap.cjs',
            'research/v2/field-windows.cjs','lib/structure.js','lib/prose.js','lib/signals.js']
def hashes():return {n:dh(ROOT/n) for n in ALGORITHMS}
def versions(d):
    index=list(public())
    for (r,data),x in zip(stream(d,[{k:v for k,v in r.items() if k not in ('status','versions')} for r in index],'check'),index,strict=True):
        assert masked(r,data)==x
        if x['status']=='ok':
            yield x,data
def reconstruct(d):
    inputs=[];owners={}
    for x,z in versions(d):
        p=x['code'];v=sha('timeline:'+p)
        group={k:x[k] for k in ['code','role','part','prior','key']}
        group.update(owner=len(inputs)+1,dataset='PHX',paper=v,identity=p)
        owners[p]=(x,z)
        inputs.append(group)
    for item,doc in content(d,inputs):
        x,z=owners[item['code']]
        assert sha(raw(doc['original']))==x['expected']
        authors={a for r in z for a in r['authors']}
        # Normalize whitespace symmetrically. No version, prompt or author tag reaches the parser.
        doc={k:raw(t) for k,t in doc.items()}
        doc['initial']=z[0]['abstract']
        assert doc['original']==z[-1]['abstract']
        yield item,authors,doc
def before(d,prior):
    yield from previous(d)
    for row in records(d/'fields'/'windows.jsonl'):
        if row['id'].split('-')[0] not in prior:yield dict(reference='historical',text=row['text'])
    for row in table(LIST):
        if row['status']!='ok':continue
        data=record(d,row)
        for t in [data['abstract'],data['introduction'],*data['figures']]:
            yield dict(reference='historical',text=t)
    for k in (PARAGRAPHS,DUAL,FRESH,'triple-physics'):
        for row in records(d/k/'windows.jsonl'):
            yield dict(reference='historical',text=row['text'])
def primary(v,k):return '1' if int(sha('timeline-prompt:'+v+':'+k)[0],16)<8 else '4'
def persist(dest,rows,verify):
    if verify:assert dest.exists()
    with tempfile.TemporaryFile() as f:
        for r in rows:f.write(compact(r)+b'\n')
        install(f,dest,True)
def screen(d,check):
    cached()
    candidates=list(reconstruct(d))
    assert len(candidates)==read(RECEIPTS)['status']['ok']
    prior={sha('field-id:'+r['code']) for r,_,_ in candidates if r['prior']}
    def texts():
        for row,_,parts in candidates:
            for v in parts.values():yield row['owner'],v
    o=overlap(texts(),before(d,prior))
    earlier=set(o['earlier']);shared=set(o['other'])
    authors=defaultdict(set)
    for r,names,_ in candidates:
        if r['owner'] in earlier|shared:continue
        for a in names:authors[a].add(r['part'])
    out=[];summary=defaultdict(Counter)
    for row,names,doc in candidates:
        i=row['owner']
        x=dict(row,older=i in earlier,repeated=i in shared,
               seenWriter=any(len(authors[a])>1 for a in names),writers=len(names),
               keep=i not in earlier|shared,inputs=fingerprint(doc),
               prompts={k:primary(row['paper'],k) for k in ['write','complete','polish']})
        c=summary[x['role']+'/'+x['part']]
        c['found']+=1
        c['old']+=int(x['older']);c['shared']+=int(x['repeated'])
        c['keep']+=int(x['keep'])
        c['authors']+=int(x['keep'] and not x['seenWriter'])
        out.append(x)
    persist(SAMPLE,out,check)
    save(FRAME,dict(source=dh(RECEIPTS),code=hashes(),input=dh(SAMPLE),documents=len(out),
               exempted=len(prior),summary={k:dict(v) for k,v in summary.items()},
               old=o['previous'],tested=o['candidates']),check)
    print('Version screening',read(FRAME)['summary'])
def screened():
    receipt=read(FRAME)
    assert receipt['source']==dh(RECEIPTS) and receipt['input']==dh(SAMPLE) and receipt['code']==hashes()
    eligible=[r for r in records(SAMPLE) if r['keep']]
    assert len(eligible)==len({r['paper'] for r in eligible})==sum(v['keep'] for v in receipt['summary'].values())
    return eligible
def chosen(d):
    rows={z['paper']:z for z in screened()}
    for r,authors,doc in reconstruct(d):
        x=rows.pop(r['paper'],None)
        if not x:continue
        assert all(x[k]==v for k,v in r.items()) and x['inputs']==fingerprint(doc)
        # Calibration is based on actual human revision. No assisted version contributes.
        if x['part']=='cal':doc={k:doc[k] for k in ['initial','original']}
        yield x,doc
    assert not rows
def prepared(d):
    group={}
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g:
        for z,t in chosen(d):
            group[z['paper']]=z
            f.write(compact(dict(paper=z['paper'],raw=t,calibration=False))+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'field-windows.cjs')],stdin=f,stdout=g,check=True)
        g.seek(0)
        for line in g:
            r=json.loads(line)
            pre=group.pop(r['paper'])
            yield pre,r['panels']
        assert not group
def prepare(d,check):
    inputs=d/NAME/'windows.jsonl'
    if check:assert inputs.exists() and UNITS.exists()
    groups=[];missing=Counter();ids=set();fingerprints=[]
    with tempfile.TemporaryFile() as f:
        for row,fields in prepared(d):
            assert len(fields)==(2 if row['part']=='cal' else 8)
            for label,x in fields.items():
                if 'skip' in x:
                    missing[x['skip']]+=1;continue
                key=row['paper']+'-'+label
                assert key not in ids
                ids.add(key)
                t=x.pop('text')
                assert sha(t)==x['hash'] and 80<=x['n']<=360
                x['id']=key
                fingerprints.append((key,x['hash']))
                f.write(compact(dict(id=key,text=t))+b'\n')
            groups.append(dict(paper=row['paper'],fields=fields))
        install(f,inputs)
    persist(UNITS,groups,check)
    data=dict(screen=dh(FRAME),units=dh(UNITS),n=len(groups),rows=len(ids),missing=dict(missing),ordered=fingerprint(fingerprints))
    save(DATA,data,check)
    print('Checked version windows',data)
def verify():
    m=read(DATA)
    assert m['screen']==dh(FRAME) and m['units']==dh(UNITS)
    output=[];keys=[]
    for x,r in zip(screened(),records(UNITS),strict=True):
        assert x['paper']==r['paper']
        output.append(dict(**x,fields=r['fields']))
        for k,v in r['fields'].items():
            if 'skip' not in v:
                assert v['id']==x['paper']+'-'+k
                keys.append((v['id'],v['hash']))
    assert m['n']==len(output) and len(keys)==m['rows'] and fingerprint(keys)==m['ordered']
    return output
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['screen','prepare','all'])
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.action!='prepare':screen(a.cache,a.check)
    if a.action!='screen':
        prepare(a.cache,a.check)
        verify()
