"""Evaluate archived, matched figure descriptions without prompting any generator."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
import re
import subprocess
import sys
from zipfile import ZipFile
import numpy as np
from measure import HERE,OUT,dump,rate,bootstrap,thresholds,load
from validation import join
from transfer import reference
from expand import key,verify

SOURCES={
 'scicap-generation.json':'81f08998fc9c0bd9dcde9f27e57d2d5508794fe3b5ad9abdd8ae437142587fd0',
 'CHOCOLATE.json':'d769460b93f774cad6624d223365f80dffda68c8e988a86a772cc366a66b9858',
 'vistext-tables.zip':'ffa5fddffb35cae4852b2fdeb09b40d9384bb98b868746cc7004052983e7a238'}
ALT='Pegasus-Paragraph+OCR-Better'

def items(d):
    for name,sha in SOURCES.items():verify(d/name,sha)
    r=json.loads((d/'scicap-generation.json').read_bytes())
    assert len(r)==10763
    papers={}
    for x in sorted(r,key=lambda x:x['figure-ID']):
        p=re.split(r'v\d+-',x['figure-ID'])[0]
        assert re.fullmatch(r'\d{4}\.\d{4,5}',p)
        papers.setdefault(p,x)
    for name,x in sorted(papers.items()):
        part='cal' if key('caption:'+name)[0]<'8' else 'test'
        for src,text in [('original',x['caption']),('generated',x[ALT])]:
            yield dict(paper=key('scicap:'+name),set='scicap',part=part,section='caption',origin=src,
                item=key(x['figure-ID']),model=ALT if src!='original' else None,text=text)
    with ZipFile(d/'vistext-tables.zip') as z:captions=json.loads(z.read('L2L3_captions.json'))
    h={}
    for x in captions:h.setdefault(str(x['img_id']),x['caption_L2L3'])
    allrows=json.loads((d/'CHOCOLATE.json').read_bytes())
    machine={}
    for x in sorted(allrows,key=lambda x:key(x['_id'])):
        if x['dataset']!='vistext':continue
        p=re.search(r'vistext_(\d+)\.png$',x['image_path'])[1]
        assert p in h
        machine.setdefault(p,x)
    assert len(machine)==415
    for name,x in sorted(machine.items()):
        for src,text in [('original',h[name]),('generated',' '.join(x['sentences']))]:
            yield dict(paper=key('vistext:'+name),set='vistext',part='test',section='caption',origin=src,
               item=key(x['_id']),model=x['model'] if src!='original' else None,text=text,
               annotatedErrors=sorted({e for line in x['labels'] for e in line}) if src=='generated' else None)

def prepare(d):
    samples=list(items(d))
    known=list(reference(d))
    # Complete original caption text only for the second screen. The first
    # run screens all samples against previous work. The second adds caption calibration data.
    def read(refs,rows):
        raw=b'\n'.join(json.dumps(x).encode() for x in [*refs,*rows])
        r=subprocess.run(['node','--max-old-space-size=4400',str(HERE/'transfer.cjs')],input=raw,stdout=subprocess.PIPE,check=True)
        return [json.loads(l) for l in r.stdout.splitlines()]
    output=read(known,samples)
    cal=[dict(set='ref',text=x['text']) for x in samples if x['part']=='cal' and x['origin']=='original']
    more=read(cal,[x for x in samples if x['part']=='test'])
    seen=defaultdict(set)
    for r in samples:
        if r['origin']=='original':seen[' '.join(r['text'].lower().split())].add(r['paper'])
    duplicates={p for ids in seen.values() if len(ids)>1 for p in ids}
    excluded=duplicates|{r['paper'] for r in output+more if r['overlap']}
    totals=Counter(x['set']+'-'+x['part'] for x in samples if x['origin']=='original')
    skip=Counter(x['set']+'-'+x['part']+'-'+x['origin']+'-'+str(x['size']) for x in output if x.get('skip'))
    all_=[r for r in output if 'skip' not in r]
    assert len({r['id'] for r in all_})==len(all_)
    for r in all_:r['clean']=r['paper'] not in excluded
    stamp=dict(candidates=dict(totals),windows=len(all_),skipped=dict(skip),duplicate=len(duplicates),
        previousOverlap=len({r['paper'] for r in output if r['overlap']}),calibrationOverlap=len({r['paper'] for r in more if r['overlap']}),
        excluded=sorted(excluded))
    dest=d/'captions'/'windows.jsonl'
    dest.parent.mkdir(exist_ok=True)
    payload=b''.join(json.dumps(x,ensure_ascii=False).encode()+b'\n' for x in all_)
    if dest.exists() and dest.read_bytes()!=payload:raise ValueError('Frozen inputs differ')
    dest.write_bytes(payload)
    dump(OUT/'captions-input.json',stamp)
    print(totals,len(all_),'rows',len(excluded),'excluded groups',flush=True)

def summarize(rows,clean,totals):
    out={}
    for n in (30,60):
        scores=[x for x in rows if x['size']==n and x['complete'] and (x['clean'] or not clean)]
        cal=[r for r in scores if r['part']=='cal' and r['origin']=='original']
        methods=['rank','desklib','luca']+(['contrast'] if n==60 else [])
        refs=thresholds(cal,methods) if len(cal)>=100 else {}
        result=out[str(n)]=dict(cal=len(cal),tests={})
        for source in ['scicap','vistext']:
            test=[r for r in scores if r['part']=='test' and r['set']==source]
            h,g=({x['paper']:x for x in test if x['origin']==s} for s in ('original','generated'))
            ids=sorted(h.keys()&g.keys())
            base=totals[source+'-test']
            rec=result['tests'][source]=dict(available=base,h=len(h),g=len(g),paired=len(ids),skipped=base-len(ids),
                models=dict(Counter(g[i]['model'] for i in ids)),methods={})
            if not ids:continue
            for m in methods:
                a,b=[np.array([t[p][m] for p in ids]) for t in (h,g)]
                sub=rec['methods'][m]=dict(auc=bootstrap(a,b,True))
                if m not in refs:continue
                for p in ('p05','p01'):
                    t=refs[m][p]
                    sub[p]=dict(t=t,fpr=rate(int((a>t).sum()),len(a)),tpr=rate(int((b>t).sum()),len(b)),
                                perK=1000*int((a>t).sum())/(n*len(a)))
            print('clean' if clean else 'all',source,n,'cal',len(cal),'pairs',len(ids),'of',base,' | '.join(
                m+' %.3f %.1f/%.1f'%(x['auc'][0],x['p05']['fpr'][2]*100,x['p05']['tpr'][2]*100)
                for m,x in rec['methods'].items() if 'p05' in x))
    return out

def report(folder):
    cached=folder=='--cached'
    archive=OUT/'caption-scores.jsonl.gz'
    if cached:
        with gzip.open(archive,'rt',encoding='utf8') as f:rows=[json.loads(l) for l in f]
    else:
        rows=join(Path(folder)/'captions')
        archive.write_bytes(gzip.compress(b''.join(json.dumps(r,separators=(',',':')).encode()+b'\n' for r in rows),mtime=0))
    meta=json.loads((OUT/'captions-input.json').read_bytes())
    assert meta['windows']==len(rows)
    result=dict(clipped=sum(not x['complete'] for x in rows),
        all=summarize(rows,False,meta['candidates']),screened=summarize(rows,True,meta['candidates']))
    path=OUT/'captions.json'
    if cached:assert json.loads(path.read_bytes())==result
    else:dump(path,result)
if __name__=='__main__':
    if '--prepare' in sys.argv:prepare(Path(sys.argv[1]))
    else:report(sys.argv[1])
