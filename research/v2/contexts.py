"""Extract preregistered 60-token contexts from public, previously annotated revisions."""
import collections
import duckdb
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from transfer import reference
from expand import verify, key
from measure import HERE, OUT, load, dump

SPEC={
    'opai-test.parquet':'bbc13be5fcb8c162bc07a753959577feb596e49f9784b931c94f583abd356884',
    'opai-test-gpt-5.4-nano.parquet':'f9f5ff9eceedf5132073042becfd2fa7d6ee65ab4fabebe9c22ddda1e840c3e7',
    'opai-test-gemini-2.5-flash.parquet':'091b15daf4c12280d527966489d52dd03863ce1db2d0fe0b0227929d1b4e3852',
    'opai-test-qwen3-8b.parquet':'14a7176a97d0d1b0ce9b1306cf9c7180fcf5df0b2d77d53e4f49903599353287',
    'opai-train-gemini-2.5-flash.parquet':'2f724c1e82a589a4aaa437327527293243e8b619b01ec74c960fd8bcb5e3ee6e'
}

def main(d):
    db=duckdb.connect()
    sql='SELECT document_hash_id, generator,version,text,ai_spans_char FROM read_parquet(?) WHERE version_index IN (0,1,4,8) ORDER BY 1,3'
    samples=[]
    ids=set()
    test={}
    seen=set()
    for filename,digest in SPEC.items():
        path=d/filename
        verify(path,digest)
        if 'train' in filename:continue
        for name,stream,part,t,a in db.execute(sql,[str(path)]).fetchall():
            if filename=='opai-test.parquet':seen.add(name)
            gold=json.loads(a) if isinstance(a,str) else a
            assert all(0<=l<r<=len(t) for l,r in gold)
            if part=='v0':
                assert not gold
                if name in test:
                    assert test[name]['text']==t
                    continue
                test[name]=dict(set='test-original',paper=key(name),text=t)
            sample=dict(set='test',paper=key(name),origin='base' if part=='v0' else stream,part=part,text=t,gold=gold,novel=name not in seen)
            samples.append(sample)
            ids.add((stream,name))
    assert len(test)==552 and len(seen)==266
    original={p:t for p,t in db.execute("SELECT document_hash_id,text FROM read_parquet(?) WHERE version='v0'",[str(d/'opai-train-gemini-2.5-flash.parquet')]).fetchall()}
    assert len(original)==2647 and not set(original)&set(test)
    observed=set()
    for name in sorted(original,key=lambda p:key('context:'+p))[:1200]:
        t=original[name]
        if t in observed:continue
        observed.add(t)
        samples.append(dict(set='cal',paper=key(name),part='v0',origin='base',text=t,gold=[],novel=False))
    samples.extend(dict(set='physics',paper=x['paper'],part='v0',origin='base',text=x['text'],gold=[],novel=False)
        for x in load(d/'verified/windows.jsonl') if x['origin']=='abstract' and x['part']=='physics2')
    data=list(reference(d))+list(test.values())+samples
    payload=b'\n'.join(json.dumps(r).encode() for r in data)
    results=subprocess.run(['node','--max-old-space-size=4608',str(HERE/'contexts.cjs')],input=payload,stdout=subprocess.PIPE,check=True)
    rows=[json.loads(s) for s in results.stdout.splitlines()]
    log={'inputs':dict(collections.Counter(r['set'] for r in samples)),
         'candidates':1200,'duplicates':1200-len(observed),'testIDs':len(test),'initial':len(seen),
         'skipped':dict(collections.Counter(r['set']+'-'+r['skip'] for r in rows if 'skip' in r)),
         'priorOverlap':sorted(set(r['paper'] for r in rows if r['overlap']))}
    rows=[r for r in rows if 'skip' not in r]
    log['windows']=len(rows)
    assert len(set(r['id'] for r in rows))==len(rows)
    dest=d/'contexts'/'windows.jsonl'
    dest.parent.mkdir(exist_ok=True)
    content=b''.join(json.dumps(r,ensure_ascii=False).encode()+b'\n' for r in rows)
    if dest.exists() and dest.read_bytes()!=content:raise ValueError('Choose a new study folder.')
    dest.write_bytes(content)
    dump(OUT/'contexts-input.json',log)
    print({k:v for k,v in log.items() if k!='priorOverlap'},'prior overlap',len(log['priorOverlap']))

if __name__=='__main__':main(Path(sys.argv[1]))
