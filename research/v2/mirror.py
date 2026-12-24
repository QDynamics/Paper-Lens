"""Verify each selected paper against the NLM Open Data version-one metadata."""
import csv
import collections
from concurrent.futures import ThreadPoolExecutor
import json
import os
import http.client
from pathlib import Path
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

from physics import HERE,prepare

HOST='https://pmc-oa-opendata.s3.amazonaws.com/'
def read_file(url,dest):
    if dest.exists():
        return dest.read_bytes()
    if os.environ.get('PAPER_LENS_OFFLINE')=='1':
        raise FileNotFoundError('Missing cached public document '+dest.name)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=30) as r:
                b=r.read(15_000_001)
                if len(b)>15_000_000:raise ValueError('Oversized XML')
                dest.write_bytes(b)
                return b
        except (OSError,http.client.HTTPException) as err:
            if attempt==2 or getattr(err,'code',None) in (400,401,403,404):raise
            time.sleep(2**attempt)
def collect(root,folder='verified',name='physics-index.csv',filter_doc=None):
    frozen=HERE/'results'/name
    if frozen.is_file():
        with frozen.open(encoding='utf8') as f:
            docs=list(csv.DictReader(f))
    else:
        source=root/('physics' if folder=='verified' else folder)/'index.json'
        docs=json.loads(source.read_text(encoding='utf8'))
    project=root/folder
    (project/'xml').mkdir(exist_ok=True,parents=True)
    (project/'meta').mkdir(exist_ok=True)
    def retrieve(d):
        key=d['paper']
        assert re.fullmatch(r'PMC\d+',key)
        # The released cohort fixes every exclusion. Do not replace a PDF,
        # license, missing record, or retraction with a later candidate.
        if frozen.is_file() and d.get('status') not in ('ok','available'):
            return d['status']
        base=key+'.1/'+key+'.1'
        try:
            info=json.loads(read_file(HOST+base+'.json',project/'meta'/(key+'.json')))
            if info['pmcid']!=key or int(info['version'])!=1:return 'version mismatch'
            if d.get('doi') and d['doi'].lower()!=(info.get('doi') or '').lower():return 'doi mismatch'
            if info['license_code']!='CC BY' or not info['is_pmc_openaccess']:return 'license mismatch'
            if info['is_retracted']:return 'retracted'
            if info['is_historical_ocr']:return 'historical OCR'
            if not info.get('xml_url','').startswith('s3://pmc-oa-opendata/'+base+'.xml'):return 'no XML'
            data=read_file(HOST+base+'.xml',project/'xml'/(key+'.xml'))
            doc=ET.fromstring(data)
            if doc.tag!='article':return 'format'
            if filter_doc and not filter_doc(doc):return 'topic unmatched'
            return 'available'
        except (OSError,http.client.HTTPException,ValueError,ET.ParseError,KeyError) as e:
            return type(e).__name__+' '+str(getattr(e,'code',''))
    outcomes=collections.Counter()
    # Public buckets serve static objects. The worker count bounds concurrent reads.
    with ThreadPoolExecutor(max_workers=5) as ex:
        for i,(d,status) in enumerate(zip(docs,ex.map(retrieve,docs),strict=True),1):
            if d.get('status')=='ok' and status!='available':raise RuntimeError('Frozen source unavailable '+d['paper'])
            d['status']=status
            outcomes[status]+=1
            if i%40==0 or i in (1,len(docs)):print('Metadata',i,outcomes,flush=True)
    (project/'index.json').write_text(json.dumps(docs,indent=2)+'\n',encoding='utf8')
    prepare(project,name)

if __name__=='__main__':
    collect(Path(sys.argv[1]))
