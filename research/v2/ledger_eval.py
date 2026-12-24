"""Held-apart comparisons for an optional, deterministic offline body view."""
import numpy as np
from collections import defaultdict
import math,json,gzip,hashlib,sys
from pathlib import Path
from measure import OUT,ROOT,rate,thresholds,bootstrap,auc,dump
from mixed_eval import roc,interval,aggregate,tally
from paper_eval import readgz,read

RAW=('contrast','phrase','paraphrase','summary')
METHODS=('contrast','language','edits','all','peak')
BUDGETS=('p05','p01')

def verify(path,value):
    if path.exists() or '--cached' in sys.argv:assert json.loads(path.read_bytes())==value,path.name
    else:dump(path,value)
def normalize(records):
    return {k:{'mean':float(np.mean([r['values'][k] for r in records])),
        'sd':float(np.std([r['values'][k] for r in records]))} for k in RAW}
def mix(rec,normal):
    v=rec['values']
    a,b,c,d=[(v[k]-normal[k]['mean'])/normal[k]['sd'] for k in RAW]
    rec.update(contrast=v['contrast'],language=(a+b)/2,edits=(a+(c+d)/2)/2,
        all=(a+(b+c+d)/3)/2,peak=max(a,b,c,d))
    # Supplementary replay only. The historical METHODS and selections stay fixed.
    rec['cross']=.5*b+.25*c+.25*d
    return rec
def calibrate(rows):
    ref=[r for r in rows if r['part']=='archive']
    assert len(ref)==1000
    normal=normalize(ref)
    config=dict(normal=normal)
    for part in ['archive','introduction120','figure120']:
        records=[mix(r,normal) for r in rows if r['part']==part]
        config[part]=thresholds(records,METHODS)
        origin=json.loads((ROOT/'lib/budgets.json').read_bytes())['body'] if part=='archive' else json.loads((ROOT/'lib/physics-guard.json').read_bytes())[part]
        for p in BUDGETS:
            assert abs(origin['contrast'][p]-config[part]['contrast'][p])<1e-10,(part,p,origin['contrast'][p],config[part]['contrast'][p])
    return config
def limit(ref,k,budget,role=None):
    a=ref['archive'][k][budget]
    return max(a,ref[role][k][budget]) if role in ('introduction120','figure120') else a
def samples(data,ref):
    for r in data:
        r['mixed']=bool(r['labels'][0] and sum(r['labels'][2:]))
        for c in r['cells']:
            mix(c,ref['normal'])
            c['order']=hashlib.sha256(('control:'+str(r['paper'])+'-'+str(c['slot'])).encode()).hexdigest()
def choose(blocks,positive=False,pure=False):
    allowed=[i for i,r in enumerate(blocks) if (not pure or r['n']==120) and
      (sum(r['origin'][:2])==0 if positive else r['origin'][0]==r['n'])]
    return min(allowed,key=lambda i:blocks[i]['order'],default=None)
def auc_one(x,y):
    return roc(np.asarray(x,float),np.asarray(y,float))
def evaluate(rows,ref,keys,budgets,summary_only=False,pure=False):
    table=[[c for c in r['cells'] if not pure or c['n']==120] for r in rows]
    indices=[(choose(x),choose(x,True)) for x in table]
    mixed=[i for i,r in enumerate(rows) if r['mixed']]
    counts=lambda k:np.sum([x[k] for x in rows],axis=0).tolist()
    result=dict(articles=len(rows),eligible=sum(bool(x) for x in table),mixed=len(mixed),
        labels=counts('labels'),prose=counts('prose'),compared=np.sum([c['origin'] for x in table for c in x],axis=0).tolist(),
        inputs=sum(map(len,table)),methods={})
    z={}
    for key in keys:
        out=result['methods'][key]={}
        a,b=[np.asarray([float('nan') if pair[side] is None else t[pair[side]][key] for t,pair in zip(table,indices)]) for side in (0,1)]
        if not summary_only:out['auc']=auc_one(a,b)
        for p in budgets:
            th=limit(ref,key,p)
            ctrl=lambda vals:rate(int(np.sum(vals>th)),int(np.sum(np.isfinite(vals))))
            allcells=[tally(t,[c[key]>th for c in t]) for t in table]
            self=[allcells[i] for i in mixed]
            m,boots=aggregate(self)
            with np.errstate(divide='ignore',invalid='ignore'):
                boots['f1']=2/(1/boots['precision']+1/boots['recall'])
            m['f1']=interval(boots['f1'])
            out[p]=dict(cutoff=th,fp=ctrl(a),tp=ctrl(b),mixed=m)
            if not summary_only:out[p]['all']=aggregate(allcells)[0]
            if key=='contrast':z[p]=boots
            else:
                out[p]['change']={k:interval(boots[k]-z[p][k]) for k in ['precision','recall','f1','originalFP','paraphrase','summary']}
    return result

