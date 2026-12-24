"""Collect fixed reference and source-screened classifier scores without storing prose."""
import argparse,collections,gzip,hashlib,json,math,subprocess,tempfile
from pathlib import Path
import numpy as np
from measure import HERE,OUT,ROOT,load,thresholds
from paper_eval import readgz
from matched import save,fingerprint
from mixed import sha
from quarters import install
from snap_sources import INDEX,SCREEN,windows,PARTS
from validation import join
from matched_eval import BUDGETS
from temporal_eval import previous

RELEASE=OUT/'snap-reference.json'
FIXED=OUT/'snap-frozen.json'
LENGTHS=(60,120)
KEYS=('abstract','paraphrase','summary')

def methods(n):
    return ['contrast',*(['edits'] if n==120 else []),'cross','desklib','luca']
def local(rows):
    data=b'\n'.join(json.dumps(dict(id=r['hash'],n=r['n'],text=r['text'])).encode() for r in rows)
    run=subprocess.run(['node',str(HERE/'snap-local.cjs')],input=data,check=True,stdout=subprocess.PIPE)
    for line,r in zip(run.stdout.splitlines(),rows,strict=True):
        obj=json.loads(line)
        assert obj['id']==r['hash']==sha(r.pop('text'))
        r['lexical']=obj['lexical']
        r['values'].update(obj['values'])
def raw_reference(d):
    ref=[]
    for sub,group in [('.','body'),('extra','short')]:
        count=0
        for r,b in zip(load(d/sub/'windows.jsonl'),join(d/sub),strict=True):
            if r['set']!=group or r['part']!='cal' or r['origin']!='arxiv':continue
            assert r['id']==b['id'] and b['complete'] and r['n'] in LENGTHS
            ref.append(dict(hash=b['hash'],n=r['n'],group='archive',role='body',paper=r['id'],text=r['text'],
                            values={k:b[k] for k in ['desklib','luca']}))
            count+=1
        assert count==1000
    byhash={sha(r['text']):r['text'] for r in load(d/'temporal'/'windows.jsonl')}
    for r in readgz('temporal-scores.jsonl.gz'):
        if r['part'] not in ('early','later') or r['fitted'] or r['prior']:continue
        for v in r['views']:
            if v['size'] not in LENGTHS or not v['complete'] or v['origin'] not in ['introduction','figure']:continue
            assert v['size']==v['n']
            ref.append(dict(hash=v['hash'],group=r['part'],role=v['origin'],n=v['size'],paper=r['paper'],
                            text=byhash[v['hash']],values={k:v['values'][k] for k in ['desklib','luca']}))
    local(ref)
    return ref
