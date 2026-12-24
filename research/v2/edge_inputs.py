"""§55. Compare nested selections using the released application, without distributing source text."""
import argparse
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryFile

from whole_input import HERE, ROOT, OUT, ARMS, INDEX, LOCAL, BUDGETS, funcs, retained, sha, enc, spec, ident_texts, load

SOURCE=HERE/'edge-scan.cjs'
STORE=HERE/'edge-inputs.jsonl.gz'
LIMITS={'introduction':[90,150,180],'figure':[90],'abstract':[80]}
START={'introduction':3000,'abstract':1000,'all':600,'cue':249}
BAD=('overlap','short','parse','role','unsupported','partner')

def version():
    files=[HERE/'edge-plan.md',SOURCE,HERE/'edge_inputs.py',HERE/'figure_eval.py',
           INDEX,OUT/'fig-study-index.json.gz',OUT/'fig-study-scores.json.gz']
    return dict(schema='paper-lens-edge-read/1',files={**funcs(),**{
        f.relative_to(ROOT).as_posix():sha(f.read_bytes()) for f in files}})

def figures():
    import figure_eval as f
    index,_=f.ingest(None)
    for group in ('all','cue'):
        selected=f.sample(index,'test',group,paired=True)
        assert len(selected)==START[group]
        for paper in sorted(selected):
            for arm in ('original','paraphrase'):
                item=selected[paper][arm][120,'raw']
                yield dict(paper=paper,section='figure',domain=group,arm=arm,excluded=False,
                           originalDigest=item['hash'],view=item['id'])

def material(folder):
    for q in spec(folder):
        yield dict(meta=q['spec'],text=q['text'])
    with (folder/'figure-study/windows.jsonl').open('rb') as f:
        views={v['id']:v for v in map(json.loads,f) if v['form']=='raw' and v['n']==120}
    for rec in figures():
        v=views[rec['view']]
        assert v['paper']==rec['paper'] and sha(v['text'].encode())==rec['originalDigest']
        yield dict(meta=rec,text=v['text'])

def walk(r):
    for p in r['panels'].values():
        if isinstance(p,list):
            yield from p

def pairs(items):
    assert len(items)==2*sum(START.values())
    return zip(items[::2],items[1::2],strict=True)

def targets():
    for r in retained():
        yield {k:r[k] for k in ('paper','section','domain','arm','excluded','originalDigest')}
    yield from figures()

def sizes(n):
    if n<150:return [n]
    if n<180:return [(n+1)//2,n//2]
    return [120,n-120]

def ref(section,n):
    if section=='abstract':return 'abstract0' if n>=80 else None
    return section+('60' if n<90 else '120')

def checked(records):
    groups=Counter()
    base=load(ROOT/'lib/budgets.json')
    guarded=load(ROOT/'lib/physics-guard.json')
    for r,t in zip(records,targets(),strict=True):
        assert {k:v for k,v in r.items() if k not in ('words','panels')}==t
        s=r['section']
        assert list(map(int,r['panels']))==LIMITS[s] and r['words']>=0
        for k,p in r['panels'].items():
            if isinstance(p,str):
                assert p in BAD and (p=='overlap')==r['excluded']
                assert (p=='short')==(not r['excluded'] and r['words']<=int(k))
                continue
            assert not r['excluded'] and r['words']>int(k)
            assert [v['n'] for v in p]==list(range(int(k)-2,int(k)+2))
            assert 0<p[0]['end']<p[1]['end']<p[2]['end']<p[3]['end']
            for v in p:
                assert len(v['digest'])==len(v['key'])==64
                assert [b['n'] for b in v['spans']]==sizes(v['n'])
                for b in v['spans']:
                    role=ref(s,b['n'])
                    assert b['role']==role and len(b['hash'])==64 and math.isfinite(b['raw'])
                    if s!='abstract' and v['n'] in (89,90):
                        assert len(b['both'])==2 and all(map(math.isfinite,b['both']))
                        assert b['raw']==b['both'][v['n']-89]
                    else:assert 'both' not in b
                    if role:
                        method='rank' if s=='abstract' else 'contrast'
                        kind='abstract' if s=='abstract' else 'short' if b['n']<90 else 'body'
                        assert b['codes']==[int(b['raw']>max(base[kind][method][p],guarded[role][method][p]))
                                            for p in BUDGETS]
                    else:assert b['codes']==[None,None]
    for a,b in pairs(records):
        assert all(a[k]==b[k] for k in ('paper','domain','section','excluded'))
        fig=a['section']=='figure'
        assert (a['arm'],b['arm'])==(('original','paraphrase') if fig else ARMS)
        groups[a['domain'] if fig else a['section']]+=1
        for k,x in a['panels'].items():
            y=b['panels'][k]
            assert isinstance(x,str)==isinstance(y,str)
            if isinstance(x,str):assert x!='partner' or y!='partner'
    assert groups==START
    return records

def saved():
    with gzip.open(STORE,'rb') as f:
        assert json.loads(next(f))==version()
        return checked(list(map(json.loads,f)))

def reading(cache,record=False):
    items=list(material(cache))
    with TemporaryFile() as inp,TemporaryFile() as out:
        for a,b in pairs(items):
            inp.write((json.dumps([a,b],ensure_ascii=True,separators=(',',':'))+'\n').encode('ascii'))
        inp.seek(0)
        subprocess.run(['node',str(SOURCE)],cwd=ROOT,stdin=inp,stdout=out,check=True)
        out.seek(0)
        data=list(map(json.loads,out))
    records=checked([x['entry'] for x in data])
    texts=[]
    for x,q in zip(data,items,strict=True):
        r=x['entry']
        value=q['text'].removeprefix('\ufeff').replace('\r\n','\n').replace('\r','\n')
        source=value.encode('utf-16-le')
        for v,t in zip(walk(r),x['texts'],strict=True):
            assert ident_texts(t)==v['key']
            assert [sha(s.encode()) for s in t]==[b['hash'] for b in v['spans']]
            assert v['digest']==sha(source[:2*v['end']].decode('utf-16-le').encode())
            texts.append(t)
    if record:
        buf=enc(version())+b''.join(map(enc,records))
        with STORE.open('xb') as f:f.write(gzip.compress(buf,compresslevel=6,mtime=0))
    assert saved()==records
    return records,texts

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__ or a.record and (not a.cache or STORE.exists()):
        p.error('Use assertions, a local source cache and a fresh path to record.')
    records=reading(a.cache,a.record)[0] if a.cache else saved()
    print(len(records),'passages,',sum(1 for r in records for v in walk(r)),'selections,',
          sum(len(v['spans']) for r in records for v in walk(r)),'windows,',sha(STORE.read_bytes()))
