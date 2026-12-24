"""Paired timings on real articles. Generate a NEW ledger or verify the saved readings."""
import argparse,collections,hashlib,json,math,subprocess,tempfile
from pathlib import Path
from scan_transfer import full,HERE,ROOT,sha,read,dh
BASE=HERE/'production'
LEDGER=BASE/'speed.json'
RELEASE=HERE/'speed-release.json'
SOURCES=['research/v2/baseline/files.json','research/v2/speed-full.cjs','lib/manuscript.js','lib/typesetting.js',
         'lib/structure.js','lib/signals.js','lib/science.js','lib/prose.js','lib/detect.js','lib/review.js']
def index(d):
    for v,r in full(d):
        if v['group']=='strict':yield dict(owner=v['owner'],text=r['text'])
def names(d):
    return [dict(id=r['owner'],hash=sha(r['text'])) for r in index(d)]
def sig(archived=False):
    if archived:
        return {p:dh(HERE/'prejournal-manuscript.cjs' if p=='lib/manuscript.js' else ROOT/p) for p in SOURCES}
    return {p:dh(ROOT/p) for p in [*SOURCES,'lib/journal.js']}
def reread(a):
    n=len(a)
    if not n:return None
    b=sorted(a)
    assert min(b)>=0 and all(math.isfinite(t) for t in b)
    return dict(n=n,median=b[math.ceil(n*.5)-1],p95=b[math.ceil(n*.95)-1],max=b[-1])
def table(rows):
    bins=[('all',0,10**8),('below2k',0,2000),('2k',2000,4000),('4k',4000,8000),('8k+',8000,10**8)]
    out={}
    for name,lo,hi in bins:
        part=[r for r in rows if lo<=r.get('words',-1)<hi]
        if not part:continue
        timing={k:reread([r[k] for r in part if k in r]) for k in ['words','windows','oldDetector','oldBoth','full','clone','warm','recomputed']}
        edited=[r for r in part if r['edit']!='missing']
        timing['faster']=sum(r['warm']<r['recomputed'] for r in edited)
        timing['speedRatio']=reread([r['warm']/r['recomputed'] for r in edited])
        out[name]=timing
    return dict(n=len(rows),failures=[v['id'] for v in rows if 'failed' in v],
                mismatches=[v['id'] for v in rows if v.get('differences')],order=sum(v.get('originalFirst',False) for v in rows),
                edits=dict(collections.Counter(r.get('edit','failed') for r in rows)),
                delta=dict(collections.Counter(str(r.get('changedWords','NA')) for r in rows)),bins=out)
def time_articles(d,dest):
    if dest.exists():raise FileExistsError(dest)
    entries=[]
    with tempfile.TemporaryFile() as data,tempfile.TemporaryFile() as out:
        for r in index(d):
            entries.append(dict(id=r['owner'],hash=sha(r['text'])))
            data.write(json.dumps(r,separators=(',',':')).encode()+b'\n')
        assert len(entries)==905
        data.seek(0)
        subprocess.run(['node',str(HERE/'speed-full.cjs')],stdin=data,stdout=out,check=True)
        out.seek(0)
        machine=json.loads(out.readline())
        rows=list(map(json.loads,out))
    for a,b in zip(rows,entries,strict=True):
        assert a['id']==b['id']
        a['hash']=b['hash']
    info=dict(methods=sig(),machine=machine,summary=table(rows),trials=rows)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('x',encoding='utf8',newline='\n') as f:
        f.write(json.dumps(info,separators=(',',':'),allow_nan=False)+'\n')
def audit(d,dest):
    v=read(dest)
    rows=v['trials']
    assert sig(dest==LEDGER)==v['methods'] and len({r['id'] for r in rows})==len(rows)==905
    if d:assert names(d)==[dict(id=r['id'],hash=r['hash']) for r in rows]
    for r in rows:
        if 'failed' in r:continue
        assert r['originalFirst']==(int(r['id'][0],16)<8)
        assert r['oldBoth']>=r['oldDetector']>=0 and r['words']>=r['eligible']>=r['compared']
        assert r['edit'] in ('fallback','body','missing')
        if r['edit']!='missing':assert 0<=r['at']<r['characters'] and isinstance(r['differences'],list)
    s=table(rows)
    assert v['summary']==s
    print(s['n'],'trials',s['edits'],'edited',len(s['mismatches']),'differences',len(s['failures']),'failures')
    for k,r in s['bins'].items():
        print(k,r['words']['n'],*(str(round(r[name]['median'],2))+'/'+str(round(r[name]['p95'],2)) for name in
             ('oldDetector','oldBoth','full','warm','recomputed','clone')))
    if s['mismatches'] or s['failures']:raise RuntimeError('Unresolved differences. See the raw ledger.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    p.add_argument('--time',type=Path,help='Time the raw samples again into a NEW file. Never replaces the stored ledger.')
    a=p.parse_args()
    if a.time:
        if not a.cache:p.error('A prepared article cache is needed for --time.')
        time_articles(a.cache,a.time)
    audit(None if a.time else a.cache,a.time or LEDGER)
    if not a.time:
        audit(a.cache,RELEASE)
        base=read(LEDGER)['trials'];current=read(RELEASE)['trials']
        keys=('id','hash','words','eligible','compared','edit','at')
        for a,b in zip(base,current,strict=True):
            for k in keys:assert a.get(k)==b.get(k),(a['id'],k)
