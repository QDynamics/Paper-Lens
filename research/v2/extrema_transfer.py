"""Synthetic extrema on numeric shapes from the archived scientific XML.

No claim about the articles or their figures. The axes and English sentences
are fictional, independently keyed by Decimal arithmetic before JS scoring.
"""
from pathlib import Path
import argparse
import csv
from decimal import Decimal
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
R=HERE/'results'
SOURCES=[('physics','verified'),('strict','strict'),('temporal','temporal')]
NUM=re.compile(r'-?\d{1,5}(?:\.\d{1,6})?')
def source_tables(cache):
    seen=set()
    for name,group in SOURCES:
        with (R/(name+'-index.csv')).open(encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                pmc=row['paper']
                if row['status']!='ok' or pmc in seen:continue
                seen.add(pmc)
                raw=(cache/group/'xml'/(pmc+'.xml')).read_bytes()
                if hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError(pmc+' XML changed')
                article=ET.fromstring(raw)
                for idx,tab in enumerate(article.findall('.//body//table-wrap/table')):
                    body=[[''.join(v.itertext()).strip().replace('−','-') for v in tr] for tr in tab.findall('tbody/tr')]
                    if len(body)<4 or len(set(map(len,body)))!=1:continue
                    choices=[]
                    for i,col in enumerate(zip(*body)):
                        if not all(NUM.fullmatch(s) for s in col):continue
                        vals=list(map(Decimal,col))
                        if len(set(vals))==len(vals):choices.append((i,vals))
                    if len(choices)<2:continue
                    (i,x),(j,y)=choices[:2]
                    points=sorted(zip(x,y))
                    yield dict(paper=pmc,index=name,table=idx,columns=[i,j],n=len(points)),points
                    break

def text(v):
    return format(v,'f')
def build(points):
    n=len(points)
    X=lambda i:text(points[i][0])+' μs'
    Y=lambda i:text(points[i][1])+' mV'
    height=lambda i:points[i][1]
    hi=max(range(n),key=height)
    lo=min(range(n),key=height)
    second=sorted(range(n),key=height)[-2]
    head=max(range(3),key=height)
    tail=min(range(n-3,n),key=height)
    def samples(tied=False,error=False):
        return [[float(x),float(height(hi) if tied and i==second else y),
                 float(height(hi)-height(second)) if error and i in [hi,second] else 0]
                for i,(x,y) in enumerate(points)]
    data=dict(figure='5',panel='c',series='detector',xLabel='delay',xUnit='μs',yLabel='voltage',yUnit='mV',points=samples())
    tests=[]
    def add(key,claim,status,anchor=None,links=None,changes=None):
        tests.append(dict(key=key,claim=claim,status=status,anchor=anchor,links=links,data=changes or {}))
    add('highest',f'In Figure 5(c), the maximum voltage is {Y(hi)} at {X(hi)}.','supported',Y(hi),[hi])
    add('lowest',f'The detector voltage is minimal at {X(lo)} in Fig. 5c.','supported',X(lo),[lo])
    add('false-locus',f'In Fig. 5(c), the voltage peaks at {X(second)}.','conflict',X(second),[second,hi])
    add('false-height',f'Figure 5c shows a minimum voltage of {Y(hi)} at {X(lo)}.','conflict',Y(hi),[lo])
    add('head',f'Between {X(0)} and {X(2)}, the voltage in Fig. 5c is highest at {X(head)}.','supported',X(head),[head])
    add('tail',f'The minimum voltage in Fig. 5(c) from {X(n-3)} to {X(n-1)} is {Y(tail)}.','supported',Y(tail),[tail])
    ns=text(points[hi][0]*1000)+' ns'
    add('convert',f'The voltage in Fig. 5c peaks at a delay of {ns}.','supported',ns,[hi])
    absent=text((points[0][0]+points[1][0])/2)
    add('missing',f'At {absent} μs, the voltage in Figure 5c is highest.','insufficient')
    add('tie',f'In Fig. 5c, the voltage is highest at {X(hi)}.','insufficient',changes={'points':samples(tied=True)})
    add('error',f'In Fig. 5c, the voltage reaches its maximum at {X(hi)}.','insufficient',changes={'points':samples(error=True)})
    return dict(data=data,tests=tests)

def make(cache):
    metadata,inputs=[],[]
    for ref,points in source_tables(cache):
        metadata.append(ref)
        q=build(points)
        for item in q['tests']:item['key']=ref['paper']+'/'+item['key']
        inputs.append(q)
    if not inputs:raise ValueError('No eligible public numeric shapes')
    payload=json.dumps(inputs,ensure_ascii=False).encode('utf8')
    run=subprocess.run(['node',str(HERE/'extrema-qa.cjs'),'--stdin'],input=payload,capture_output=True)
    if run.returncode:raise RuntimeError(run.stderr.decode('utf8','replace'))
    return dict(definition='Synthetic claims on numeric table shapes with fictional axes. No article interpretation.',
                sources=metadata,inputsSha256=hashlib.sha256(payload).hexdigest(),**json.loads(run.stdout))

def audit(result):
    sources,rows=result['sources'],result['rows']
    assert len(set(x['paper'] for x in sources))==len(sources)>0
    assert len(set(x['key'] for x in rows))==len(rows)==10*len(sources)
    assert {r['key'].split('/')[0] for r in rows}=={x['paper'] for x in sources}
    for row in rows:
        assert row['pass']==(row['correct'] and row.get('located',True) and row.get('linked',True) and not row['extras'])
        if row['correct']:assert row['expected']==row['actual']
    for field,prop in [('passed','pass'),('statusAndPanel','correct'),('anchor','located'),('pointLinks','linked')]:
        assert result[field]==[sum(r.get(prop,False) for r in rows),sum(prop in r for r in rows)]
    abstain=[r for r in rows if r['expected']=='insufficient']
    assert result['abstention']==[sum(r['correct'] for r in abstain),len(abstain)]
    print('articles',len(sources),{k:result[k] for k in ['passed','statusAndPanel','anchor','pointLinks','abstention']})
    for row in [r for r in rows if not r['pass']][:10]:print(row['key'],row['expected'],row['actual'],row['indices'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    opt=p.add_mutually_exclusive_group(required=True)
    for mode in ('initial','write','check','cached'):opt.add_argument('--'+mode,action='store_true')
    args=p.parse_args()
    file=R/'extrema-transfer.json'
    if args.cached:
        for name in [R/'extrema-transfer-initial.json',file]:audit(json.loads(name.read_text(encoding='utf8')))
    else:
        if not args.cache:p.error('Supply the public XML cache.')
        result=make(args.cache)
        audit(result)
        if args.check:
            if result!=json.loads(file.read_text(encoding='utf8')):raise ValueError('Recalculated extrema changed')
        else:
            if args.initial:file=R/'extrema-transfer-initial.json'
            with file.open('x' if args.initial else 'w',encoding='utf-8',newline='\n') as f:
                json.dump(result,f,ensure_ascii=False,indent=2)
                f.write('\n')
