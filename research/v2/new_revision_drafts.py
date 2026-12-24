"""Freeze the single-developer edits, before any access to new detector scores."""
import argparse,json
from pathlib import Path
from new_revision_prepare import DEST,SCREEN,check_screen,read,retained,dh,save,fingerprint,sha
LOCK=DEST/'locked.json'
LIMIT=60
def lines(k):
    out={}
    for i,line in enumerate((DEST/(k+'.jsonl')).read_text('utf8').splitlines(),1):
        x=json.loads(line)
        assert set(x)=={'n',k} and x['n']==i
        out[i]=x[k]
    return out
def apply_text(first,r,key):
    if key=='R':
        assert isinstance(r,str) and r==r.strip() and len(r)>100
        assert r!=first
        return r
    assert isinstance(r,list) and len(r)
    changes=[]
    for a,b in r:
        if not a or first.count(a)!=1 or a==b:raise ValueError('Edit must have one distinct, exact source: '+a)
        i=first.index(a)
        changes.append((i,i+len(a),b))
    end=len(first)
    for a,b,c in sorted(changes,reverse=True):
        if b>end:raise ValueError('Two replacements overlap')
        first=first[:a]+c+first[b:];end=a
    return first
def validate(d,side,full=False):
    x=lines(side)
    n=read(SCREEN)['selected']
    assert 0<len(x)<=n
    if full:assert len(x)==n
    values=[]
    errors=0
    for r,a,_,names in retained(d):
        i=r['number']
        if i not in x:continue
        try:out=apply_text(a,x[i],side)
        except ValueError as e:
            print('Record',i,str(e));errors+=1;continue
        values.append(sha(out))
    if errors:raise ValueError(f'{errors} unmatched source or formatting records. No analysis run.')
    assert len(set(values))==len(values)==len(x)
    print('Checked',side,len(x),'records. No detector was run.')
    return fingerprint(values)
def group(d):
    a,b=lines('L'),lines('R')
    for r,first,last,authors in retained(d):
        n=r['number']
        texts={'initial':first,'original':last}
        if n<=read(SCREEN)['selected']:
            texts.update(light=apply_text(first,a[n],'L'),rewrite=apply_text(first,b[n],'R'))
        yield r,texts,authors
def verify():
    sample=check_screen()
    m=read(LOCK)
    assert m['sample']==dh(SCREEN) and m['records']==min(len(sample),LIMIT)
    assert m['creator']=='gpt-6.3-astra'
    for side in ['L','R']:
        assert m[side]['raw']==fingerprint(lines(side)) and len(lines(side))==m['records']
    return m
def freeze(d,check):
    verify_sample=check_screen()
    z=dict(sample=dh(SCREEN),records=min(LIMIT,len(verify_sample)),creator='gpt-6.3-astra',
        task='Two separate transformations of the first version. Same developer. Prior exposure to the method. No score feedback.')
    for k in ['L','R']:
        z[k]=dict(raw=fingerprint(lines(k)),derived=validate(d,k,True))
    save(LOCK,z,check)
    print('Revision lock',dh(LOCK))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--test',choices=['L','R'])
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.test:validate(a.source,a.test)
    else:
        freeze(a.source,a.check)
        verify()
