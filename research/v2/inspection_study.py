"""Held-out numerical reading cues. Frozen ranking, separate source and cached checks."""
import argparse
from collections import Counter
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile
import numpy as np

from conditions_sources import DIR,LIST,check as sources_check
from measure import HERE,ROOT,rate
from papers import papers
from claim_context import links,CANON,KEYS,LABEL,digest,freeze
from publish_notes import emit
from strict_eval import table

METHODS=DIR/'inspection-methods.json'
SAMPLE=DIR/'inspection-sample.json'
LABELS=DIR/'inspection-labels.json'
SEAL=DIR/'inspection-seal.json'
SCORES=DIR/'inspection-scores.json'
RESULT=DIR/'inspection-analysis.json'
BUDGET=dict(conflict=40,supported=45,insufficient=45)
NAMES=['lib/inspection.js','lib/pair-reading.js','lib/structure.js','lib/science.js','lib/claims.js',
       'lib/claim-context.js','research/v2/inspection-pairs.cjs','research/v2/evidence.cjs']
DRAWS=10000
SEED=20261223

def read(path):return json.loads(path.read_bytes())
def dh(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def lock(create=False):
    manifest=dict(hashes={s:dh(ROOT/s) for s in NAMES},sample=BUDGET,limit=8,
                  gate={'minPairs':60,'minDelta':.05,'lower':0,'badOffsets':0},
                  control='Nearest eight lexical tokens by UTF-16 character gap. Ties use source order.',
                  seed=SEED,draws=DRAWS)
    freeze(METHODS,manifest,not create)
    print('Method',dh(METHODS))

def select(d,create=False):
    lock()
    sources_check()
    data,items=links(d,'conditions',True)
    assert {r['paper'] for r in data}=={x['paper'] for x in table(LIST) if x['status']=='ok'}
    clean={k:{a:b for a,b in v.items() if a!='quote'} for k,v in items.items()}
    picked=[];used=set()
    for status,n in BUDGET.items():
        count=0
        for k in sorted(clean,key=lambda k:digest('inspect-sample:'+k)):
            r=clean[k]
            if r['after']!=status or r['paper'] in used:continue
            used.add(r['paper'])
            picked.append({field:r[field] for field in ['key','paper','target','abstract','passage','match','pairHash']})
            count+=1
            if count>=n:break
    picked.sort(key=lambda r:digest('inspect-blind:'+r['key']))
    for i,x in enumerate(picked,1):x['i']=i
    frame=dict(methods=dh(METHODS),index=dh(LIST),papers=len(data),eligible=len(items),
               articles=CANON([(r['paper'],r['checksum']) for r in data]),links=CANON(clean),selected=picked)
    freeze(SAMPLE,frame,not create)
    print('Papers',len(data),'eligible',len(items),'selected',len(picked),dh(SAMPLE))

def rows(d,stage):
    sample=read(SAMPLE)
    keys={s['paper']:s for s in sample['selected']}
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g:
        for p in papers(d,True,'conditions',chosen=set(keys)):
            f.write(json.dumps(dict(pair=keys[p['paper']],paper=p['paper'],text=p['text']),ensure_ascii=True).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'inspection-pairs.cjs'),'--'+stage],stdin=f,stdout=g,check=True)
        g.seek(0)
        output=sorted(map(json.loads,g),key=lambda x:x['i'])
    assert [r['i'] for r in output]==list(range(1,len(keys)+1))
    return output

def prepare(d):
    if SAMPLE.exists() or SEAL.exists():raise ValueError('Sample already frozen')
    select(d,True)
    questions=rows(d,'questions')
    folder=ROOT/'test-output'
    folder.mkdir(exist_ok=True)
    freeze(folder/'inspection-questions.json',questions)

def blind(d):
    # Allows recovery if preparing the local, unscored question sheet was interrupted.
    if SEAL.exists():raise ValueError('Labels already frozen')
    select(d)
    freeze(ROOT/'test-output'/'inspection-questions.json',rows(d,'questions'))

def validate_labels(labels,questions):
    for x,v in zip(labels,questions,strict=True):
        assert x['i']==v['i'] and x['label'] in KEYS
        for name in ('a','b'):
            if x[name] is None:continue
            assert x[name] in [t[1:] for t in v[name]['tokens']]

def seal(check):
    lock()
    labels=read(LABELS)
    sample=read(SAMPLE)
    assert sample['methods']==dh(METHODS) and sample['index']==dh(LIST)
    assert [r['i'] for r in sample['selected']]==[x['i'] for x in labels]
    for s,r in zip(sample['selected'],labels,strict=True):
        assert r['label'] in KEYS
        for side,sentence,target in [('a','abstract','target'),('b','passage','match')]:
            if r[side] is None:continue
            x,y=r[side]
            assert s[sentence][0]<=x<y<=s[sentence][1] and (x>=s[target][1] or y<=s[target][0])
    if not check:validate_labels(labels,read(ROOT/'test-output'/'inspection-questions.json'))
    data=dict(method=dh(METHODS),sample=dh(SAMPLE),labels=dh(LABELS),pairs=len(labels),
              eligible=sum(x['a'] is not None and x['b'] is not None for x in labels),
              model='gpt-6.3-astra',scope='One developer session. One key word per answerable side. No external readers.')
    freeze(SEAL,data,check)
    print('Seal',dh(SEAL),data['pairs'],data['eligible'])

