"""Count paired wording changes on held-back public training texts."""
import json
import subprocess
from pathlib import Path
import sys
import duckdb
from measure import HERE,OUT,load,dump
from expand import key,verify
from contexts import SPEC

def train(d):
    db=duckdb.connect()
    first=d/'opai-train-gemini-2.5-flash.parquet'
    other=d/'opai-train-gpt-5.4.parquet'
    verify(first,SPEC[first.name])
    verify(other,'f1cdf0f82bdc8bc7c12034832ec5b6d0ee5309b4202c4afe2ba299042ee7c705')
    avoid=set()
    for p in [first,other]:
        q="SELECT document_hash_id, list(text ORDER BY version) FROM read_parquet(?) WHERE version IN ('v0','v4','v8') GROUP BY 1 ORDER BY 1"
        pairs=db.execute(q,[str(p)]).fetchall()
        if p==first:
            avoid=set(sorted([name for name,_ in pairs],key=lambda a:key('context:'+a))[:1200])
        for name,values in pairs:
            assert len(values)==3
            if name not in avoid:yield dict(stream=p.name,paper=key(name),values=values)

def held(d):
    for folder,sets in [('',{'abstract','body'}),('verified',{'physics'}),('strict',{'physics'}),('extra',{'revised','mix'}),
              ('contexts',{'test','cal'}),('editing',{'apt','gen'}),('transfer',{'idm'})]:
        with (d/folder/'windows.jsonl').open('rb') as f:
            for l in f:
                v=json.loads(l)
                if v['set'] not in sets:continue
                if folder in ('verified','strict') and v['origin']!='abstract':continue
                if folder=='transfer' and v['section']!='abstract':continue
                if folder=='contexts' and v['span']!=-1:continue
                yield dict(hold=v['text'])

def main(d):
    records=list(train(d))
    print('Pairs before screen',len(records),flush=True)
    raw=b'\n'.join(json.dumps(r).encode() for r in records)+b'\n'+b'\n'.join(json.dumps(r).encode() for r in held(d))
    r=subprocess.run(['node','--max-old-space-size=3500',str(HERE/'wordcounts.cjs')],input=raw,stdout=subprocess.PIPE,check=True)
    m=json.loads(r.stdout)
    print('Training groups',{k:v['n'] for k,v in m['training'].items()},'removed',len(m['excluded']),'terms',len(m['weights']))
    out=OUT/'phrase-counts.json'
    if out.exists():assert json.loads(out.read_bytes())==m
    else:dump(out,m)
if __name__=='__main__':main(Path(sys.argv[1]))
