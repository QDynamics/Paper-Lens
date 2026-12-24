"""Produce public reader excerpts and evaluate the fixed manual localization proxy."""
import hashlib
import json
from pathlib import Path
import sys
from physics import extract
from measure import dump,load

def make(d,strict=False,fresh=False):
    strict=strict or fresh
    folder=d/('strict' if strict else 'verified')
    part='strict' if strict else 'physics2'
    rows=load(folder/'windows.jsonl')
    candidate={x['paper'] for x in rows if x['part']==part and x['origin']=='abstract' and 80<=x['n']<=360}
    for role in ['introduction','figure']:
        candidate.intersection_update({x['paper'] for x in rows if x['origin']==role and x['size']==120})
    data=[]
    target=sorted(candidate,key=lambda p:hashlib.sha256(('reading:'+p).encode()).hexdigest())
    for p in (target[10:20] if fresh else target[:10]):
        blocks,status=extract(folder/'xml'/(p+'.xml'))
        assert status=='ok'
        for role in ['abstract','introduction','figure']:
            text=blocks[role]
            data.append(dict(paper=p,role=role,text=text,digest=hashlib.sha256(text.encode()).hexdigest()))
    assert len(data)==30
    dest=d/('reading-fresh.json' if fresh else 'reading-strict.json' if strict else 'reading.json')
    if dest.exists():assert data==json.loads(dest.read_text(encoding='utf8'))
    else:dump(dest,data)
    return data

if __name__=='__main__':make(Path(sys.argv[1]),'--strict' in sys.argv,'--fresh' in sys.argv)
