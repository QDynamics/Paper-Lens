"""Check the two-draft workspace on nested source selections of known extent."""
import argparse
from collections import defaultdict,Counter
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryFile

from edge_inputs import HERE, ROOT, STORE, BUDGETS, LOCAL, saved, material, sha, enc, pairs
from edge_replay import SUMMARY, validated
from second_read import ident

SOURCE=HERE/'edge-location.cjs'
QUICK=HERE/'edge-location.jsonl.gz'
REPORTS=HERE/'edge-reports.jsonl.gz'

def config(reports):
    files=[SOURCE,STORE,HERE/'edge-location-plan.md',HERE/'edge_location.py',
           ROOT/'scripts/change-csv.cjs',*[ROOT/'ui'/f for f in
           ['draft-review.js','draft-changes.js','pair-core.js','overlap-core.js']]]
    if reports:files.extend([SUMMARY,QUICK])
    return dict(schema='paper-lens-boundary-bridge/1',reports=reports,files={
        f.relative_to(ROOT).as_posix():sha(f.read_bytes()) for f in files})

def select(records):
    buckets=defaultdict(list)
    for i,(a,b) in enumerate(pairs(records)):
        for k,sub in a['panels'].items():
            if isinstance(sub,str):continue
            cohort=(a['section'],a['domain'],int(k))
            key=ident(['edge-bridge',a['section'],a['domain'],a['paper'],int(k)])
            buckets[cohort].append((key,2*i))
    assert len(buckets)==10
    choices=set()
    for (_,_,center),items in buckets.items():
        assert len(set(x for x,i in items))==len(items)
        for _,i in sorted(items)[:30]:
            choices.update([(i,center),(i+1,center)])
    return choices

def entries(records,reports):
    selected=select(records) if reports else None
    for i,r in enumerate(records):
        for k,sub in r['panels'].items():
            if isinstance(sub,str):continue
            if reports and (i,int(k)) not in selected:continue
            yield (i,int(k),sub)

def reload(cache,records,reports):
    src=list(material(cache))
    assert len(src)==len(records)
    with TemporaryFile() as req,TemporaryFile() as out:
        for i,k,panel in entries(records,reports):
            q=src[i]
            assert all(records[i][field]==v for field,v in q['meta'].items())
            raw=q['text'].removeprefix('\ufeff').replace('\r\n','\n').replace('\r','\n')
            row=dict(idx=i,center=k,profile=records[i]['section'],source=raw,spans=panel)
            req.write((json.dumps(row,separators=(',',':'),ensure_ascii=True)+'\n').encode('ascii'))
        req.seek(0)
        subprocess.run(['node',str(SOURCE)],stdin=req,stdout=out,check=True,cwd=ROOT)
        out.seek(0)
        return list(map(json.loads,out))

def replay(p,m,slot):
    if m=='quick':
        return dict(codes=[b['codes'][slot] for b in p['spans']])
    return p['decision'][m][slot]

def verify_step(row,a,c,m,slot):
    if row is None:return
    old,new=replay(a,m,slot),replay(c,m,slot)
    assert row['codes']==[old['codes'],new['codes']]
    assert len(row['csv'])==64 and 1<=row['groups']<=c['n']
    if a['n']==89 and None not in old['codes']+new['codes']:
        if m=='quick':
            assert len(row['grid'])==4 and row['grid'][0]==old['codes'][0] and row['grid'][3]==new['codes'][0]
        else:
            assert row['grid']==old['grid']+new['grid']
    else:assert row['grid'] is None
    n=a['n']
    assert c['n']==n+1
    def slots(v,codes):
        a=[code for b,code in zip(v['spans'],codes,strict=True) for _ in range(b['n'])]
        assert len(a)==v['n']
        return a
    x,y=slots(a,old['codes']),slots(c,new['codes'])
    used=set()
    end=0
    status=[0]*6
    errors=0
    for start,after,prior in row['runs']:
        assert end<=start<after<=n+1 and 0<=prior<prior+after-start<=n
        end=after
        for j in range(start,after):
            i=prior+j-start
            assert i not in used
            used.add(i)
            errors+=int(j!=i)
            flag=5 if None in (x[i],y[j]) else [4,1,2,3][2*x[i]+y[j]]
            status[flag]+=1
    status[0]=n+1-len(used)
    assert errors<=row['errors']<=len(used)
    assert status==row['counts'] and sum(row['totals'])==n+1
    assert sum(row['totals'][:4])==status[0] and sum(row['totals'][4:7])==status[5]

def verify(records,rows,reports):
    baseline={(r['idx'],r['center']):r['results']['quick-p05'] for r in retained(False)} if reports else {}
    keys=[(m,p) for m in LOCAL for p in BUDGETS] if reports else [('quick','p05')]
    count=Counter()
    for (i,k,sub),r in zip(entries(records,reports),rows,strict=True):
        assert (r['idx'],r['center'])==(i,k) and list(r['results'])==[m+'-'+p for m,p in keys]
        for m,p in keys:
            for j,(row,a,c) in enumerate(zip(r['results'][m+'-'+p],sub[:-1],sub[1:],strict=True)):
                count['requests']+=1
                count['old']+=a['n']
                verify_step(row,a,c,m,BUDGETS.index(p))
                if row is None:count['unavailable']+=1
                else:
                    count['matched']+=sum(row['counts'][1:])
                    count['errors']+=row['errors']
                    count['altered']+=sum(row['counts'][1:3])
                if reports:
                    base=baseline[i,k][j]
                    if row is None:assert base is None
                    else:assert base and row['runs']==base['runs']
    return dict(count)

def retained(reports):
    with gzip.open(REPORTS if reports else QUICK,'rb') as f:
        assert json.loads(next(f))==config(reports)
        return list(map(json.loads,f))

def review(cache=None,reports=False,record=False):
    records=validated()[0] if reports else saved()
    out=REPORTS if reports else QUICK
    if cache:
        rows=reload(cache,records,reports)
        verify(records,rows,reports)
        if record:
            buf=enc(config(reports))+b''.join(map(enc,rows))
            with out.open('xb') as f:f.write(gzip.compress(buf,compresslevel=6,mtime=0))
        assert retained(reports)==rows
    rows=retained(reports)
    return verify(records,rows,reports)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path)
    p.add_argument('--reports',action='store_true',help='Check the two local report pairs instead of quick scans.')
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__ or a.record and (not a.cache or (REPORTS if a.reports else QUICK).exists()):
        p.error('Check assertions. Use a local public data cache and a new path when recording.')
    print('Real application selection checks',review(a.cache,a.reports,a.record))
