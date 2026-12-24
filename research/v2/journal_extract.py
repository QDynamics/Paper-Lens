"""A text-only boundary audit for inline citations in historical physics abstracts."""
from pathlib import Path
import argparse
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LABELS = HERE / 'journal-labels.json'
RECEIPT = HERE / 'journal-review.json'
STYLE = re.compile(r'\\(?:text(?:bf|it|rm)|emph|it|bf)\b|[{}~]')
PROBE = re.compile(r'\b(?:[A-Z][A-Za-z]{0,7}\.\s*){1,5}(?:[A-Z]\s+)?\s*([\d]{1,4})\b')

def sha(s):
    return hashlib.sha256(s.encode('utf8') if type(s)==str else s).hexdigest()
def key(seq):
    return sha(json.dumps(seq,sort_keys=True,separators=(',',':')))
def utf(s):
    return len(s.encode('utf-16-le'))//2
def load(source):
    by={}
    root=source/'timeline'/'records'
    files=sorted(root.glob('group-*.json'))
    assert len(files)==219
    for file in files:
        for name,versions in json.loads(file.read_bytes()).items():
            assert versions[0]['version']==1
            ident=sha('paper-lens-inline-periods/1:'+name)
            source=versions[0]['abstract']
            assert ident not in by
            by[ident]=source
    assert len(by)==13957
    return sorted(by.items())
def screen(rows):
    candidates=[]
    count=0
    for ident,s in rows:
        text=STYLE.sub(lambda m:' '*len(m[0]),s)
        hits=list(PROBE.finditer(text))
        count+=len(hits)
        if not hits:continue
        m=hits[0]
        a=m.start();b=m.start(1)
        window=s[max(0,a-18):min(len(s),b+28)]
        candidates.append(dict(id=ident,body=sha(s),a=utf(s[:a]),b=utf(s[:b]),snippet=window))
    return candidates,count
def public(rows):
    return [{k:v for k,v in r.items() if k!='snippet'} for r in rows]
def labels(source):
    offered=load(source)
    group,n=screen(offered)
    return dict(records=len(offered),source=key([(i,sha(s)) for i,s in offered]),
                found=n,articles=len(group),selection=public(group[:120])),group
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--show',type=int,help='First one-based item for developer reading.')
    a=p.parse_args()
    data,rows=labels(a.source)
    print(data['records'],data['found'],data['articles'],key(data))
    if a.show:
        for i,row in enumerate(rows[a.show-1:min(120,a.show+39)],a.show):
            print(i,' '.join(row['snippet'].split()))
