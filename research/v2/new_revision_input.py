"""Build all locked light edits and reader rewrites for local comparison."""
import argparse,tempfile,subprocess,json
from collections import Counter
from pathlib import Path
from new_revision_drafts import group,LOCK,verify,freeze
from new_revision_prepare import NAME,DEST,HERE,dh,read,save,compact,sha,fingerprint,check_screen,ROOT
from quarters import install
from paragraph_score import records
from timeline_reference import DEST as REF
INPUT=DEST/'inputs.json'
def make(d,check):
    verify()
    freeze(d,True)
    root=d/NAME
    target=root/'windows.jsonl'
    if check:assert target.is_file()
    out=[]
    rows=[];miss=Counter()
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g,tempfile.TemporaryFile() as windows:
        for r,raw,_ in group(d):
            f.write(compact(dict(paper=r['number'],raw=raw,calibration=False))+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'field-windows.cjs')],stdin=f,stdout=g,check=True)
        g.seek(0)
        for x,line in zip(check_screen(),g,strict=True):
            rec=json.loads(line)
            i=rec['paper'];assert i==x['number']
            fields=rec['panels']
            assert [fields[k]['hash'] for k in ['initial','original']]==x['windows']['hash']
            for k,y in fields.items():
                if 'skip' in y:
                    miss[k+'/'+y['skip']]+=1
                    continue
                text=y.pop('text')
                y['id']=f'{i:03}-{k}'
                assert sha(text)==y['hash']
                rows.append([y['id'],y['hash']])
                windows.write(compact(dict(id=y['id'],text=text))+b'\n')
            out.append(dict(number=i,code=x['code'],version=x['version'],fields=fields))
        install(windows,target)
    save(INPUT,dict(lock=dh(LOCK),wordStudy=dh(REF),items=out,n=len(rows),
          omitted=dict(miss),order=fingerprint(rows)),check)
    print('Quantum revision inputs',len(out),len(rows),dict(miss),dh(INPUT))
def verify_inputs():
    z=read(INPUT)
    info=verify()
    assert z['lock']==dh(LOCK) and z['wordStudy']==dh(REF)
    ids=[]
    for a,b in zip(z['items'],check_screen(),strict=True):
        assert (a['number'],a['code'],a['version'])==(b['number'],b['code'],b['version'])
        assert set(a['fields'])==({'initial','original','light','rewrite'} if a['number']<=info['records'] else {'initial','original'})
        for k,r in a['fields'].items():
            if 'skip' in r:continue
            assert r['id']==f'{a["number"]:03}-{k}' and 80<=r['n']<=360 and 'text' not in r
            ids.append([r['id'],r['hash']])
    assert z['n']==len(ids) and z['order']==fingerprint(ids)
    return z['items']
def data(d):
    lines=records(d/NAME/'windows.jsonl')
    for r in verify_inputs():
        values={}
        for k,v in r['fields'].items():
            if 'skip' in v:continue
            row=next(lines)
            assert row['id']==v['id'] and sha(row['text'])==v['hash']
            values[k]=row['text']
        yield r,values
    assert next(lines,None) is None
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--check',action='store_true')
    x=p.parse_args()
    make(x.source,x.check)
    assert len(list(data(x.source)))==len(check_screen())
