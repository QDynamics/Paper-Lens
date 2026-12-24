"""Collect an independent, document-identified physics panel. No code or network models."""
import argparse
import collections
import csv
import hashlib
import http.client
import json
import re
from pathlib import Path
import subprocess
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import threading

HERE=Path(__file__).resolve().parent
QUERY='(TITLE:"quantum sensor" OR TITLE:"quantum sensing" OR TITLE:"quantum information" OR TITLE:"quantum control" OR TITLE:"spin qubit" OR TITLE:"quantum metrology" OR TITLE:"spin coherence" OR TITLE:"quantum entanglement" OR TITLE:"quantum simulation" OR TITLE:"quantum state" OR TITLE:"quantum noise" OR TITLE:"single photon" OR TITLE:"quantum memory" OR TITLE:"quantum optics" OR TITLE:"quantum interferometry" OR TITLE:"quantum measurement" OR TITLE:"superconducting qubits" OR TITLE:"quantum gate") AND FIRST_PDATE:[2012-01-01 TO 2021-12-31] AND OPEN_ACCESS:Y AND IN_EPMC:Y AND HAS_FT:Y AND LANG:eng AND LICENSE:"cc by"'
PREFIX='https://www.ebi.ac.uk/europepmc/webservices/rest/'
LOCK=threading.Lock()
LAST=0.0

def digest(data):
    return hashlib.sha256(data).hexdigest()

def get(suffix):
    global LAST
    request=urllib.request.Request(PREFIX+suffix,headers={'User-Agent':'Paper-Lens-Scientific-Review/2.0 (+https://github.com/QDynamics/Paper-Lens)'})
    for i in range(4):
        try:
            with LOCK:
                time.sleep(max(0,LAST+0.65-time.monotonic()))
                LAST=time.monotonic()
            with urllib.request.urlopen(request,timeout=40) as r:
                data=r.read(15_000_001)
                if len(data)>15_000_000:
                    raise ValueError('Response exceeds the local limit')
                return data
        except (OSError,http.client.HTTPException) as err:
            if getattr(err,'code',None) in (400,401,403,404):raise
            if i==3:raise
            time.sleep(max(float(getattr(err,'headers',{}).get('Retry-After',0)) if getattr(err,'headers',None) else 0,3**i))

def fetch(folder):
    cache=folder/'xml'
    cache.mkdir(parents=True,exist_ok=True)
    local=folder/'index.json'
    stored=HERE/'results/physics-papers.csv'
    if not local.exists():
        if stored.exists():
            with stored.open(encoding='utf8') as f:
                index=list(csv.DictReader(f))
        else:
            query=urllib.parse.urlencode(dict(query=QUERY,format='json',pageSize=1000,resultType='core'))
            raw=json.loads(get('search?'+query))
            candidates=raw['resultList']['result']
            assert len(candidates)==raw['hitCount']
            index=[]
            for r in candidates:
                if r.get('license')!='cc by' or not re.fullmatch('PMC[0-9]+',r.get('pmcid','')):continue
                k=r['pmcid']
                index.append(dict(paper=k,doi=r.get('doi',''),year=r.get('pubYear',''),
                                  license='CC BY',split='physics1' if int(digest(('roles:'+k).encode()),16)%5<2 else 'physics2'))
        assert len(set(r['paper'] for r in index))==len(index)
        local.write_text(json.dumps(index,indent=2)+'\n',encoding='utf8')
    index=json.loads(local.read_text(encoding='utf8'))
    def task(item):
        k=item['paper']
        assert re.fullmatch(r'PMC\d+',k)
        dest=cache/(k+'.xml')
        try:
            data=dest.read_bytes() if dest.exists() else get(k+'/fullTextXML')
            if ET.fromstring(data).tag!='article':return k,'format'
            if not dest.exists():dest.write_bytes(data)
            return k,'ok'
        except (OSError,http.client.HTTPException,ValueError,ET.ParseError) as e:
            return k,type(e).__name__+' '+str(getattr(e,'code',''))
    counts=collections.Counter()
    print('Selected',len(index),'published titles',flush=True)
    with ThreadPoolExecutor(max_workers=3) as ex:
        for n,(k,status) in enumerate(ex.map(task,index),1):
            counts[status]+=1
            if n==1 or n%50==0 or n==len(index):
                print('JATS',n,counts,flush=True)
            if n==12 and not counts['ok']:raise RuntimeError('No public XML response')
    return counts

