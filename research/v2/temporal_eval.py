"""A secondary comparison for earlier quantum-topic articles, with later controls."""
import csv,gzip,hashlib,json,math,sys,subprocess,tempfile
from pathlib import Path
from collections import defaultdict,Counter
import xml.etree.ElementTree as ET
import numpy as np
from physics import jats
from strict import TITLE
from strict_eval import read,table
from validation import join
from ledger_inputs import entries
from shift_prepare import train
from transfer import reference
from paper_eval import readgz
from measure import ROOT,HERE,OUT,load,rate,dump,bootstrap
from guard import ROLES

SCOPE={'abstract0':('rank','shift','combined','desklib','luca'),
       'introduction120':('contrast','edits','desklib','luca'),
       'figure120':('contrast','edits','desklib','luca'),
       'introduction60':('contrast','desklib','luca'),'figure60':('contrast','desklib','luca')}
BUDGETS={'p05':.05,'p01':.01}

def verify(path,data):
    if path.exists() or '--cached' in sys.argv or '--check' in sys.argv:assert json.loads(path.read_bytes())==data,path.name
    else:dump(path,data)
def known(d):
    for row in reference(d):yield dict(reference=row['set'],text=row['text'])
    banned=set(read('phrase-counts.json')['excluded'])
    for r in train(d):
        if r['paper'] not in banned:
            for text in r['values']:yield dict(reference='ref',text=text)
    with (d/'body-study/derive.jsonl').open('rb') as f:
        for line in f:
            row=json.loads(line)
            if row['fitted'] or row['seen']:continue
            for cell in row['cells']:yield dict(reference='ref',text=cell['text'])
