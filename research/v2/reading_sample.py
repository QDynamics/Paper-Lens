"""Rebuild the blinded figure-reading sample and check source positions with a pinned classifier."""
import argparse,subprocess,json,duckdb
from pathlib import Path
from paragraph_source import BASE,sha,save,read,HERE,dh,PART,PUBLIC,check
from paragraph_prepare import FRAME,ROOT,ordered
from paragraph_score import records,UNITS
HASH={'dev':'47c17f83ff605d74b688c274b67019d8eb0a39bba6bbece7c6e499bfff94efff',
      'test':'e02e05448f1277032b4568abe63b798305b19d315f7bd14ce4ea18813a988c36'}
FILES=['lib/structure.js','lib/prose.js','lib/figures.js','lib/figure-reading.js',
       'research/v2/reading-role.cjs','research/v2/paragraph-units.cjs']
def labels(part):return BASE/('reading-'+part+'.json')
def output(part):return BASE/('reading-'+part+'-rows.json')
def signature():return {k:dh(ROOT/k) for k in FILES}
def key(s):return sha('reading-role:'+s)
def select(part,source=UNITS):
    panel=list(records(source))
    assert ordered(panel)==read(FRAME)['sequence']
    eligible=[r for r in panel if r['arm']=='h' and r['part']=='test' and not r.get('skip') and r['figure']]
    papers=sorted({r['paper'] for r in eligible},key=key)
    assert len(papers)==74 and len(eligible)==129
    keep=set(papers[:37] if part=='dev' else papers[37:])
    target=sorted([r for r in eligible if r['paper'] in keep],key=lambda r:key(r['digest']))
    assert sha(''.join(r['digest']+'\n' for r in target))==HASH[part]
    annotations=read(labels(part))
    for u,v in zip(annotations,target,strict=True):
        assert u['id']==v['id'] and v['digest']==u['digest']
        assert u['role'] in ('R','M','U') and len(u['anchor'])==64 and 0<=u['start']<u['end']
    return annotations,target
def material(path,notes):
    check(path,PUBLIC['scidet/human.parquet'][1])
    db=duckdb.connect(config={'threads':1,'autoload_known_extensions':False,'autoinstall_known_extensions':False})
    raw=dict(db.execute("SELECT id,text FROM read_parquet(?)",[str(path)]).fetchall())
    db.close()
    msg=[]
    for note in notes:
        text=raw[note['id']]
        assert sha(text)==note['digest']
        anchor=text.encode('utf-16le')[2*note['start']:2*note['end']].decode('utf-16le')
        assert text.count(anchor)==1 and sha(anchor)==note['anchor']
        msg.append(json.dumps(dict(id=note['id'],text=text)))
    return ('\n'.join(msg)+'\n').encode()
def rebuild(d,part,preview,checking):
    src=UNITS if UNITS.exists() else d/PART/'requested.jsonl'
    notes,sample=select(part,src)
    req=material(d/'scidet'/'human.parquet',notes)
    data=subprocess.run(['node',str(HERE/'reading-role.cjs')],input=req,stdout=subprocess.PIPE,check=True)
    rows=list(map(json.loads,data.stdout.splitlines()))
    assert len(rows)==len(notes)
    for i,(z,s,r) in enumerate(zip(rows,sample,notes,strict=True),1):
        assert z['id']==s['id'] and z['digest']==s['digest'] and bool(z['same'])==s['cue']
        z['paper']=s['paper']
        if preview and part=='dev':
            strong=r['role']=='R'
            has=bool(z['suggested'])
            near=any(a['start']<=r['start'] and a['end']>=r['end'] for a in z['suggested'])
            if strong!=has or strong!=near:
                print(i,r['role'],'pos' if has else 'neg',r['why'],[(b['sentence'],b['role'],b['distance']) for b in z['suggested']])
    if not preview:
        save(output(part),dict(series=HASH[part],labels=dh(labels(part)),program=signature(),rows=rows),checking)
    print(part,len(sample),'source ranges checked')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--preview',action='store_true')
    g.add_argument('--development',action='store_true')
    g.add_argument('--check',action='store_true')
    a=p.parse_args()
    rebuild(a.cache,'dev',a.preview,a.check)
    if not a.preview and not a.development:rebuild(a.cache,'test',False,a.check)