def jats(node):
    if node is None:return ''
    # Preserve prose and visible numeric labels. Omit nested art, math,
    # citations, footnotes and tables in the language view.
    value=node.text or ''
    for child in node:
        if child.tag not in ('fig','fig-group','table-wrap','inline-formula','disp-formula','fn','supplementary-material','graphic','tex-math') and not (child.tag=='xref' and child.get('ref-type')=='bibr'):
            value+=jats(child)
        value+=child.tail or ''
    return re.sub(r'\s+',' ',value).strip() if node.tag in ['p','title','label'] else value

def extract(path):
    doc=ET.fromstring(path.read_bytes())
    body=doc.find('body')
    if body is None:return {},'missing body'
    blocks={}
    abstract=' '.join(jats(p) for p in doc.findall('./front/article-meta/abstract//p'))
    if abstract:blocks['abstract']=abstract
    for sec in body.findall('.//sec'):
        title=jats(sec.find('title'))
        kind=sec.get('sec-type','')
        if re.fullmatch(r'(?:\d+\.?\s*)?(?:introduction|background|introduction and background)',title,re.I) or kind in ['intro','introduction']:
            paragraphs=[jats(p) for p in sec.findall('./p')]
            if paragraphs:blocks['introduction']='\n\n'.join(paragraphs);break
    for sec in body.findall('.//sec'):
        if re.search('intro|background|references|acknowledg',jats(sec.find('title')),re.I):continue
        for p in sec.findall('./p'):
            if p.find('.//xref[@ref-type="fig"]') is None:continue
            text=jats(p)
            if len(text.split())>=60:
                blocks['figure']=text
                break
        if 'figure' in blocks:break
    for fig in body.findall('.//fig'):
        cap=' '.join(jats(p) for p in fig.findall('./caption//p'))
        if len(cap.split())>=30:
            blocks['caption']=cap;break
    return blocks,'ok'

def prepare(folder, index_name='physics-papers.csv'):
    docs=json.loads((folder/'index.json').read_text(encoding='utf8'))
    assertions=[]
    rows=[]
    for d in docs:
        f=folder/'xml'/(d['paper']+'.xml')
        if not f.exists() or d.get('status') not in (None,'ok','available'):
            d['status']=d.get('status') or 'missing'
            continue
        actual=digest(f.read_bytes())
        if d.get('sha256') and d['sha256']!=actual:assertions.append(d['paper'])
        d['sha256']=actual
        blocks,d['status']=extract(f)
        for tag,source in blocks.items():
            rows.append(dict(set='physics',id=d['paper']+'-'+tag,paper=d['paper'],part=d['split'],origin=tag,text=source))
    if assertions:raise RuntimeError('JATS revisions differ from the frozen version. Review before comparing. '+str(len(assertions)))
    print('Bodies',collections.Counter(d['status'] for d in docs),'extracted',collections.Counter(r['origin'] for r in rows),flush=True)
    result=subprocess.run(['node',str(HERE/'roles.cjs')],input=''.join(json.dumps(x)+'\n' for x in rows).encode(),stdout=subprocess.PIPE,check=True)
    dest=folder/'windows.jsonl'
    if dest.exists() and dest.read_bytes()!=result.stdout:raise FileExistsError('Use a new result directory for changed preprocessing')
    dest.write_bytes(result.stdout)
    out=HERE/'results'/index_name
    if not out.exists():
        with out.open('w',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=['paper','doi','year','license','split','status','sha256'])
            w.writeheader()
            w.writerows(docs)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('--download',action='store_true')
    args=p.parse_args()
    if args.download:fetch(args.folder)
    prepare(args.folder)
