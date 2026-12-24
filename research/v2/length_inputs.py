"""§47. Parse the locked editing tasks and check the release against retained controls."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
from length_drafts import HERE,ROOT,LOCK,transform,manifest,validate,sha
from new_revision_prepare import retained
from new_revision_score import probe,inspect,read,DEV,APPLICATION,PARITY,verify_apps
from notes_transfer import reference,phrases,LEDGER as REFNOTE,stamp,encode

INPUT = HERE/'length-inputs.jsonl.gz'
ARMS = ('initial','original','light','rewrite')
WINDOWS = 'windows.jsonl'
def key(number,arm):
    return f'qt-{number:03}-{arm}'

def methods():
    paths = [LOCK,HERE/'length_inputs.py',HERE/'field-windows.cjs',HERE/'length-field.cjs',
             ROOT/'lib'/'typesetting.js',HERE/'new-revision-application.cjs',
             DEV,APPLICATION,PARITY,REFNOTE,HERE/'notes_transfer.py',ROOT/'lib'/'version-comparison.js',
             ROOT/'lib'/'version-reference.js',ROOT/'lib'/'version-words.js',ROOT/'lib'/'revision.js']
    return {**stamp(),**{p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in paths}}

def run_node(name,rows):
    r=subprocess.run(['node',str(HERE/name)],cwd=ROOT,check=True,
                     input=b''.join(encode(x) for x in rows),stdout=subprocess.PIPE)
    return [json.loads(line) for line in r.stdout.splitlines()]

def prepare(cache):
    assert validate()==manifest(cache)
    variants=dict(transform(cache))
    originals={r['number']:(r['code'],last) for r,_,last,_ in retained(cache) if r['number']>60}
    assert len(variants)==len(originals)==55
    raw={i:{**docs,'original':originals[i][1]} for i,docs in variants.items()}
    inputs=run_node('length-field.cjs',(dict(paper=i,raw=r) for i,r in raw.items()))
    cases=[dict(key=key(i,k),text=g[k]) for i,g in raw.items() for k in ARMS]
    scores=run_node('notes-transfer.cjs',cases)
    notes={z['key']:z for z in scores}
    assert list(notes)==[r['key'] for r in cases]
    pairs=probe(dict(prior=g['initial'],variants={k:g[k] for k in ARMS[1:]}) for g in raw.values())
    info,baseline,wordsets,design=reference(cache)
    rows=[encode(dict(schema='paper-lens-length-inputs/1',methods=methods(),reference=info))]
    texts=[]
    for (i,docs),x,edits in zip(raw.items(),inputs,pairs,strict=True):
        assert i==x['paper']
        code=originals[i][0]
        meta=dict(number=i,code=code,edits=edits,fields={},notes={})
        for arm in ARMS:
            v=x['panels'][arm]
            rid=key(i,arm)
            obs=notes[rid]
            assert obs['hash']==sha(docs[arm].encode()) and obs['n']==v['n']
            meta['fields'][arm]=v
            obs['paper']=sha(code.encode())
            obs['match']=dict(exact=obs['hash'] in baseline or obs.get('input') in baseline,
                              phrase=any(w in wordsets for w in phrases(docs[arm])),sharedID=code in design)
            meta['notes'][arm]=obs
            if 'skip' in v:
                continue
            text=v.pop('text')
            assert sha(text.encode())==v['hash'] and obs['hash']==v['rawTextHash']
            v['id']=rid
            texts.append(encode(dict(id=rid,text=text)))
            if 'release' in v:
                alt=v['release']
                alt['id']=rid+'-release'
                latest=alt.pop('text')
                assert sha(latest.encode())==alt['hash']
                texts.append(encode(dict(id=alt['id'],text=latest)))
        rows.append(encode(meta))
    return b''.join(rows),b''.join(texts)

def verify(buf=None):
    locked=validate()
    payload=buf if buf is not None else gzip.decompress(INPUT.read_bytes())
    h,*lines=map(json.loads,payload.splitlines())
    assert h['schema']=='paper-lens-length-inputs/1' and h['methods']==methods()
    assert len(lines)==len(set(x['code'] for x in lines))==55
    old,*past=map(json.loads,gzip.decompress(REFNOTE.read_bytes()).splitlines())
    assert old['reference']==h['reference']
    notes={x['key']:x for x in past}
    settings=read(DEV)['cuts']
    archive=read(APPLICATION)['items']
    verify_apps(archive,PARITY)
    current=archive
    for change in read(PARITY)['changes']:
        index=change['number']-1
        for k,v in change['difference'].items():
            current[index]['edits'][change['arm']][k]=v['release']
    for row,proof in zip(lines,locked['rows'],strict=True):
        i=row['number']
        assert i==proof['number']
        assert current[i-1]['number']==i
        assert row['edits']['original']==current[i-1]['edits']['original']
        for k in ARMS:
            v=row['fields'][k]
            m=row['notes'][k]
            assert m['key']==key(i,k) and m['paper']==sha(row['code'].encode()) and v['n']==m['n']
            if k in ('initial','original'):
                assert notes[m['key']]==m
            if k!='original':
                assert (m['hash'],m['n'])==(proof[k]['hash'],proof[k]['n'])
            assert 'text' not in v and 'text' not in m
            if k!='initial':
                e=row['edits'][k]
                inspect(e,settings)
                if 'skip' not in e:
                    assert (e['a'],e['b'])==(row['fields']['initial']['n'],v['n'])
            if 'skip' not in v:
                assert v['id']==m['key'] and v['rawTextHash']==m['hash']
                release=v.get('release',v)
                if 'release' in v:
                    assert release['hash']!=v['hash'] and release['id']==v['id']+'-release'
                    assert release['spaces'] and 'text' not in release
                if m['state']=='ready':
                    assert release['hash']==m['input']
    changed={(x['number'],k):v['release']['spaces'] for x in lines for k,v in x['fields'].items() if 'release' in v}
    assert changed=={(62,'original'):[355],(79,'rewrite'):[571,701],(102,'initial'):[1055],(102,'light'):[1026]}
    return lines

def install(cache,folder,record):
    payload,windows=prepare(cache)
    rows=verify(payload)
    if record:
        with INPUT.open('xb') as f:f.write(gzip.compress(payload,mtime=0))
    assert gzip.decompress(INPUT.read_bytes())==payload
    if folder:
        folder.mkdir(parents=True,exist_ok=True)
        p=folder/WINDOWS
        if not p.exists():
            with p.open('xb') as f:f.write(windows)
        assert p.read_bytes()==windows
    print('Verified',len(rows),'sets and',len(windows.splitlines()),'complete windows',sha(payload))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path)
    p.add_argument('--stage',type=Path)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__:p.error('Assertions required.')
    if a.record and INPUT.exists():raise FileExistsError(INPUT)
    if a.source:install(a.source,a.stage,a.record)
    elif a.stage or a.record:p.error('Provide a source cache.')
    else:print('Retained version and note controls verified',len(verify()))
