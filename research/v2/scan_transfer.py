"""Stress the frozen lexical score with formulae, historical papers and previously used three-paragraph controls."""
from pathlib import Path
import argparse,tempfile,json,subprocess,math
from collections import Counter
from scan_score import BASE,INPUTS,NAME,SOURCE,dh,read,records,install,sha,save
from scan_words import WORDS
from scan_input import ROOT,HERE,codeunits
from scan_eval import PICK,RESULT
from paragraph_prepare import ordered
from paper_eval import readgz
from papers import papers
from fresh_score import cached as triples
from fresh_eval import eligible,reason
from fresh_transfer import checked as physical
CLIP=BASE/'ablated.jsonl.gz'
LEDGER=BASE/'transfer.jsonl.gz'
META=BASE/'stress.json'
FILES=['research/v2/scan_transfer.py','research/v2/scan-audit.cjs','research/v2/papers.py',
       'lib/structure.js','lib/scan-windows.js','lib/phrasing.js']
def codes():return {p:dh(ROOT/p) for p in FILES}
def full(d):
    views=[x for x in readgz('paper-views.jsonl.gz') if x['part']!='idm']
    dropped={v['paper'] for v in views if any(v['overlap'].values())}
    counts=Counter();words=Counter()
    for y in readgz('paper-scores.jsonl.gz'):
        if y['complete'] and y['part']!='idm':
            counts[y['paper']]+=1;words[y['paper']]+=y['n']
    sources=(v for key in ['verified','strict'] for v in papers(d,True,key))
    for row,meta in zip(sources,views,strict=True):
        key=row['paper'];text=row['text']
        assert meta['paper']==key and sha(text)==meta['checksum']
        if key in dropped or counts[key]<5 or words[key]<600:continue
        yield dict(source='long',owner=sha(key),group=row['part'],kind='control'),dict(full=True,text=text)
def to_three(d,mode):
    if mode=='cs':
        records_,scores=triples()
        chosen=eligible(records_,scores,'test')[0]
        folder='triples'
    else:
        records_,scores=physical()
        chosen=[v for v in records_ if not v.get('skip') and reason(v,scores)=='ok' and
                (v['group']=='draft' or v.get('main'))]
        folder='triple-physics'
    texts=[]
    for v,w in zip(records(d/folder/'windows.jsonl'),scores,strict=True):
        assert v['id']==w['id'] and sha(v['text'])==w['hash']
        texts.append(v['text'])
    for z in chosen:
        parts=[texts[p['raw']] for p in z['paragraphs']]
        gid='cs' if mode=='cs' else z['role'] if z['group']=='draft' else 'unpaired'
        for kind,k in [('control',1),('mixed',2)]:
            if gid=='unpaired' and kind!='control':continue
            a=parts[0]+'\n\n'
            b=a+parts[k]
            text=b+'\n\n'+parts[3]
            yield (dict(source=mode,group=gid,owner=z['pair'],kind=kind,
                        same=parts[1]==parts[2]),dict(full=False,text=text,target=[codeunits(a),codeunits(b)]))
def corpus(d):
    yield from full(d)
    yield from to_three(d,'cs')
    yield from to_three(d,'physical')
def execute(d,check):
    if check:assert LEDGER.exists() and CLIP.exists()
    begin=['node',str(HERE/'scan-audit.cjs'),str(WORDS)]
    with (d/NAME/'windows.jsonl').open('rb') as u,tempfile.TemporaryFile() as out:
        subprocess.run(begin+['one'],stdin=u,stdout=out,check=True)
        out.seek(0)
        for v,r in zip(map(json.loads,out),records(SOURCE),strict=True):
            assert v['id']==r['id'] and r['hash']==v['hash'] and math.isfinite(v['value'])
        install(out,CLIP,True)
    headers=[];rows=[]
    with tempfile.TemporaryFile() as u,tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as f:
        for header,content in corpus(d):
            headers.append(dict(**header,checksum=sha(content['text'])))
            u.write(json.dumps(content,separators=(',',':')).encode()+b'\n')
        print(Counter(z['group'] for z in headers),flush=True)
        u.seek(0)
        subprocess.run(begin,stdin=u,stdout=out,check=True)
        out.seek(0)
        for h,r in zip(headers,map(json.loads,out),strict=True):
            assert r.pop('sha')==h['checksum']
            item=dict(**h,**r)
            rows.append(item)
            f.write(json.dumps(item,separators=(',',':'),allow_nan=False).encode()+b'\n')
        install(f,LEDGER,True)
    save(META,dict(methods=codes(),selection=dh(PICK),outcomes=dh(RESULT),clip=dh(CLIP),
                    ledger=ordered(rows),length=len(rows),weights=dh(WORDS)),check)
    print(len(rows),dh(META))
def cached():
    spec=read(META)
    assert spec['methods']==codes() and spec['selection']==dh(PICK) and spec['outcomes']==dh(RESULT)
    assert spec['weights']==dh(WORDS) and spec['clip']==dh(CLIP)
    rows=list(records(LEDGER))
    assert spec['ledger']==ordered(rows) and spec['length']==len(rows)
    assert len({(v['source'],v['owner'],v['kind']) for v in rows})==len(rows)
    for r in rows:
        for key in ('raw','drop'):
            x=r[key]
            if r['k']:
                assert math.isfinite(x['value']) and 0<=x['at']<=r['n']-120
                if 'trueWords' in r:assert 0<=x['overlap']<=min(r['trueWords'],120)
            else:assert x is None
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args();execute(a.cache,a.check);cached()
