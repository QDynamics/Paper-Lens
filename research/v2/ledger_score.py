"""Offline descriptive frequencies and separate development/evaluation ledgers."""
import json,gzip,sys,tempfile,subprocess
from pathlib import Path
from measure import OUT,HERE,dump,load
from strict_eval import read

def refs(d):
    for row in load(d/'windows.jsonl'):
        if row['part']=='cal' and row['set']=='body' and row['origin']=='arxiv':
            yield dict(part='archive',paper=row['id'],text=row['text'])
    for row in load(d/'verified'/'windows.jsonl'):
        if row['part']=='physics1' and row['size']==120:
            yield dict(part=row['origin']+'120',paper=row['paper'],text=row['text'])

def sensitivity(d):
    selected=read('strict-overlap.json')
    seen={r['id'] for r in load(d/'body-study'/'sensitivity.jsonl') if r['seen']}
    eligible={}
    for path in ('strict','transfer'):
        with gzip.open(OUT/(path+'-scores.jsonl.gz')) as f:
            for l in f:
                rec=json.loads(l)
                if rec['size']!=120:continue
                eligible[path+':'+rec['id']]=rec['complete'] and (rec['paper'] not in selected['exclusions'] if path=='strict' else rec['clean'])
    for r in read('physics-scores.json'):
        if r['size']==120 and r['part']=='physics2':eligible['verified:'+r['id']]=r['complete']
    for part in ['verified','strict','transfer']:
        for r in load(d/part/'windows.jsonl'):
            if r['size']!=120 or r['part']=='physics1':continue
            flag=part+':'+r['id']
            yield dict(part='sensitivity',group=part,paper=r['paper'],case=r['set'],origin=r['origin'],
                section=r['section'] if part=='transfer' else r['origin'],edited=r.get('edit',False),
                clean=eligible[flag],seen=flag in seen,text=r['text'])
def main(d,part):
    root=d/'body-study'
    if part=='develop':
        with (root/'derive.jsonl').open('rb') as f:
            proc=subprocess.run(['node',str(HERE/'ledger-count.cjs')],stdin=f,stdout=subprocess.PIPE,check=True)
        payload=json.loads(proc.stdout)
        for op in ('paraphrase','summary'):
            print(op,payload[op]['n'],len(payload[op]['weights']),flush=True)
        counts=OUT/'ledger-counts.json'
        if counts.exists():assert read(counts.name)==payload
        else:dump(counts,payload)
    else:
        assert part=='prospective' and (OUT/'ledger-development.json').is_file()
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        if part=='develop':
            for q in refs(d):f.write(json.dumps(q).encode()+b'\n')
        for name in (['develop'] if part=='develop' else ['prospective','unseen','ood']):
            with (root/(name+'.jsonl')).open('rb') as g:
                for l in g:f.write(l)
        if part=='prospective':
            for q in sensitivity(d):f.write(json.dumps(q).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'ledger-score.cjs')],stdin=f,stdout=out,check=True)
        out.seek(0)
        summary={}
        target=OUT/('ledger-'+part+'-scores.jsonl.gz')
        exists=target.exists()
        if exists:
            with gzip.open(target) as old:
                for a,b in zip(old,out,strict=True):assert a==b
        else:
            with target.open('xb') as stream,gzip.GzipFile(fileobj=stream,mode='wb',mtime=0) as g:
                for l in out:
                    assert b'"text":' not in l
                    g.write(l)
        out.seek(0)
        for line in out:
            r=json.loads(line)
            summary[r['part']]=summary.get(r['part'],0)+1
        print(summary)
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2])
