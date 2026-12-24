"""Construct evaluation windows with fixed paper grouping. No manuscript text in outputs."""
from pathlib import Path
import argparse,collections,gzip,hashlib,json,subprocess
from measure import OUT,HERE,load
from matched import save,fingerprint,digest
from matched_score import SCORES
from matched_eval import MODES,method
from paper_eval import readgz
from editing_eval import choose,P
from shift_scores import insert,loadshift
from conpara_component import normalize
from conpara_run import check
from conpara_files import REVISION

ROLES=('abstract','introduction','figure')
UNITS={'abstract':0,'introduction':120,'figure':120}
SETS=('cal','test')
LOCK=OUT/'conpara-thresholds.json'
COMMON=('base','phrase','desklib','luca','conpara','preserved')

def inputs(d,part):
    assert part in SETS
    groups=collections.defaultdict(list)
    # Temporal early and later data, plus previously selected paired IDMGSP material.
    for row in readgz('temporal-scores.jsonl.gz'):
        if (row['part']=='early')!=(part=='cal') or row['fitted'] or row['prior']:continue
        arm='intro' if row['part']=='contrast' else row['part']
        kind='transfer' if arm=='intro' else 'temporal'
        for v in row['views']:
            role=v['origin']
            if role not in UNITS or v['size']!=UNITS[role] or not v['complete']:continue
            if role=='abstract' and not 80<=v['n']<=360:continue
            if arm=='intro' and role!='introduction':continue
            values={m:v['values'][method(role,m)] for m in MODES}
            groups[kind].append(dict(group=arm,paper=row['paper'],role=role,hash=v['hash'],n=v['n'],values=values,
                positive=v.get('arm','original')!='original',quantum=v.get('quantum',row['title'])))
    if part=='test':
        panel=json.loads(gzip.decompress(SCORES.read_bytes()))
        for row in panel['results']:
            for c in row['cells']:
                if c['status']!='ok' or c['path']=='app' and c['target']!='abstract':continue
                if c['phrase'] is None or any(c[m]['clipped'] for m in ['desklib','luca']):continue
                values={m:c[m]['margin'] if m in ['desklib','luca'] else c[m] for m in MODES}
                groups['matched-study'].append(dict(group='whole' if c['path']=='app' else 'matched',paper=row['paper'],
                    role=c['target'],hash=c['hash'],n=c['n'],positive=c['origin']=='generated',values=values))
        gen=[r for r in readgz('editing-scores.jsonl.gz') if r['set']=='gen' and r['clean'] and r['complete']]
        insert(gen,loadshift(),'editing',P['normal'])
        human={r['paper']:r for r in gen if r['origin']=='original'}
        for q in ('generated','structure_and_organization','grammar_and_mechanics'):
            other=choose([r for r in gen if r['part']=='generated' and q=='generated' or r.get('operation')==q and r['part']=='edited'])
            for paper in sorted(set(other)&set(human)):
                for i,t in enumerate([human[paper],other[paper]]):
                    groups['editing'].append(dict(group=q,paper=paper,role='abstract',hash=t['hash'],n=t['n'],
                        positive=bool(i),values={m:t[method('abstract',m)] for m in MODES}))
    for folder,rows in groups.items():
        inputs={digest(c['text'].encode()):c['text'] for c in load(d/folder/'windows.jsonl')}
        for r in rows:
            r['text']=inputs[r['hash']]
            yield r

def make(d,part,check=False):
    if part=='test' and not LOCK.is_file():raise ValueError('Freeze comparison thresholds before testing')
    rows=list(inputs(d,part))
    work=d/('conpara-'+part)
    out={}
    seen=set()
    for r in rows:
        slug=(r['paper'],r['group'],r['role'],r['positive'])
        if slug in seen:raise ValueError('Repeated item in same panel')
        seen.add(slug)
        out[r['hash']]=dict(id=r['hash'],text=r['text'])
    panel=list(out.values())
    p=work/'windows.jsonl'
    if check or p.is_file():assert load(p)==panel
    else:
        work.mkdir(exist_ok=True)
        with p.open('x',encoding='utf8') as f:
            for v in panel:print(json.dumps(v,ensure_ascii=True),file=f)
    print('ConPara',part,'views',len(rows),'unique',len(out),collections.Counter((r['group'],r['role']) for r in rows))
    return rows,panel

def screened(d,panel):
    early=load(d/'conpara-cal'/'windows.jsonl')
    payload=json.dumps([[z['text'] for z in group] for group in [early,panel]])
    proc=subprocess.run(['node',str(HERE/'conpara-overlap.cjs')],input=payload.encode(),stdout=subprocess.PIPE,check=True)
    flags=json.loads(proc.stdout)
    assert len(flags)==len(panel)
    return {v['id'] for v,k in zip(panel,flags) if k}
def merge(d,part,compare):
    rows,panel=make(d,part,True)
    excluded=screened(d,panel) if part=='test' else set()
    blocked={r['paper'] for r in rows if r['hash'] in excluded}
    scores={}
    for src,w in zip(panel,load(d/('conpara-'+part)/'conpara.jsonl'),strict=True):
        check(src,w)
        assert w['changed']==(normalize(src['text'])!=' '.join(src['text'].split()))
        scores[w['id']]=w
    for r in rows:
        r['overlap']=r['paper'] in blocked
        text=r.pop('text')
        item=scores[r['hash']]
        r.update(changed=item['changed'],greek=any(0x370<=ord(ch)<=0x3ff for ch in text))
        r['clipped']=[]
        for k,name in [('default','conpara'),('preserved','preserved')]:
            value=item[k]
            r[name]=value['raw']
            if value['clipped']:r['clipped'].append(name)
            r['values'][name]=value['margin']
    result=dict(inputs=len(panel),overlapPapers=sorted(blocked),revision=REVISION,rows=rows)
    path=OUT/('conpara-'+part+'.json.gz')
    if path.exists() or compare:
        if json.loads(gzip.decompress(path.read_bytes()))!=result:raise ValueError('ConPara summary differs')
    else:
        with path.open('xb') as f:f.write(gzip.compress(json.dumps(result,separators=(',',':'),allow_nan=False).encode(),mtime=0))
    print('Overlap',len(blocked),'clipped',sum(bool(r['clipped']) for r in rows),'unique',len(panel))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('part',choices=SETS)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--prepare',action='store_true')
    g.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.prepare:make(a.cache,a.part)
    else:merge(a.cache,a.part,a.check)
