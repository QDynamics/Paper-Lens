"""Rebuild using the *unmodified* 2.0 source archive as argument. No raw writing."""
import sys, math, json, hashlib, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=Path(sys.argv[1]).resolve()
if OLD==ROOT or not __debug__: raise RuntimeError("Use an isolated 2.0 checkout and enable assertions")
sys.path.insert(0,str(OLD/'research/v2'))
from whole_order import index, paired, populate, fixed_groups, ALGORITHMS, doc_value

def digest(b):
    return hashlib.sha256(b).hexdigest()
assert digest((OLD/'research/v2/whole-input.jsonl.gz').read_bytes())=='0428d0381fd7412baf07f5ae680e4e2c791f97bc31f104a59af9c83f8f18456f'
h,s,_=index()
pairs=populate(h,s,paired(h,s),fixed_groups())['introduction']
lookup={id(d):r for d,r in zip(h,s,strict=True)}
subset=[p for p in pairs if p[0]['old'] is not None and all(d['strict'] and d['grouped'] for d in p)]
assert len(subset)==len(set(a['paper'] for a,b in subset))==2550
def split(a):
    if a['domain']=='quant-ph':return 'quantum'
    key='paper-lens-2.1/intro/'+str(a['paper'])
    return 'calibration' if int(digest(key.encode())[0],16)<8 else 'other'
groups={k:[p for p in subset if split(p[0])==k] for k in ('calibration','other','quantum')}
assert len(groups['quantum'])==141
values={id(d):doc_value(d,lookup[id(d)]) for p in subset for d in p}
config={'study':'IDMGSP CC · retrospective / Physics','calibration':len(groups['calibration']),'methods':{}}
def rate(hit,n):
    p=hit/n
    z=1.95996398454
    w=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return dict(hits=hit,n=n,wilson95=[round((p+z*z/(2*n)+sign*w)/(1+z*z/n),5) for sign in (-1,1)])
result={'papers':{k:{'n':len(v),'digest':digest('\n'.join(sorted(str(a['paper']) for a,b in v)).encode())} for k,v in groups.items()},'methods':{}}
for k in ALGORITHMS:
    cfg=config['methods'][k]={}
    result['methods'][k]={}
    def value(d):return values[id(d)][k]['mean']
    base=sorted(value(a) for a,b in groups['calibration'])
    for j,(label,budget) in enumerate([('p05',5),('p01',1)]):
        # Strict >. Never break a tie in favor of detecting more papers.
        t=base[len(base)-1-len(base)*budget//100]
        cfg[label]=t
        table=result['methods'][k][label]={}
        for name,rows in groups.items():
            out=table[name]={}
            for col,arm in enumerate(['original','rewrite']):
                prev=[p[col]['score'][k][j]['intro']['above'] for p in rows]
                hits=[value(p[col])>t for p in rows]
                out[arm]=dict(coverage=rate(sum(prev),len(rows)),mean=rate(sum(hits),len(rows)),
                              gained=sum(b and not a for a,b in zip(prev,hits)),
                              lost=sum(a and not b for a,b in zip(prev,hits)))
config['quantum']={k:{b:{arm:records['quantum'][arm]['mean']['hits'] for arm in ('original','rewrite')} | {'n':141}
                     for b,records in tables.items()} for k,tables in result['methods'].items()}
artifacts={ROOT/'lib/references/intro-mean.json':config,HERE/'section.json':result}
for path,data in artifacts.items():
    content=(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if '--write' in sys.argv:path.write_bytes(content)
    assert path.read_bytes()==content
cases=[]
for pair in subset:
    for d in pair:
        for k in ALGORITHMS:
            it=iter(lookup[id(d)][k]['rows']) if k!='quick' else None
            blocks=[]
            for j,b in enumerate(d['blocks']):
                row=next(it) if it is not None and b['eligible'] else None
                if j in d['usable']:
                    blocks.append([b['n'],b['raw'] if k=='quick' else row['margin']])
            val=values[id(d)][k]['mean']
            cases.append(['contrast' if k=='quick' else k,blocks,val,
                          [c['intro']['above'] for c in d['score'][k]],
                          [val>config['methods'][k][b] for b in ['p05','p01']]])
subprocess.run(['node',str(HERE/'parity.cjs')],input=json.dumps(cases,allow_nan=False).encode(),check=True)
print(config)
for k,v in result['methods'].items():
    for p,rows in v.items():
        print(k,p,[(g,[(a['coverage']['hits'],a['mean']['hits'],a['mean']['n']) for a in rows[g].values()]) for g in ('other','quantum')])