def records(d):
    yield from known(d)
    active=table('temporal-index.csv')
    old=table('physics-index.csv')+table('strict-index.csv')
    def keys(xs,k):return [x[k].strip().lower() for x in xs if x[k].strip()]
    for k in ('paper','doi'):
        ids=keys(active,k)
        assert len(ids)==len(set(ids)) and not set(ids).intersection(keys(old,k))
    data=join(d/'temporal')
    by=defaultdict(list)
    for r in data:
        if r['origin']!='caption':by[r['paper']].append(r)
    def combine(views):
        joined=load(d/views/'windows.jsonl')
        return {r['id']:r['text'] for r in joined}
    texts=combine('temporal')
    def entry(r,name):
        return dict(origin=name,size=r['size'],n=r['n'],complete=r['complete'],hash=r['hash'],
               text=texts[r['id']],desklib=r['desklib'],luca=r['luca'])
    for meta in sorted(active,key=lambda r:(r['split'],r['paper'])):
        if meta['status']!='ok':continue
        paper=meta['paper']
        raw=(d/'temporal'/'xml'/(paper+'.xml')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==meta['sha256']
        title=jats(ET.fromstring(raw).find('./front/article-meta/title-group/article-title'))
        yield dict(part=meta['split'],paper=paper,title=bool(TITLE.search(title)),
            views=[entry(r,r['origin']) for r in by[paper]])
    texts=combine('transfer')
    derivatives=defaultdict(list)
    for r in readgz('transfer-scores.jsonl.gz'):
        if r['set']!='idm' or r['section']=='conclusion' or not r['clean'] or not r['edit'] or r['origin'] not in ('original','reworded'):continue
        derivatives[r['paper']].append(dict(**entry(r,r['section']),arm=r['origin'],quantum=r['domain']=='quant-ph'))
    for paper,views in derivatives.items():yield dict(part='contrast',paper=paper,title=False,views=views)

def ledger(d):
    file=OUT/'temporal-scores.jsonl.gz'
    if d:
        with tempfile.TemporaryFile() as src:
            for row in records(d):src.write(json.dumps(row,ensure_ascii=True).encode()+b'\n')
            src.seek(0)
            run=subprocess.run(['node','--max-old-space-size=5200',str(HERE/'temporal.cjs')],stdin=src,stdout=subprocess.PIPE,check=True)
        raw=run.stdout
        assert b'"text":' not in raw
        if file.exists():assert gzip.decompress(file.read_bytes())==raw
        else:file.write_bytes(gzip.compress(raw,mtime=0))
    return readgz(file.name)
def tolerance(n,a):
    # Strict upper tail. For k+1 expected exceedances in descending order,
    # a successful binomial count of at least k+1 gives the confidence.
    c=(1-a)**n
    sum_=c
    if c>.05:return None
    k=0
    while k<n:
        c*=(n-k)*a/((k+1)*(1-a))
        if sum_+c>.05:break
        sum_+=c;k+=1
    prob=1-sum_
    assert prob>=.95 and 0<=k<n
    return dict(k=k,confidence=prob)
def previous(role,m,p):
    if m in ('shift','combined'):
        data=json.loads((ROOT/'lib/abstract-language.json').read_bytes())
        return max(data['base'][m][p],data['physics'][m][p])
    if m=='edits':
        r=json.loads((ROOT/'lib/body-language.json').read_bytes())['bounds']
        return max(r['archive'][p],r[role][p])
    return max(json.loads((ROOT/'lib/physics-guard.json').read_bytes())[role][m][p],
        json.loads((ROOT/'lib/budgets.json').read_bytes())[ROLES[role]][m][p])
def panel(data,part,role,clean=True,title=False):
    groups=defaultdict(dict)
    for r in data:
        if r['part']!=part or title and not r['title'] or clean and (r['fitted'] or r['prior']):continue
        for v in r['views']:
            if v['origin']+str(v['size'])!=role or not v['complete']:continue
            if v['origin']=='abstract' and not 80<=v['n']<=360:continue
            groups[r['paper']][v.get('arm','original')]=v
    return [a for a in groups.values() if 'original' in a and (part!='contrast' or 'reworded' in a)]
def frequency(arm,m,t,group='original'):
    y=[r[group] for r in arm]
    marked=sum(r['values'][m]>t for r in y)
    return dict(rate=rate(marked,len(y)),perK=1000*marked/sum(r['n'] for r in y) if y else None)
def calibrate(data):
    cfg={}
    for role,methods in SCOPE.items():
        ref=panel(data,'early',role)
        z=cfg[role]=dict(n=len(ref),options={})
        for m in methods:
            values=sorted([r['original']['values'][m] for r in ref],reverse=True)
            spec=z['options'][m]={}
            for p,a in BUDGETS.items():
                q=tolerance(len(values),a)
                if q:
                    old=previous(role,m,p);bound=values[q['k']]
                    spec[p]=dict(**q,baseline=old,bound=bound,threshold=max(old,bound))
                else:spec[p]=None
    return cfg

def compare(data,cfg):
    report={}
    release={}
    for part in ['early','later','contrast']:
        rows=[r for r in data if r['part']==part]
        report[part]=dict(available=len(rows),prior=sum(r['prior'] for r in rows),fitted=sum(r['fitted'] for r in rows),
              retained=sum(not r['fitted'] and not r['prior'] for r in rows))
    report['roles']={}
    for role,table_ in cfg.items():
        later=panel(data,'later',role)
        supplied=panel(data,'later',role,False)
        group=panel(data,'later',role,True,True)
        stress=panel(data,'contrast',role)
        quantum=[r for r in stress if r['original'].get('quantum')]
        info=report['roles'][role]=dict(reference=table_['n'],later=len(later),unfiltered=len(supplied),
            titleMatch=len(group),known=len(stress),methods={})
        rolecfg=release[role]={}
        for m,spec in table_['options'].items():
            score=info['methods'][m]={}
            app=rolecfg[m]={}
            for p,setting in spec.items():
                original=previous(role,m,p)
                if setting is None:
                    score[p]=None
                    continue
                stats=score[p]={}
                for k,t in [('current',original),('augmented',setting['threshold'])]:
                    check=stats[k]=dict(threshold=t,later=frequency(later,m,t),unfiltered=frequency(supplied,m,t),
                                            titleMatch=frequency(group,m,t))
                    if stress:
                        for a in ['original','reworded']:
                            check[a]=frequency(stress,m,t,a)
                            check['quantum-'+a]=frequency(quantum,m,t,a)
                v=stats['current'];z=stats['augmented']
                assert z['later']['rate'][0]<=v['later']['rate'][0]
                app[p]=dict(n=table_['n'],k=setting['k'],bound=setting['bound'],threshold=setting['threshold'],baseline=original,
                    current=v['later']['rate'],augmented=z['later']['rate'])
                if stress:app[p].update(stressOriginal=v['reworded']['rate'],stressAugmented=z['reworded']['rate'])
                if p=='p05':print(role,m,table_['n'],len(later),v['later']['rate'][0],z['later']['rate'][0],
                               'previous revisions',len(stress),v['reworded']['rate'][0] if stress else '-',z['reworded']['rate'][0] if stress else '-')
    verify(OUT/'temporal.json',report);verify(ROOT/'lib/temporal-reference.json',release)
    print({k:r for k,r in report.items() if k!='roles'})

if __name__=='__main__':
    assert tolerance(58,.05) is None and tolerance(59,.05)['k']==0
    assert tolerance(298,.01) is None and tolerance(299,.01)['k']==0
    if '--use-scored' in sys.argv and not (OUT/'temporal-frozen.json').exists():
        raise RuntimeError('Freeze the earlier group before checking the later group.')
    data=ledger(None if '--cached' in sys.argv or '--use-scored' in sys.argv else Path(sys.argv[1]))
    cfg=calibrate(data)
    if '--freeze' not in sys.argv and not (OUT/'temporal-frozen.json').exists():
        raise RuntimeError('Use --freeze first. This step only computes early controls.')
    verify(OUT/'temporal-frozen.json',cfg)
    if '--freeze' not in sys.argv:compare(data,cfg)
