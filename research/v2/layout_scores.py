"""Recompute exact words, quick scores and cutoff crossings for each typesetting variant."""
import argparse,subprocess,tempfile,json,math,hashlib
from pathlib import Path
from collections import Counter
from layout_input import BASE,HERE,ROOT,PREP,NAME,PLAN,PILOT,FORMS,records,read,save,dh,ordered,signatures,sha,install
from paragraph_score import CLASSIFIERS,OFFSETS
from measure import rate
LEDGER=BASE/'scores.jsonl.gz'
COST=BASE/'cost.json'
REPORT=BASE/'analysis.json'
BASELINE=read(ROOT/'lib/budgets.json')
PHYS=read(ROOT/'lib/physics-guard.json')
ENGINES=['quick',*CLASSIFIERS]
CODES=['lib/detect.js','lib/contrast.js','lib/body-statistics.json','lib/budgets.json','lib/physics-guard.json',
      'research/v2/layout-stat.cjs','research/v2/layout_scores.py']
def signature():return {k:dh(ROOT/k) for k in CODES}
def review(r,i,seq):
    assert r['id']=='p'+str(i) and len(r['hash'])==64 and r['words']>0
    seq.update((r['id']+' '+r['hash']+'\n').encode())
    assert math.isfinite(r['rank']) and math.isfinite(r['contrast'])
    for k in CLASSIFIERS:
        y=r[k]
        assert isinstance(y['clipped'],bool) and set(y)=={'raw','margin','clipped'}
        assert abs(max(v-z for v,z in zip(y['raw'],OFFSETS[k],strict=True))-y['margin'])<1e-8
def reconstruct(d,timing,check):
    sub=d/NAME
    if check:assert LEDGER.is_file()
    seq=hashlib.sha256()
    nz=0
    costs={k:dict(ms=[],init=set(),clipped=0) for k in CLASSIFIERS}
    with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as stats:
        with (sub/'windows.jsonl').open('rb') as f:
            subprocess.run(['node',str(HERE/'layout-stat.cjs')],stdin=f,stdout=stats,check=True)
        stats.seek(0)
        for item,quick,*external in zip(records(sub/'windows.jsonl'),map(json.loads,stats),
            *[records(sub/(k+'.jsonl')) for k in CLASSIFIERS],strict=True):
            assert item['id']==quick['id'] and sha(item['text'])==quick['hash']
            for k,v in zip(CLASSIFIERS,external,strict=True):
                assert v['id']==quick['id'] and v['hash']==quick['hash']
                quick[k]={key:v[key] for key in ('raw','clipped','margin')}
                c=costs[k]
                c['ms'].append(v['ms']);c['init'].add(v['setup']);c['clipped']+=v['clipped']
            review(quick,nz,seq)
            nz+=1
            out.write(json.dumps(quick,separators=(',',':'),allow_nan=False).encode()+b'\n')
        assert nz==read(PLAN)['rows'] and seq.hexdigest()==read(PLAN)['ordered']
        install(out,LEDGER,True)
    if timing:
        stamp={k:dict(**read(sub/(k+'-component.json')),init=sorted(v['init']),inputs=nz,ms=math.fsum(v['ms'])/nz,
            seconds=math.fsum(v['ms'])/1000,clipped=v['clipped']) for k,v in costs.items()}
        save(COST,dict(timings=stamp,source=dh(PLAN),scores=dh(LEDGER),scripts=signature()),False)