def compare(rows):
    n=len(rows)
    if not n:return dict(n=0)
    x=np.array(rows,dtype=int)
    change=x[:,1]-x[:,0]
    p=np.bincount(change+1,minlength=3)/n
    sample=np.random.default_rng(SEED).multinomial(n,p,DRAWS)
    return dict(n=n,before=rate(int(x[:,0].sum()),n),after=rate(int(x[:,1].sum()),n),
                lost=int((change<0).sum()),gained=int((change>0).sum()),delta=float(change.mean()),
                interval=np.quantile((sample[:,2]-sample[:,0])/n,[.025,.975]).tolist())

def evaluate(items):
    pair=[];a=[];b=[];out=[];unused=Counter();decisions=Counter();empty=Counter();budget=Counter()
    for label,row,s in items:
        assert label['i']==row['i']==s['i'] and row['key']==s['key']
        decisions[label['label']+'/'+row['decision']]+=1
        hits={}
        for side,arr in [('a',a),('b',b)]:
            pos=label[side]
            record=row[side]
            for name in ('base','candidate'):
                assert len(record[name])<=record['capacity']<=8
                assert len(set(map(tuple,record[name])))==len(record[name])
                if not record[name]:empty[name]+=1
                budget[name]+=len(record[name])
            if pos is None:
                unused[side]+=1
                continue
            hit=[int(pos in record[k]) for k in ('base','candidate')]
            arr.append(hit)
            hits[side]=hit
        if len(hits)==2:
            value=[int(u and v) for u,v in zip(hits['a'],hits['b'],strict=True)]
            pair.append(value)
            if value[0]!=value[1]:out.append(dict(i=label['i'],gain=value[1]==1))
    return dict(n=len(items),paired=compare(pair),abstract=compare(a),body=compare(b),
                unused=dict(unused),empty=dict(empty),words=dict(budget),judgment=dict(decisions),
                badOffsets=sum(len(row['bad']) for _,row,_ in items),changed=out)

def stats(check):
    labels=read(LABELS)
    samples=read(SAMPLE)['selected']
    scores=read(SCORES)
    data=list(zip(labels,scores,samples,strict=True))
    assert len({s['paper'] for s in samples})==len(labels)
    a=evaluate(data)
    p=a['paired']
    rule=read(METHODS)['gate']
    gate=dict(pairs=p['n']>=rule['minPairs'],gain=p.get('delta',0)>=rule['minDelta'],
              lower=p.get('interval',[0])[0]>rule['lower'],locations=a['badOffsets']==rule['badOffsets'])
    assert a['abstract']['n']+a['unused'].get('a',0)==len(labels)
    assert a['body']['n']+a['unused'].get('b',0)==len(labels)
    status={k:evaluate([t for t in data if t[1]['decision']==k]) for k in KEYS}
    parts={x['paper']:x['split'] for x in table(LIST)}
    groups={k:evaluate([t for t in data if parts[t[2]['paper']]==k]) for k in sorted(set(parts.values()))}
    output=dict(seal=dh(SEAL),scores=dh(SCORES),all=a,status=status,groups=groups,gate=gate,enabled=all(gate.values()))
    freeze(RESULT,output,check)
    print('Locations',a['badOffsets'],'gate',gate,'paired',p)

def publish(check):
    result=read(RESULT)
    r=result['all']
    v=dict(enabled=result['enabled'],scope='Word location proxy in paired published sentences. One developer, no independent readers.',
           papers=r['n'],paired=r['paired'],study=result['seal'])
    js="// Generated by research/v2/inspection_study.py after the held-out test.\n'use strict';\n"
    js+='module.exports='+json.dumps(v,allow_nan=False,separators=(',',':'))+';\n'
    emit(ROOT/'lib/pair-policy.js',js,check)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['lock','select','blind','seal','score','publish','cached','sources'])
    p.add_argument('directory',type=Path,nargs='?')
    a=p.parse_args()
    if (a.directory is not None)!=(a.mode in ('select','score','blind','sources')):
        p.error('Only select, blind, score and sources require a source cache')
    if a.mode=='lock':return lock(True)
    if a.mode=='select':return prepare(a.directory)
    if a.mode=='blind':return blind(a.directory)
    seal(a.mode!='seal')
    if a.mode=='seal':return
    if a.mode in ('score','sources'):
        select(a.directory)
        validate_labels(read(LABELS),rows(a.directory,'questions'))
        live=a.mode=='sources'
        freeze(SCORES,rows(a.directory,'release' if live else 'results'),live)
    stats(a.mode!='score')
    if a.mode!='score':publish(a.mode!='publish')

if __name__=='__main__':main()
