"""Recover the declared boundary screen and check the same text before and after."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from journal_extract import HERE,ROOT,RECEIPT,LABELS,sha,key,load,screen,public

def summary(labels,rows):
    sample=labels['sample']['selection']
    assert len(sample)==120
    assert key(labels)=='1864b0a50f57c4a75ae6aa86d866cadea1dc136e52ad72636ce9a277791ccad8'
    assert key(labels['sample'])==labels['sampleHash']
    by={r['id']:r for r in rows if 'decisions'in r}
    assert set(by)=={r['id'] for r in sample}
    changes=[];wrong=[[],[]];cases=[]
    expected=set(labels['expectedEnd'])
    for i,r in enumerate(sample,1):
        if i in labels['unknown']:continue
        y=i in expected
        a=by[r['id']]['decisions']
        assert len(a)==2 and all(r['a']<v<=r['b'] for ends in a for v in ends)
        for j,ends in enumerate(a):
            if bool(ends)!=y:wrong[j].append(i)
        cases.append(dict(i=i,truth=y,old=a[0],now=a[1]))
    for row in rows:
        assert row['old']-row['now']==len(row['stops'])
        if row['stops']:
            assert row['inputs']>=0 and len(row['scores'])==64
            changes.append(row)
    fixed=sorted(set(wrong[0])-set(wrong[1]));lost=sorted(set(wrong[1])-set(wrong[0]))
    return dict(total=labels['sample']['records'],changedPapers=len(changes),
        removedStops=sum(len(r['stops']) for r in changes),inputsCompared=sum(r['inputs'] for r in changes),
        changedRows=changes,reviewed=cases,errorsBefore=wrong[0],errorsAfter=wrong[1],fixed=fixed,newErrors=lost,
        meetsScreen=len(fixed)>=15 and not lost)
def run(d,labels):
    raw=load(d)
    group,n=screen(raw)
    assert dict(records=len(raw),source=key([(i,sha(t)) for i,t in raw]),found=n,
                articles=len(group),selection=public(group[:120]))==labels['sample']
    markers={r['id']:dict(a=r['a'],b=r['b']) for r in group[:120]}
    with tempfile.TemporaryFile() as a,tempfile.TemporaryFile() as b:
        for ident,s in raw:
            a.write(json.dumps(dict(id=ident,source=s,**markers.get(ident,{}))).encode()+b'\n')
        a.seek(0)
        subprocess.run(['node',str(HERE/'journal-audit.cjs')],stdin=a,stdout=b,check=True)
        b.seek(0)
        rows=list(map(json.loads,b))
    assert [r['id'] for r in rows]==[i for i,t in raw]
    sub=[r for r in rows if r['stops'] or 'decisions' in r]
    return dict(rowsHash=key(rows),wordCount=sum(x['words'] for x in rows),selection=sub)
def check(source,write):
    labels=json.loads(LABELS.read_bytes())
    receipts=run(source,labels) if source else json.loads(RECEIPT.read_bytes())['audit']
    out=summary(labels,receipts['selection'])
    out['audit']=receipts
    out['methods']={p:sha((ROOT/p).read_bytes()) for p in ['lib/journal.js','lib/typesetting.js',
        'lib/structure.js','lib/signals.js','research/v2/journal-audit.cjs','research/v2/journal_extract.py','research/v2/journal_check.py']}
    if write:
        assert source
        with RECEIPT.open('x',encoding='utf8',newline='\n') as file:json.dump(out,file,indent=1);file.write('\n')
    else:assert out==json.loads(RECEIPT.read_bytes())
    print('Scored',out['total'],'changes',out['changedPapers'],out['removedStops'],out['inputsCompared'])
    print('Errors',len(out['errorsBefore']),'to',len(out['errorsAfter']),'remaining',out['errorsAfter'],'new',out['newErrors'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path,nargs='?')
    p.add_argument('--record',action='store_true')
    args=p.parse_args()
    check(args.source,args.record)