def cache():
    p=read(PLAN);d=read(COST)
    assert signatures(False)==read(PILOT)['methods'] and signatures(True)==p['methods'] and p['pilot']==dh(PILOT)
    assert d['scores']==dh(LEDGER) and d['source']==dh(PLAN) and d['scripts']==signature()
    units=list(records(PREP));scores=list(records(LEDGER))
    assert p['sample']==len(units) and ordered(units)==p['requested'] and len(scores)==p['rows']
    seq=hashlib.sha256()
    for i,r in enumerate(scores):review(r,i,seq)
    assert p['ordered']==seq.hexdigest()
    for k,c in d['timings'].items():
        assert c['component']==k and c['inputs']==len(scores) and 0<min(c['init'])
        assert abs(c['seconds']*1000/len(scores)-c['ms'])<1e-8 and c['clipped']==sum(s[k]['clipped'] for s in scores)
    for r in units:
        for v in r['variants'].values():
            if v.get('skip'):continue
            assert v['n']==scores[v['slot']]['words']==sum(v['breaks'])
    return units,scores
def value(b,ledger,m,p):
    s=ledger[b['slot']]
    k=('rank' if b['ref']=='abstract' else 'contrast') if m=='quick' else m
    raw=s[k] if m=='quick' else s[k]['margin']
    baseline=BASELINE[b['ref']][k]
    guard=PHYS.get(b['role'],{}).get(k,baseline)
    return raw,raw>max(baseline[p],guard[p])
def usable(v,s):
    return not v.get('skip') and not any(s[v['slot']][k]['clipped'] for k in CLASSIFIERS)
def evaluate(rows,scores,k):
    matched=[r for r in rows if k in r['variants']]
    def controls(r):
        v=r['variants']
        return [v[x] for x in ('base',k,'plain','new-'+k)]
    shared=[r for r in matched if all(usable(v,scores) for v in controls(r))]
    summary=dict(all=len(rows),transformed=len(matched),comparable=len(shared),methods={})
    for key in ('prior','current'):
        def pair(r):
            a,b,x,y=controls(r)
            return (a,b) if key=='prior' else (x,y)
        active=[r for r in matched if not any(v.get('skip') for v in pair(r))]
        s=summary[key]=dict(scopeLost=len(matched)-len(active),valid=len(active))
        for field in ('slot','terms','breaks','cites','eq','role','ref'):
            s[field]=sum(pair(r)[0][field]!=pair(r)[1][field] for r in active)
        s['examples']=[r['code'] for r in matched if any(v.get('skip') for v in pair(r)) or
            pair(r)[0]['slot']!=pair(r)[1]['slot'] or pair(r)[0]['breaks']!=pair(r)[1]['breaks']][:12]
        for m in ENGINES:
            group=summary['methods'].setdefault(m,{})
            for p in ('p05','p01'):
                changed=Counter()
                affected=set()
                peak=0
                total=[]
                for r in shared:
                    a,b=pair(r)
                    x,y=value(a,scores,m,p);u,v=value(b,scores,m,p)
                    if x!=u:changed['raw']+=1
                    total.append(abs(x-u));peak=max(peak,abs(x-u))
                    if y!=v:affected.add(r['owner'])
                    changed['flip']+=int(y!=v)
                    changed['extra']+=int(v and not y);changed['lost']+=int(y and not v)
                    changed['base']+=y;changed['transformed']+=v
                group.setdefault(p,{})[key]=dict(n=len(shared),changes=changed,peak=peak,
                  mean=math.fsum(total)/len(shared) if total else None,
                  byOwner=rate(len(affected),len({r['owner'] for r in shared})))
    return summary
def report(check):
    rows,scores=cache()
    differences=Counter()
    for r in rows:
        base,v=r['variants']['base'],r['variants']['plain']
        for k in base:differences[k]+=base[k]!=v.get(k)
    out=dict(verified=dh(COST),unchangedText=differences,
        all={k:evaluate(rows,scores,k) for k in FORMS},
        roles={g:{k:evaluate([r for r in rows if r['kind']==g],scores,k) for k in FORMS}
               for g in ['abstract','introduction','figure']})
    save(REPORT,out,check)
    print(dh(REPORT))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    a=p.add_mutually_exclusive_group()
    a.add_argument('--check',action='store_true');a.add_argument('--timing',action='store_true')
    z=p.parse_args()
    if z.cache:reconstruct(z.cache,z.timing,z.check)
    report(z.check)
