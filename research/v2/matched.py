"""Lock a matched set of public physics figures without showing target text or scores."""
import argparse
import collections
import csv
import hashlib
import http.client
import json
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.parse
import xml.etree.ElementTree as ET

from measure import OUT,HERE,dump
from physics import jats,extract,digest
from mirror import HOST,read_file
from strict_eval import table
from temporal_eval import known

SLATE=OUT/'matched-selection.json'
SOURCE=OUT/'matched-media.json'
HREF='{http://www.w3.org/1999/xlink}href'
def fingerprint(x):
    return digest(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
def save(p,data,check):
    if p.exists() or check:
        if json.loads(p.read_bytes())!=data:raise ValueError('Matched study output differs '+p.name)
    else:dump(p,data)
def earlier(d):
    yield from known(d)
    for group,base in [('verified','physics'),('strict','strict'),('temporal','temporal')]:
        for rec in table(base+'-index.csv'):
            if rec['status']!='ok':continue
            raw=(d/group/'xml'/(rec['paper']+'.xml')).read_bytes()
            assert digest(raw)==rec['sha256']
            xml=ET.fromstring(raw)
            body=xml.findall('./front/article-meta/abstract//p')+xml.findall('./body//p')
            yield dict(reference='historical',text=' '.join(map(jats,body)))
    # Include prior scored public windows in addition to the founding control
    # materials, including overlapping inputs and archived transformations.
    for sub in ('.','extra','challenge','transfer','contexts','context-check','captions','editing','authors',
                'papers','mixed','figure-study','quarters'):
        seen=set()
        with (d/sub/'windows.jsonl').open('rb') as f:
            for raw in f:
                z=json.loads(raw)
                content=z['text'];token=digest(content.encode())
                if token in seen:continue
                seen.add(token)
                yield dict(reference='historical',text=content)

def sample(d,item,group='matched'):
    folder=d/group
    key=item['paper']
    body=folder/'xml'/(key+'.xml')
    raw=body.read_bytes()
    assert digest(raw)==item['sha256']
    doc=ET.fromstring(raw)
    parts,status=extract(body)
    assert status=='ok'
    info=json.loads((folder/'meta'/(key+'.json')).read_bytes())
    assert info['license_code']=='CC BY' and not info['is_retracted'] and info['pmcid']==key and int(info['version'])==1
    lookup={}
    for url in info.get('media_urls') or []:
        uri=urllib.parse.urlparse(url)
        if uri.scheme!='s3' or uri.netloc!='pmc-oa-opendata':continue
        name=uri.path.split('/')[-1]
        if not re.fullmatch(r'[a-zA-Z0-9._-]+\.(?:jpe?g|png)',name,re.I):continue
        if uri.path!='/'+key+'.1/'+name:continue
        lookup[name]=uri.path[1:]
    art={}
    for f in doc.findall('./body//fig'):
        label=jats(f.find('label'))
        cap=' '.join(jats(p) for p in f.findall('caption//p'))
        if not cap or not f.get('id'):continue
        links={g.get(HREF) for g in f.findall('.//graphic') if g.get(HREF) in lookup}
        if len(links)!=1:continue
        title=jats(f.find('caption/title'))
        art[f.get('id')]=dict(label=label,caption=(title+' '+cap).strip(),media=lookup[links.pop()])
    title=jats(doc.find('./front/article-meta/title-group/article-title'))
    choices=[]
    notes=[]
    for sec in doc.findall('./body//sec'):
        heading=jats(sec.find('title'))
        if re.search('intro|background|references|acknowledg',heading,re.I) or sec.get('sec-type') in ['intro','introduction']:continue
        conclusion=bool(re.search('conclu|discussion|summary|outlook',heading,re.I))
        for p in sec.findall('./p'):
            txt=jats(p)
            if txt in parts.get('introduction','') or txt in parts.get('abstract',''):continue
            refs={r.get('rid') for r in p.findall('.//xref[@ref-type="fig"]')}
            if len(txt.split())>=50:notes.append((conclusion,txt))
            if len(refs)!=1:continue
            ref=next(iter(refs))
            if ref not in art:continue
            if len(txt.split())<95:continue
            fig=art[ref]
            num=re.search(r'\d+',fig['label'])
            cite=re.search(r'\b(?:fig(?:ure)?)\.?\s*(\d+)',txt,re.I)
            if not num or not cite or int(cite[1])!=int(num[0]):continue
            choices.append(dict(text=txt,ref=ref,**fig))
    return dict(paper=key,doi=item['doi'],title=title,abstract=parts.get('abstract',''),
                introduction=parts.get('introduction',''),figures=choices,notes=notes)
def sources(d):
    return {r['paper']:sample(d,r) for r in table('matched-index.csv') if r['status']=='ok'}
def expose(r,idx):
    fig=r['figures'][idx]
    other=[(c,t) for c,t in r['notes'] if t!=fig['text'] and len(t)>100]
    other.sort(key=lambda a:(not a[0],-min(1100,len(a[1]))))
    note=other[0][1][:1700] if other else ''
    return dict(paper=r['paper'],doi=r['doi'],title=r['title'],note=note,figure=fig['label'],
                ref=fig['ref'],caption=fig['caption'],media=fig['media'])
def lock(d,check):
    articles=sources(d)
    with tempfile.TemporaryFile() as f:
        def send(r):f.write(json.dumps(r,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
        for r in articles.values():send(dict(paper=r['paper'],abstract=r['abstract'],introduction=r['introduction'],
                                              figures=[x['text'] for x in r['figures']]))
        n=0
        for r in earlier(d):
            send(r);n+=1
        print('Candidates',len(articles),'reference texts',n,flush=True)
        f.seek(0)
        run=subprocess.run(['node','--max-old-space-size=4000',str(HERE/'matched-select.cjs')],stdin=f,stdout=subprocess.PIPE,check=True)
        rows=json.loads(run.stdout)
    assert [x['paper'] for x in rows]==list(articles)
    reserved=[]
    for x in rows:
        if x['status']!='ok':continue
        r=articles[x['paper']]
        v=expose(r,x['idx'])
        if not v['note']:x['status']='insufficient sources';continue
        if len(reserved)>=40:continue
        reserved.append(x['paper'])
        x['promptSha256']=fingerprint(v)
        x['targetSha256']=fingerprint([r['abstract'],r['introduction'],r['figures'][x['idx']]['text']])
        x['media']=v['media'];x['doi']=v['doi'];x['figure']=v['figure']
    print('Reserved',len(reserved),collections.Counter(x['status'] for x in rows),flush=True)
    save(SLATE,dict(candidates=len(articles),references=n,selection=rows,reserved=reserved),check)
    return reserved
def packages(d):
    registry=json.loads(SLATE.read_bytes())
    rows={r['paper']:r for r in table('matched-index.csv')}
    for x in registry['selection']:
        key=x['paper']
        if key not in registry['reserved']:continue
        s=sample(d,rows[key])
        material=expose(s,x['idx'])
        targets=dict(abstract=s['abstract'],introduction=s['introduction'],figure=s['figures'][x['idx']]['text'])
        assert fingerprint(material)==x['promptSha256'] and fingerprint(list(targets.values()))==x['targetSha256']
        yield material,targets
def fetch_media(d,check):
    folder=d/'matched'/'cards'
    folder.mkdir(parents=True,exist_ok=True)
    log=[]
    existing=json.loads(SOURCE.read_bytes()) if SOURCE.is_file() else None
    for i,(card,_) in enumerate(packages(d)):
        key=card['paper'];file=card['media']
        if not re.fullmatch(re.escape(key)+r'\.1/[a-zA-Z0-9._-]+\.(?:jpe?g|png)',file,re.I):raise ValueError('Unrecognized figure path')
        name=key+Path(file).suffix.lower()
        item=dict(paper=key,name=name,url=HOST+file)
        if existing and existing[i]['status']!='ok':
            log.append(existing[i]);continue
        try:
            data=read_file(HOST+file,folder/name)
            if not data.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')):raise ValueError('Invalid image type')
            item.update(status='ok',sha256=digest(data),size=len(data))
        except (OSError,http.client.HTTPException,ValueError) as error:
            item.update(status=type(error).__name__+' '+str(getattr(error,'code','')))
        save(folder/(key+'.json'),card,False)
        log.append(item)
        print(i+1,key,item['status'],flush=True)
    save(SOURCE,log,check)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--select',action='store_true')
    p.add_argument('--media',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if not (a.select or a.media):p.error('Choose --select and/or --media')
    if a.select:lock(a.cache,a.check)
    if a.media:fetch_media(a.cache,a.check)