def development():
    rows=readgz('ledger-develop-scores.jsonl.gz')
    cfg=calibrate(rows)
    verify(OUT/'ledger-reference.json',cfg)
    data=[r for r in rows if r['part']=='develop' and not r['fitted'] and not r['seen']]
    samples(data,cfg)
    result=evaluate(data,cfg,METHODS,['p05'],True)
    possible=[];ordering=[]
    for k in METHODS:
        z=result['methods'][k]['p05']
        fpr=z['fp'][2];f1=z['mixed']['f1'][0]
        print(k,'neg P R F1',*(round(v,4) for v in [fpr,z['mixed']['precision'][0],z['mixed']['recall'][0],f1]))
        if k=='contrast':continue
        ordering.append((max(0,fpr-.06),-f1,k))
        if fpr<=.06 and z['change']['recall'][0]>0:possible.append((-f1,k))
    winner=min(possible)[1] if possible else min(ordering)[2]
    result.update(candidate=winner,qualified=bool(possible),eligibleCandidates=[k for _,k in sorted(possible)])
    verify(OUT/'ledger-development.json',result)
    print('Chosen',winner,bool(possible),flush=True)

if __name__=='__main__' and 'test' not in sys.argv:development()

def paired_gain(x,y):
    # Four cells of the paired decisions, resampled at the document level.
    a=np.asarray(x,int);b=np.asarray(y,int)
    n=len(a)
    assert len(b)==n and n
    counts=np.bincount(a*2+b,minlength=4)
    draws=np.random.default_rng(20261223).multinomial(n,counts/n,4000)
    return [float((b-a).mean()),*np.quantile((draws[:,1]-draws[:,2])/n,[.025,.975]).tolist()]
def statement(a,b,role,cfg,keys,paired=False,small=False):
    out=dict(originals=len(a),altered=len(b),paired=paired,methods={})
    assert a
    for key in keys:
        x=np.array([r[key] for r in a]);y=np.array([r[key] for r in b])
        entry=out['methods'][key]={}
        if b:entry['auc']=bootstrap(x,y,paired,1000) if not small else [auc(x,y)]
        for p in BUDGETS:
            for domain in ('physics','general'):
                t=limit(cfg,key,p,role if domain=='physics' else None)
                score=lambda z:rate(int(np.sum(z>t)),len(z))
                result=entry[domain+'-'+p]=dict(cutoff=t,fp=score(x),tp=score(y),perThousand=float((x>t).mean())*1000/120)
                if key!='contrast':
                    u=out['methods']['contrast'][domain+'-'+p]['cutoff']
                    result['changeFp']=paired_gain([r['contrast']>u for r in a],x>t)
                    if b:result['changeTp']=paired_gain([r['contrast']>u for r in b],y>t)
    return out
def transfers(data,cfg,keys,full):
    rows=[x for x in data if 'sections'in x and (full or not x['seen'] and not x['fitted'])]
    out={}
    for name in ('unseen','quant-ph','ood'):
        group=[r for r in rows if (r['part']=='unseen' and r['domain']=='quant-ph' if name=='quant-ph' else r['part']==name)]
        panel=out[name]=dict(n=len(group),allGenerated=sum(r['origin']=='generated' for r in group))
        for section in ['introduction','conclusion']:
            original=[];positive=[]
            for r in group:
                view=r['sections'][section]
                if 'values'in view:
                    mix(view,cfg['normal'])
                    (original if r['origin']=='original' else positive).append(view)
            panel[section]=statement(original,positive,section+'120',cfg,keys,small=full)
    return out

