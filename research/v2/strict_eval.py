"""Fixed-budget transfer to new historical articles. No tuning on the new papers."""
import csv
import gzip
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from validation import REF, join
from measure import HERE, ROOT, OUT, dump, load
from guard import ROLES, point
from transfer import reference

def read(name):
    return json.loads((OUT/name).read_text(encoding='utf8'))

def table(name):
    with (OUT/name).open(encoding='utf8') as f:return list(csv.DictReader(f))

def info(d):
    topics=set()
    rx=re.compile(r'\b(?:quantum|qubits?|spin[- ]coherence)\b',re.I)
    for p in table('physics-index.csv'):
        if p['status']!='ok':continue
        doc=ET.parse(d/'verified'/'xml'/(p['paper']+'.xml'))
        t=doc.find('./front/article-meta/title-group/article-title')
        if t is not None and rx.search(' '.join(t.itertext())):topics.add(p['paper'])
    known=list(reference(d))
    known.extend(dict(set='ref',text=r['text']) for r in load(d/'contexts'/'windows.jsonl')
        if r['set']=='cal' and r['span']==-1)
    # The overlap program preserves only flagged group IDs, never text.
    payload=(d/'strict'/'windows.jsonl').read_bytes().strip()+b'\n'+b'\n'.join(json.dumps(r).encode() for r in known)
    run=subprocess.run(['node','--max-old-space-size=4096',str(HERE/'overlap.cjs')],input=payload,stdout=subprocess.PIPE,check=True)
    return dict(titleSubset=sorted(topics),exclusions=json.loads(run.stdout))

def compare(rows,ids,bounds):
    result={'papers':len(ids),'roles':{}}
    for role,panel in ROLES.items():
        allrows=[r for r in rows if r['paper'] in ids and r['origin']+str(r['size'])==role]
        eligible=[r for r in allrows if r['complete'] and (panel!='abstract' or 80<=r['n']<=360)]
        assert len(set(r['paper'] for r in eligible))==len(eligible)
        rec=result['roles'][role]=dict(extracted=len(allrows),eligible=len(eligible),skipped=len(ids)-len(eligible),
            skippedClipping=sum(not r['complete'] for r in allrows),methods={})
        for method,config in bounds[role].items():
            sub=rec['methods'][method]={}
            for p in ['p05','p01']:
                t=REF[panel][method][p]
                limit=max(t,config[p])
                sub[p]=dict(base=t,bound=limit,unadjusted=point(eligible,method,t),guarded=point(eligible,method,limit))
    return result

def main(folder):
    cached=folder=='--cached'
    index=table('strict-index.csv')
    other=table('physics-index.csv')
    ids={p['paper'] for p in index if p['status']=='ok'}
    assert len(index)==len(set(p['paper'] for p in index))==1000
    assert not {p['paper'] for p in index}&{p['paper'] for p in other}
    assert not {p['doi'].lower() for p in index if p['doi']}&{p['doi'].lower() for p in other if p['doi']}
    archive=OUT/'strict-scores.jsonl.gz'
    if cached:
        selection=read('strict-overlap.json')
        with gzip.open(archive,'rt',encoding='utf8') as f:rows=[json.loads(l) for l in f]
    else:
        d=Path(folder)
        rows=join(d/'strict')
        selection=info(d)
        dump(OUT/'strict-overlap.json',selection)
        archive.write_bytes(gzip.compress(b''.join(json.dumps(r,separators=(',',':')).encode()+b'\n' for r in rows),mtime=0))
    assert {r['paper'] for r in rows}<=ids
    guard=json.loads((ROOT/'lib/physics-guard.json').read_text(encoding='utf8'))
    broad=set(selection['titleSubset'])
    subset=broad & {p['paper'] for p in other if p['split']=='physics2'}
    filtered=ids-set(selection['exclusions'])
    report=dict(candidates=len(index),valid=len(ids),units=len(rows),excluded=len(ids-filtered),titleSubset=len(broad),
        earlierTitleHoldout=compare(read('physics-scores.json'),subset,guard),all=compare(rows,ids,guard),screened=compare(rows,filtered,guard))
    for panel in ['earlierTitleHoldout','all','screened']:
        print(panel,report[panel]['papers'],'papers')
        for tag,val in report[panel]['roles'].items():
            print(tag,val['eligible'],', '.join(m+' %.1f->%.1f'%tuple(100*cfg['p05'][q]['rate'][2] for q in ('unadjusted','guarded')) for m,cfg in val['methods'].items()))
    if cached:assert read('strict.json')==report
    else:dump(OUT/'strict.json',report)

if __name__=='__main__':main(sys.argv[1])
