"""Verify the new variants before looking at any scores. Only count visible abstract tokens."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from new_revision_prepare import HERE,SCREEN,retained,check_screen
from new_revision_drafts import apply_text

DRAFTS = HERE/'length-drafts.jsonl'
LOCK = HERE/'length-lock.json'
PLAN = HERE/'length-plan.md'
ROOT = HERE.parents[1]

def sha(b):
    return hashlib.sha256(b).hexdigest()

def lines():
    edits = [json.loads(x) for x in DRAFTS.read_text('utf8').splitlines()]
    assert 0<len(edits)<=55
    for i,row in enumerate(edits,61):
        assert set(row)=={'n','L','R'} and row['n']==i
        assert isinstance(row['L'],list) and len(row['L'])>=1
        assert all(isinstance(x,list) and len(x)==2 and all(isinstance(y,str) for y in x) for x in row['L'])
        assert isinstance(row['R'],str) and row['R']==row['R'].strip()
    return edits

def transform(cache):
    pool = {r['number']:s for r,s,_,_ in retained(cache) if r['number']>60}
    assert sorted(pool)==list(range(61,116))
    for row in lines():
        number=row['n']
        first=pool[number]
        try:
            light=apply_text(first,row['L'],'L')
            rewrite=apply_text(first,row['R'],'R')
        except (AssertionError,ValueError) as e:
            raise ValueError('Edit check failed for '+str(number)+' '+str(e)) from None
        assert len({first,light,rewrite})==3
        yield number,dict(initial=first,light=light,rewrite=rewrite)

def status(cache):
    texts = list(transform(cache))
    flat = [v for _,row in texts for v in row.values()]
    assert len(flat)==len(set(flat))
    js = """
const fs=require('node:fs');
const {structure}=require('./lib/structure');
const docs=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(docs.map(t=>structure(t.replace(/\\r\\n?/g,'\\n'),'auto','abstract').tokens.length)));
"""
    r=subprocess.run(['node','-e',js],input=json.dumps(flat).encode(),cwd=ROOT,check=True,stdout=subprocess.PIPE)
    ns=iter(json.loads(r.stdout))
    for number,row in texts:
        out=dict(number=number)
        for arm,text in row.items():
            out[arm]=dict(hash=sha(text.encode('utf8')),n=next(ns))
        yield out
    assert next(ns,None) is None

def identity():
    return {x.relative_to(ROOT).as_posix():sha(x.read_bytes()) for x in (DRAFTS,PLAN,SCREEN,Path(__file__),
        ROOT/'lib'/'structure.js',ROOT/'lib'/'prose.js',HERE/'new_revision_drafts.py')}

def manifest(cache):
    rows=list(status(cache))
    assert len(rows)==55 and rows[-1]['number']==115
    return dict(schema='paper-lens-length-lock/1',creator='gpt-6.3-astra',materials=identity(),rows=rows)

def validate():
    x=json.loads(LOCK.read_bytes())
    assert x['schema']=='paper-lens-length-lock/1' and x['creator']=='gpt-6.3-astra'
    assert x['materials']==identity()
    assert len(x['rows'])==55
    for a,b in zip(x['rows'],lines(),strict=True):
        assert a['number']==b['n'] and sha(b['R'].encode('utf8'))==a['rewrite']['hash']
    assert [r['number'] for r in check_screen()][60:]==list(range(61,116))
    return x

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path)
    p.add_argument('--from-id',type=int,default=61)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--words',action='store_true')
    g.add_argument('--seal',action='store_true')
    a=p.parse_args()
    if not __debug__:p.error('Assertions required.')
    if a.words or a.seal:
        if not a.source:p.error('Use --source with the original cache.')
    if a.words:
        for r in status(a.source):
            if r['number']>=a.from_id:print(r['number'],*(r[side]['n'] for side in ('initial','light','rewrite')))
    else:
        m=manifest(a.source) if a.source else None
        if a.seal:
            with LOCK.open('xb') as f:
                f.write((json.dumps(m,sort_keys=True,separators=(',',':'))+'\n').encode())
        saved=validate()
        if m is not None:assert saved==m
        print('Checked',len(saved['rows']),'initial abstracts and their two variants',sha(LOCK.read_bytes()))