def older(data,cfg,keys):
    out={}
    rows=[r for r in data if r['part']=='sensitivity']
    drop={r['paper'] for r in rows if r['seen']}
    rows=[mix(r,cfg['normal']) for r in rows if r['clean'] and r['paper'] not in drop]
    for name in ('strict','verified'):
        for role in ('introduction','figure'):
            a=[r for r in rows if r['group']==name and r['origin']==role]
            out[name+'-'+role]=statement(a,[],role+'120',cfg,keys)
    a=[r for r in rows if r['case']=='ana']
    out['expert']=statement(a,[],'figure120',cfg,keys)
    for case,role in [('aig','introduction'),('idm','introduction'),('idm','conclusion')]:
        cases=[r for r in rows if r['case']==case and (case=='aig' or r['section']==role)]
        alt=['reworded','mixed'] if case=='aig' else ['reworded']
        a={v['paper']:v for v in cases if v['origin']=='original'}
        b={k:{v['paper']:v for v in cases if v['origin']==k and (case=='aig' or v['edited'])} for k in alt}
        ids=sorted(set(a).intersection(*(set(v) for v in b.values())))
        for c in alt:
            out[case+'-'+role+'-'+c]=statement([a[i] for i in ids],[b[c][i] for i in ids],role+'120',cfg,keys,paired=True)
    return out
def test():
    candidate=read('ledger-development.json')
    winner=candidate['candidate']
    keys=['contrast',winner]
    cfg=read('ledger-reference.json')
    data=readgz('ledger-prospective-scores.jsonl.gz')
    raw=[r for r in data if r['part']=='prospective']
    samples(raw,cfg)
    screened=[r for r in raw if not r['seen'] and not r['fitted']]
    assert not set(r['paper'] for r in screened)&{r['paper'] for r in read('ledger-counts.json')['pairs']}
    result=dict(candidate=winner)
    result['primary']=evaluate(screened,cfg,keys,BUDGETS)
    result['unfiltered']=evaluate(raw,cfg,keys,BUDGETS)
    result['exact']=evaluate(screened,cfg,keys,BUDGETS,pure=True)
    result['secondary']=transfers(data,cfg,keys,False)
    result['secondaryAll']=transfers(data,cfg,keys,True)
    result['known']=older(data,cfg,keys)
    a=result['primary']['methods']
    b=result['secondary']['unseen']['introduction']['methods']
    t=a[winner]['p05']
    u=b[winner]['physics-p05']
    checks=dict(development=bool(candidate['qualified']),
        mixedF1=t['change']['f1'][1]>0,mixedRecall=t['change']['recall'][1]>0,mixedFp=t['fp'][2]<=.06,
        mixedFpRise=t['fp'][2]-a['contrast']['p05']['fp'][2]<=.015,
        introFp=u['fp'][2]<=.06,introFpRise=u['changeFp'][0]<=.015,introTp=u['changeTp'][0]>=-.02)
    result['decision']=dict(checks=checks,passGate=all(checks.values()))
    print(result['decision'],flush=True)
    print('Primary clean',len(screened),result['primary']['mixed'],flush=True)
    for k in keys:
        r=a[k]['p05']
        print(k,'FPR, precision, recall, F1',*[round(z[0],4) for z in [[r['fp'][2]],r['mixed']['precision'],r['mixed']['recall'],r['mixed']['f1']]])
    for name,q in [(v+'-'+s,k[s]) for v,k in result['secondary'].items() for s in ('introduction','conclusion')]+list(result['known'].items()):
        fmt=lambda v:'-' if v is None else str(round(v[2],4))
        print(name,q['originals'],q['altered'],*[fmt(q['methods'][k]['physics-p05'][m]) for k in keys for m in ('fp','tp')])
    verify(OUT/'ledger-final.json',result)
if __name__=='__main__' and 'test' in sys.argv:test()
