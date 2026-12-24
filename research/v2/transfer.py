"""Read fixed public test documents in memory. Never extract archive paths or run dataset scripts."""
from pathlib import Path
import collections
import csv
import io
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile
import duckdb
from expand import key, verify
from measure import HERE, OUT, load, dump

def readcsv(folder,name,digest,member):
    path=folder/name
    verify(path,digest)
    # Some member names include parent paths. Read the selected table as
    # bytes directly from the hashed archive, with no writes to the filesystem.
    with ZipFile(path) as z:
        row,=[f for f in z.infolist() if f.filename.split('/')[-1]==member]
        assert row.file_size<50000000
        with z.open(row) as f:
            return list(csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')))

def idm(folder,log):
    test=readcsv(folder,'classifier_input.zip','0e213d9ad6d7a05e919e99ae8180882bed8b8cbc92812ac1f171296a1d8bf3ff','test.csv')
    cc=readcsv(folder,'test-cc.zip','d858268b35a056239d508587b9900758475d55d5b3ef92418b95ba5e2bd70f2f','test.csv')
    real={x['id']:x for x in test if x['src']=='real'}
    changed={x['id']:x for x in cc}
    generated={x['id']:x for x in test if x['src']=='chatgpt'}
    assert len(test)==8000 and len(real)==len(changed)==4000 and real.keys()==changed.keys()
    assert len(generated)==1000 and not set(real)&set(generated)
    ctr=collections.Counter()
    for records,origin in [(real,'original'),(changed,'reworded'),(generated,'generated')]:
        for ident,r in records.items():
            mode=changed[ident]['paraphrased_sections'] if ident in changed else 'independent'
            p='arx-'+key(ident)
            for section in ('introduction','abstract','conclusion'):
                edit=section in mode
                if origin=='reworded':
                    ctr[section+(' edited' if edit else ' control')+(' identical' if r[section].strip()==real[ident][section].strip() else ' different')]+=1
                yield dict(set='idm',paper=p,origin=origin,section=section,edit=edit,part=mode,
                        domain='quant-ph' if 'quant-ph' in r['categories'] else 'other',text=r[section])
    log['idm']=dict(groups=5000,paraphraseCheck=dict(ctr))

def aig(folder,log):
    with ZipFile(folder/'AIGTxt-public.zip') as z:
        item,=[x for x in z.infolist() if x.filename.endswith('/AIGTxt.xlsx')]
        assert item.file_size==3688743
        blob=z.read(item)
    import hashlib
    assert hashlib.sha256(blob).hexdigest()=='d641f919ea243dab9b519c0a56f12d2d3f148eac8cf45296178e3326f9a36f9b'
    ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    with ZipFile(io.BytesIO(blob)) as z:
        words=[''.join(c.itertext()) for c in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        table=ET.fromstring(z.read('xl/worksheets/sheet1.xml')).find(ns+'sheetData')
        rows=[{c.get('r')[0]:words[int(c.findtext(ns+'v'))] for c in r if c.get('t')=='s'} for r in table[1:]]
    rows=[r for r in rows if r]
    assert len(rows)==3607
    log['aig']=dict(groups=len(rows),uniqueOriginals=len({r['A'] for r in rows}),domains=dict(collections.Counter(r['D'] for r in rows)))
    known=set()
    for i,r in enumerate(rows):
        duplicate=r['A'] in known
        known.add(r['A'])
        for col,arm in zip('ABC',('original','reworded','mixed')):
            yield dict(set='aig',paper='aig-'+str(i+2),origin=arm,section='introduction',duplicate=duplicate,
                        domain=r['D'],edit=True,part='parallel',text=r[col])

def anaf(folder,log):
    verify(folder/'Summary-2000.json','4c15c0943f0b45c1763f529e905e5f83419f3babad7bd90a251e2e814b810bb9')
    articles={}
    manifest=[]
    docs=json.loads((folder/'Summary-2000.json').read_text(encoding='utf8'))
    for k,r in docs.items():
        target=r.get(r['target_figure'],r['target_figure'])
        article=re.match(r'(\d{4}\.\d{4,5})v\d+',target)[1]
        assert r['figure1'].startswith(article+'v')
        ident='arx-'+key(article)
        manifest.append([k,ident,ident not in articles])
        articles.setdefault(ident,r['summary'])
    assert len(articles)==648
    log['ana']=dict(figures=len(docs),groups=len(articles))
    dump(folder/'transfer/anafig-groups.json',manifest)
    for ident,t in articles.items():
        yield dict(set='ana',paper=ident,origin='expert',section='figure',edit=False,part='summary',domain='mixed',text=t)

def reference(folder,include_physics=True):
    ids=set(json.loads((folder/'development.json').read_text(encoding='utf8'))['ids'])
    db=duckdb.connect(config={'threads':3,'memory_limit':'1600MB'})
    db.execute('SET enable_progress_bar=false')
    for source in ['arxiv','gpt-3.5-turbo','gemini-2.0-flash']:
        q='SELECT sha256(text), text FROM read_parquet(?) WHERE source=? ORDER BY 1 LIMIT 6600 OFFSET 4500'
        for h,t in db.execute(q,[str(folder/'academic_text.parquet'),source]).fetchall():
            if h[:16] in ids:
                yield dict(set='dev',text=t)
                ids.remove(h[:16])
    assert not ids
    for base in ([folder,folder/'verified'] if include_physics else [folder]):
        for r in load(base/'windows.jsonl'):
            if r['part'] in ['cal','physics1'] and r['origin'] not in ['gpt-3.5-0301','gpt-3.5-turbo','gemini-2.0-flash']:
                yield dict(set='ref',text=r['text'])

def run(folder):
    directory=folder/'transfer'
    directory.mkdir(exist_ok=True)
    details={}
    data=list(reference(folder))+list(idm(folder,details))+list(aig(folder,details))+list(anaf(folder,details))
    # Node readline also treats Unicode paragraph separators as new lines.
    payload=b'\n'.join(json.dumps(r,ensure_ascii=True).encode() for r in data)
    print('Prepared',len(data),'sections and references',flush=True)
    results=subprocess.run(['node','--max-old-space-size=4608',str(HERE/'transfer.cjs')],input=payload,stdout=subprocess.PIPE,check=True)
    rows=[json.loads(s) for s in results.stdout.splitlines()]
    excluded={(r['set'],r['paper']) for r in rows if r['overlap'] or r.get('duplicate')}
    details['overlap']=dict(collections.Counter(k for k,p in excluded))
    details['skipped']=dict(collections.Counter(x['set']+'-'+x['section']+'-'+str(x['size']) for x in rows if 'skip' in x))
    details['groupsExcluded']=[list(x) for x in sorted(excluded)]
    details['totalExcerpts']=len(rows)
    rows=[r for r in rows if 'skip' not in r]
    for r in rows:r['clean']=(r['set'],r['paper']) not in excluded
    assert len(set((x['set'],x['id']) for x in rows))==len(rows)
    output=b''.join(json.dumps(r,ensure_ascii=False).encode()+b'\n' for r in rows)
    dest=directory/'windows.jsonl'
    if dest.exists() and dest.read_bytes()!=output:raise ValueError('Changed material. Use a clean folder.')
    dest.write_bytes(output)
    dump(OUT/'transfer-input.json',details)
    print('Ready',len(rows),details['overlap'],flush=True)

if __name__=='__main__':run(Path(sys.argv[1]))
