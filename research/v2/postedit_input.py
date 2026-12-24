"""Use the public submitted abstracts. Keep sessions, panel links and text out of releases."""
from pathlib import Path
import argparse, json, subprocess, tempfile
from collections import defaultdict, Counter
from matched import fingerprint, save, digest
from measure import HERE, load
from revision_select import history,output
from fetch_public import check

NAME='postedit'
STUDY=HERE/'participant'
PANEL=STUDY/'cohort.json'
SHA='ebaba519f7904f72d96c8c70cf9ce4538b751d59f4c0425360282273c7cc3dc0'
ARMS=('Human','AI')
def hashed(*values):
    return digest(('paper-lens-editor-v1|'+'|'.join(map(str,values))).encode('utf8'))

def sessions(d):
    import duckdb
    src=d/NAME/'sessions.parquet'
    check(src,SHA)
    db=duckdb.connect(config={'threads':1,'autoload_known_extensions':False,'autoinstall_known_extensions':False})
    rows=db.execute('''SELECT session_id,participant_id,pair_id,source,disclosed,ai_assisted,
                       original_abstract,final_abstract
                       FROM read_parquet(?) ORDER BY session_id''',[str(src)]).fetchall()
    db.close()
    assert len(rows)==891 and len({t[0] for t in rows})==891
    writers=defaultdict(set)
    originals=defaultdict(set)
    selected=[];reasons=Counter()
    for sid,editor,paper,arm,known,assisted,first,last in rows:
        assert arm in ARMS and type(known) is type(assisted) is bool
        first=' '.join(first.split())
        writers[editor].add(arm)
        originals[paper,arm].add(first)
        if assisted:reasons[arm+'/marked']+=1;continue
        if last is None or not last.strip():reasons[arm+'/missing']+=1;continue
        last=' '.join(last.split())
        selected.append(dict(order=hashed('session',sid),person=hashed('participant',editor),article=hashed('paper',paper),
                             arm=arm,disclosed=known,start=first,end=last))
    assert len(writers)==297 and all(len(s)==1 for s in writers.values())
    assert len(originals)==90 and all(len(x)==1 for x in originals.values())
    ids={r['article'] for r in selected}
    assert len(ids)==45 and len(selected)==867
    return selected,dict(input=SHA,participants=len(writers),total=len(rows),reason=dict(reasons),
                         papers=len(ids),submitted=len(selected))

def overlap(d,sample):
    bypaper=defaultdict(set)
    for r in sample:bypaper[r['article']].update((r['start'],r['end']))
    with tempfile.TemporaryFile() as f:
        def send(v):f.write(json.dumps(v,ensure_ascii=True).encode()+b'\n')
        for paper,parts in sorted(bypaper.items()):
            send(dict(paper=paper,controls=sorted(parts),abstract='',introduction='',figures=[]))
        count=0
        for row in history(d):
            send(row);count+=1
        for v in load(d/'local-edits'/'windows.jsonl'):
            send(dict(reference='historical',text=v['text']));count+=1
        rows=json.loads(output(f,'matched-select.cjs',['--instrument']))
    assert len(rows)==len(bypaper)
    return sorted(r['paper'] for r in rows if r['reused']),count

def prepare(d,verify):
    sessions_,meta=sessions(d)
    raw=''.join(json.dumps({k:s[k] for k in ('start','end')})+'\n' for s in sessions_)
    result=subprocess.run(['node',str(HERE/'postedit-input.cjs')],input=raw.encode(),stdout=subprocess.PIPE,check=True)
    data=list(map(json.loads,result.stdout.splitlines()))
    windows={};cases=[]
    for r,z in zip(sessions_,data,strict=True):
        info={k:v for k,v in r.items() if k not in ('start','end')}
        for k in ('start','end'):
            w=z.pop(k)
            if 'skip' in w:info[k]=w;continue
            text=w.pop('text')
            assert text
            identity=digest(text.encode('utf8'))
            entry=dict(id=identity,role='abstract',n=w['n'],text=text,hash=identity,note=w['note'])
            if identity in windows:assert windows[identity]==entry
            windows[identity]=entry
            info[k]=dict(id=identity)
        cases.append({**info,**z})
    folder=d/NAME
    blocked,checked=overlap(d,sessions_)
    status=Counter(r['arm']+'/'+r['status'] for r in cases)
    skipped=Counter(r['arm']+'/'+t+'/'+r[t]['skip'] for r in cases for t in ('start','end') if 'skip' in r[t])
    meta.update(unique=len(windows),past=checked,overlap=len(blocked),statuses=dict(status),
                skipped=dict(skipped),fingerprint=fingerprint([cases,blocked,list(windows)]))
    path=folder/'windows.jsonl'
    entries=[dict(id=k,text=v['text']) for k,v in windows.items()]
    if verify or path.exists():assert entries==load(path)
    else:
        with path.open('x',encoding='utf8',newline='\n') as f:
            for item in entries:print(json.dumps(item),file=f)
    internal=dict(cases=cases,blocked=blocked,windows=[{k:v for k,v in x.items() if k!='text'} for x in windows.values()])
    meta['internal']=fingerprint(internal)
    save(folder/'cases.json',internal,verify)
    save(PANEL,meta,verify)
    print(meta)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    prepare(args.cache,args.check)
