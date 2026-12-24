"""Reconstruct roles with the original sentence boundaries and independently check the shipped parser."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
from role_trial import HERE,ROOT,BASE,cached,groups,encode,link,sha

OUT=BASE/'product.json'
RELEASE=HERE/'role-boundaries.json'
METHODS=['research/v2/role-parity.cjs','research/v2/role_parity.py','lib/abstract-roles.js',
         'lib/discourse.js','lib/journal.js','lib/typesetting.js','lib/manuscript.js','lib/audit.js']

def parsed(data,archive):
    args=['node',str(HERE/'role-parity.cjs')]+(['--archive'] if archive else [])
    buf=b''.join(encode(dict(full=r['full'])) for r in data)
    return [json.loads(v) for v in subprocess.check_output(args,input=buf,cwd=ROOT).splitlines()]

def reference(row,plan):
    t=row['actual']
    if len(row['ranges'])<3:return dict(skips=1,items=[])
    return dict(skips=0,items=[[s,t['winner'][j],t['second'][j],m,t['anchor'][j],m>=plan['margin']]
                            for j,(s,m) in enumerate(zip(row['ranges'],t['margin'],strict=True))])

def tally(stats,row,response,plan,archive=False):
    stats['papers']+=1
    stats['sourceSentences']+=len(row['given'])
    items=response['items']
    if response['skips']:
        assert not items
        if archive:assert len(row['ranges'])<3
        stats['skippedPapers']+=1
        return [None]*len(row['truth'])
    assert 3<=len(items)<=16
    prev=0
    for loc,first,second,margin,clue,offered in items:
        assert prev<=loc[0]<loc[1] and 0<=first<5 and 0<=second<5 and first!=second
        assert isinstance(margin,int) and offered==(margin>=plan['margin'])
        if clue is not None:assert loc[0]<=clue[0]<clue[1]<=loc[1]
        prev=loc[1]
        stats['parsed']+=1
        stats['visible']+=offered
        stats['clues']+=clue is not None
    mapping=[link(s,[item[0] for item in items]) for s in row['given']]
    if archive:assert mapping==row['mapping']
    for actual,k in zip(row['truth'],mapping,strict=True):
        if k is None:continue
        item=items[k]
        stats['covered']+=item[5]
        stats['correct']+=item[5] and item[1]==actual
    return mapping

def parity(d,record):
    plan,rows=cached()
    old={};now={};changes={};checks={}
    saved=json.loads(RELEASE.read_bytes()) if not record else None
    for part in ('test','physics'):
        sample=[r for r in rows if r['part']==part]
        archived=[reference(row,plan) for row in sample]
        if d:
            data=list(groups(d,part))
            for x,row in zip(data,sample,strict=True):
                assert x['id']==row['id'] and sha(x['full'])==row['raw']
            assert parsed(data,True)==archived,part
            actual=parsed(data,False)
        else:
            actual=[saved['changes'].get(part+'/'+str(i),{}).get('release',v) for i,v in enumerate(archived,1)]
        before=Counter();after=Counter()
        for i,(row,left,right) in enumerate(zip(sample,archived,actual,strict=True),1):
            a=tally(before,row,left,plan,True)
            b=tally(after,row,right,plan)
            if left!=right:
                changes[part+'/'+str(i)]=dict(number=row.get('number'),hash=row['raw'],given=row['given'],
                    truth=row['truth'],oldMapping=a,newMapping=b,archive=left,release=right)
        checks[part]=sha(encode(actual).decode('utf8'))
        old[part]=before
        now[part]=after
    assert old==json.loads(OUT.read_bytes())
    report=dict(original=old,current=now,changes=changes,checks=checks,
                methods={k:sha((ROOT/k).read_text('utf8')) for k in METHODS})
    if record:
        assert d
        with RELEASE.open('x',encoding='utf8',newline='\n') as f:
            json.dump(report,f,ensure_ascii=False,indent=1,allow_nan=False);f.write('\n')
    else:assert report==saved
    print('Archived roles and current release',list(changes),now)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('directory',type=Path,nargs='?')
    g=p.add_mutually_exclusive_group()
    g.add_argument('--check',action='store_true')
    g.add_argument('--record',action='store_true',help='Store one new release record, never alter prior labels.')
    g.add_argument('--cached',action='store_true')
    a=p.parse_args()
    if bool(a.directory)==a.cached:p.error('Specify a public cache directory or --cached')
    parity(a.directory,a.record)
