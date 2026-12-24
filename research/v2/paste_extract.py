"""Section 43. Fixed source selection, with no new model training or downloads."""
from pathlib import Path
import argparse
import gzip
import json
import subprocess
from editing import arxiv,digest
from editing_eval import choose
from instrument_select import packages
from instrument_lock import lock
from speed_full import index,HERE,ROOT,RELEASE
OUT=HERE/'paste-scores.jsonl.gz'
BATCHES={'generated':997,'structure_and_organization':195,'grammar_and_mechanics':195}
ROLES=('abstract','introduction','figure')
METHODS=['research/v2/paste-input.cjs','research/v2/paste_extract.py','lib/manuscript.js','lib/journal.js',
         'lib/abstract-scan.js','lib/signals.js','lib/section-scope.js','lib/prose.js','lib/typesetting.js','lib/structure.js']
def stamp():
    return {k:digest((ROOT/k).read_text('utf8')) for k in METHODS}
def encode(x):
    return (json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n').encode()
def frozen(name):
    with gzip.open(HERE/'results'/name,'rb') as f:
        for line in f:yield json.loads(line)
def selected():
    rows=[x for x in frozen('editing-scores.jsonl.gz') if x['set']=='gen' and x['clean'] and x['complete']]
    originals={x['paper']:x for x in rows if x['origin']=='original'}
    pairs={}
    for kind,n in BATCHES.items():
        targets=choose(x for x in rows if (x['part']=='generated' if kind=='generated' else x.get('operation')==kind))
        pairs[kind]=[(originals[i]['id'],targets[i]['id']) for i in sorted(originals.keys()&targets.keys())]
        assert len(pairs[kind])==n
    wanted={k for panel in pairs.values() for pair in panel for k in pair}
    refs={r['id']:r for r in frozen('raw-scores.jsonl.gz') if r['id'] in wanted}
    assert wanted==refs.keys()
    return refs,pairs

def entries(d):
    refs,pairs=selected()
    group={}
    for r in arxiv(d,{}):
        k=r['paper']+'-'+r['origin']+'-abstract-0'
        if k in refs:
            assert k not in group and digest(r['text'])==refs[k]['rawHash']
            group[k]=r['text']
    assert refs.keys()==group.keys()
    for k in sorted(group):
        yield dict(key=digest(k),role='abstract',text=group[k])
    print('GEN',len(group),'inputs',flush=True)
    seen=set()
    for (meta,original),draft in zip(packages(d),lock(),strict=True):
        p=meta['paper']
        assert p==draft['paper'] and p not in seen
        seen.add(p)
        for role in ROLES:
            for side,item in zip(('original','draft'),(original,draft),strict=True):
                yield dict(key=digest(p)+'/'+role+'/'+side,role=role,text=item[role])
    assert len(seen)==60
    print('Measurement',len(seen),'paper pairs',flush=True)
    for x,r in zip(index(d),json.loads(RELEASE.read_bytes())['trials'],strict=True):
        assert x['owner']==r['id'] and digest(x['text'])==r['hash']
        yield dict(key=x['owner'],role='paper',text=x['text'])
    print('Full articles checked',flush=True)
def build(d):
    # Sequential chunks bound RAM and pipe buffers. Nothing is written into the source cache.
    keys=set();sub=[];data=[encode(dict(methods=stamp(),schema='paper-lens-entry/1'))]
    def run():
        if not sub:return
        packet=b''.join(map(encode,sub))
        r=subprocess.run(['node',str(HERE/'paste-input.cjs')],input=packet,stdout=subprocess.PIPE,cwd=ROOT,check=True)
        for line,w in zip(r.stdout.splitlines(),sub,strict=True):
            value=json.loads(line)
            assert value['key']==w['key'] and value['role']==w['role']
            assert value['source']==digest(w['text']) and value['key'] not in keys
            keys.add(value['key'])
            data.append(encode(value))
        sub.clear()
        print(len(data)-1,'checked',flush=True)
    for row in entries(d):
        sub.append(row)
        if len(sub)>=(64 if row['role']=='paper' else 400):run()
    run()
    return b''.join(data)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('cache',type=Path)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if a.record and OUT.exists():raise FileExistsError(OUT)
    buf=build(a.cache)
    if a.record:
        with OUT.open('xb') as f:f.write(gzip.compress(buf,mtime=0))
    assert gzip.decompress(OUT.read_bytes())==buf
    print('Verified',OUT.name,len(buf),flush=True)
if __name__=='__main__':main()