def store_rows(path,rows,check):
    if check and not path.is_file():raise FileNotFoundError(path)
    with tempfile.TemporaryFile() as f:
        for r in rows:
            assert 'text' not in r and 'source' not in r
            f.write(json.dumps(r,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()+b'\n')
        install(f,path,True)
def standard(v,normal):
    return sum((v[k]-normal[k]['mean'])/normal[k]['sd']*(.5 if k=='abstract' else .25) for k in KEYS)

def reference(rows):
    result={}
    for n in LENGTHS:
        sub=[r for r in rows if r['n']==n]
        src=[r for r in sub if r['group']=='archive']
        assert len(src)==1000
        normal={}
        for k in KEYS:
            z=[r['lexical'][k] for r in src]
            normal[k]=dict(mean=float(np.mean(z)),sd=float(np.std(z)))
        for r in sub:r['values']['cross']=standard(r['lexical'],normal)
        ref=thresholds([r['values'] for r in src],methods(n))
        existing=json.loads((ROOT/'lib/budgets.json').read_bytes())['short' if n==60 else 'body']
        for m,t in ref.items():
            if m not in existing:continue
            assert all(abs(t[p]-existing[m][p])<1e-9 for p in BUDGETS)
        physics={}
        for role in ('introduction','figure'):
            early=[v['values'] for v in sub if v['group']=='early' and v['role']==role]
            special=thresholds(early,['cross'])['cross']
            by=physics[role]=dict(early=special)
            for m in methods(n):
                by[m]={p:(max(ref[m][p],special[p]) if m=='cross' else previous(role+str(n),m,p)) for p in BUDGETS}
        result[str(n)]=dict(normal=normal,archive=ref,physics=physics)
    return result
def samples(part):
    with gzip.open(INDEX) as f:
        for line in f:
            s=json.loads(line)
            if s['part']==part:yield s
def score(d,part,check):
    if part=='test' and not FIXED.exists():raise ValueError('Freeze validation results first')
    lengths={}
    for r in samples(part):
        for v in r['cells']:
            if v['status']=='ok':
                assert lengths.setdefault(v['hash'],v['n'])==v['n']
    rows=load(windows(d,part))
    for r in rows:
        h=r.pop('id')
        assert h==sha(r['text'])
        r.update(n=lengths[h],hash=h,values={},clips=[])
    assert len(lengths)==len(rows)
    local(rows)
    for engine in ('desklib','luca'):
        for r,z in zip(rows,load(d/('snap-'+part)/(engine+'.jsonl')),strict=True):
            assert r['hash']==z['id']==z['hash']
            if z['clipped']:r['clips'].append(engine)
            r['values'][engine]=z['margin']
            r[engine]=z['raw']
    store_rows(OUT/('snap-'+part+'-scores.jsonl.gz'),rows,check)
    print('Recorded',part,len(rows),'clipped',sum(bool(r['clips']) for r in rows))
def archived(part):
    records=readgz('snap-'+part+'-scores.jsonl.gz')
    by={}
    cfg=json.loads(RELEASE.read_bytes())
    for z in records:
        assert z['hash'] not in by
        for k,offsets in [('desklib',[0]),('luca',[9.6875,9.25,9.544375000000002])]:
            assert abs(z['values'][k]-max(a-b for a,b in zip(z[k],offsets,strict=True)))<1e-8
        z['values']['cross']=standard(z['lexical'],cfg[str(z['n'])]['normal'])
        assert set(z['values'])==set(methods(z['n'])) and all(map(math.isfinite,z['values'].values()))
        by[z['hash']]=z
    seen=set()
    for s in samples(part):
        for v in s['cells']:
            if v['status']!='ok':continue
            z=by[v['hash']]
            seen.add(z['hash'])
            assert v['n']==z['n']
            v.update(values=z['values'],clips=z['clips'])
        yield s
    assert seen==set(by)
def freeze():
    grouped=collections.defaultdict(list)
    samples0=list(archived('validation'))
    for r in samples0:
        if r['excluded'] or r['label']!=0:continue
        for v in r['cells']:
            if v['status']=='ok' and not v['clips']:
                grouped[r['form'],r['register'],v['n']].append((r['paper'],v['values']))
    result={}
    for (form,role,n),entries in sorted(grouped.items()):
        papers,values=zip(*entries)
        assert len(papers)==len(set(papers))
        cfg=thresholds(values,methods(n)) if len(papers)>=100 else {}
        for z in cfg.values():del z['centiles']
        result['/'.join([form,role,str(n)])]=dict(n=len(entries),ids=fingerprint(papers),cuts=cfg)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    p.add_argument('action',choices=['reference','validation','test','cached'])
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    path=OUT/'snap-archive.jsonl.gz'
    if a.action=='reference':
        rows=raw_reference(a.cache)
        store_rows(path,rows,a.check)
        cfg=reference(rows)
        save(RELEASE,cfg,a.check)
        print('Archive',len(rows),fingerprint(cfg))
    elif a.action in PARTS:
        score(a.cache,a.action,a.check)
    else:
        cfg=reference(readgz(path.name))
        save(RELEASE,cfg,True)
        print('Sample count',sum(1 for row in archived('test')))
    if a.action in ('validation','cached'):
        results=freeze()
        save(FIXED,results,a.check or a.action=='cached')
        print('Frozen',fingerprint(results),{k:v['n'] for k,v in results.items()})
if __name__=='__main__':main()
