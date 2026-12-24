"""Count changes in alerts on identical spans of two versions, one article at a time."""
from pathlib import Path
import argparse,subprocess,tempfile,json,hashlib
from collections import Counter
from layout_input import ROOT,HERE,read,save,install,sha,records,dh,ordered
from scan_transfer import full
from alignment import pairs
from measure import rate
BASE=HERE/'layout-check'
CHANGES=BASE/'retained.jsonl.gz'
RESULT=BASE/'retained.json'
ARCHIVE=BASE/'retained-methods.json'
CURRENT=BASE/'retained-release.jsonl.gz'
REPORT=BASE/'retained-release.json'
CODES=['lib/typesetting.js','lib/stability.js','lib/structure.js','lib/prose.js','lib/signals.js',
       'lib/section-scope.js','lib/body-language.json','lib/cross-reference.json','lib/physics-guard.json',
       'lib/budgets.json','research/v2/stability-test.cjs','research/v2/stability_run.py']
def code():
    frozen=read(ARCHIVE)
    return {k:hashlib.sha256(frozen[k].encode()).hexdigest() if k.startswith('research/') else dh(ROOT/k) for k in CODES}
def release():
    return {k:dh(ROOT/k) for k in CODES+['lib/journal.js','lib/manuscript.js']}
def inputs(d):
    for r in pairs(d,'test'):
        yield dict(group='history',id=r['paper'],version=r['version'],a=r['a'],b=r['b'])
    for v,r in full(d):
        if v['group']=='strict':yield dict(group='synthetic',id=v['owner'],version=0,text=r['text'])
def prepare(d,check):
    assert CHANGES.is_file()
    if check:assert CURRENT.is_file()
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        ids=[]
        for r in inputs(d):
            ids.append((r['id'],r['version']))
            f.write(json.dumps(r,separators=(',',':'),ensure_ascii=True).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'stability-test.cjs')],stdin=f,stdout=out,check=True)
        out.seek(0)
        with tempfile.TemporaryFile() as fresh:
            for key,(old,now),stored in zip(ids,map(json.loads,out),records(CHANGES),strict=True):
                assert key==(old['id'],old['version'])==(now['id'],now['version'])
                assert old==stored,key
                for k in ('id','version','group','before','after','longest','initial','words','skip'):
                    assert old.get(k)==now.get(k),(key,k)
                fresh.write(json.dumps(now,separators=(',',':')).encode()+b'\n')
            install(fresh,CURRENT,True)
def tally(rows,key,p):
    ids={r['id'] for r in rows}
    keep=[(r['id'],r['table'][key][p]) for r in rows if 'table' in r]
    count=Counter()
    for name,v in keep:
        assert 0<=v['entered']+v['left']<=v['compared']<=v['words']
        assert 0<=v['changed']<=v['comparable']<=v['sentences']
        count.update(v)
    eligible={name for name,r in keep if r['compared']}
    affected={name for name,r in keep if r['changed']}
    return dict(papers=len(ids),pairs=len(rows),runs=len(keep),words=count,
       retainedPairs=sum(r['words']>0 for _,r in keep),changedPairs=sum(r['changed']>0 for _,r in keep),
       comparedPairs=sum(r['compared']>0 for _,r in keep),affected=rate(len(affected),len(eligible)),
       allPapers=rate(len(affected),len(ids)),omitted=Counter(r['skip'] for r in rows if 'skip' in r))
def report(check,current):
    rows=list(records(CURRENT if current else CHANGES))
    assert len({(v['group'],v['id'],v['version']) for v in rows})==len(rows)
    groups=Counter(r['group'] for r in rows)
    assert groups=={'history':208,'synthetic':905} and len({v['id'] for v in rows if v['group']=='history'})==150
    for v in rows:
        if v['group']=='synthetic' and 'table' in v:assert v['words']==v['initial']+1
    results={group:{m:{p:tally([r for r in rows if r['group']==group],m,p)
       for p in ('p05','p01')} for m in ('contrast','edits','cross')} for group in groups}
    output=REPORT if current else RESULT
    summary=dict(methods=release() if current else code(),inputs=ordered(rows),groups=results)
    if current:
        diff=Counter()
        for old,now in zip(records(CHANGES),rows,strict=True):
            assert {k:v for k,v in old.items() if k!='table'}=={k:v for k,v in now.items() if k!='table'}
            if old!=now:diff[now['group']]+=1
        summary['pairsWithDifferences']=dict(diff)
        summary['archived']=dh(RESULT)
    save(output,summary,check or not current)
    print('Pairs verified',groups,dh(output))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?');p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.cache:prepare(a.cache,a.check)
    report(True,False)
    report(a.check,True)
