"""Analyze current runtime windows extracted from full JATS or three archived sections."""
import sys,json,hashlib,subprocess,collections,tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
from physics import jats
from measure import OUT,HERE,dump
from transfer import idm,reference
from strict_eval import table

def papers(d,strict_only=False,selected='strict',include_early=False,chosen=None):
    # Exclude physics1 role extracts from the first lookup. Complete
    # physics1 articles already form the second screen.
    if not strict_only:
        for r in reference(d,include_physics=False):
            yield dict(fit=r['set'],text=r['text'])
    folders=[('verified','physics-index.csv'),('strict','strict-index.csv')]
    if strict_only and selected=='temporal':folders=[('temporal','temporal-index.csv')]
    if strict_only and selected=='measurement':folders=[('measurement',HERE/'measurement'/'index.csv')]
    if strict_only and selected=='conditions':folders=[('conditions',HERE/'conditions'/'index.csv')]
    if strict_only and selected=='observations':folders=[('observations',HERE/'observations'/'index.csv')]
    for folder,name in folders:
        if strict_only and folder!=selected:continue
        for row in sorted(table(name),key=lambda x:(x['split'],x['paper'])):
            if row['status']!='ok':continue
            if chosen is not None and row['paper'] not in chosen:continue
            if folder=='temporal' and row['split']!='later' and not include_early:continue
            raw=(d/folder/'xml'/(row['paper']+'.xml')).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==row['sha256']
            doc=ET.fromstring(raw)
            parts=[]
            abstract=' '.join(jats(p) for p in doc.findall('./front/article-meta/abstract//p'))
            if abstract:parts.extend(['## Abstract',abstract])
            def visit(container,depth):
                for child in container:
                    if child.tag=='p':
                        t=jats(child)
                        if t:parts.append(t)
                    if child.tag=='sec':
                        header=jats(child.find('title'))
                        if header.lower() in ('references','reference list','bibliography','acknowledgments','acknowledgements'):continue
                        if child.get('sec-type')=='intro' and not header:header='Introduction'
                        if header:parts.append('#'*min(6,depth)+' '+header)
                        visit(child,depth+1)
            body=doc.find('./body')
            parts.append('## Main text')
            if body is not None:visit(body,2)
            yield dict(paper=row['paper'],part=row['split'],origin='original',text='\n\n'.join(parts))
    if strict_only:return
    bypaper=collections.defaultdict(dict)
    for r in idm(d,{}):
        item=bypaper[r['paper'],r['origin']]
        item[r['section']]=r
    for (paper,origin),rows in sorted(bypaper.items()):
        assert len(rows)==3
        t='\n\n'.join('## '+k.capitalize()+'\n'+rows[k]['text'].strip() for k in ('abstract','introduction','conclusion'))
        yield dict(paper=paper,part='idm',origin=origin,text=t,domain=rows['abstract']['domain'],
                   edited=sorted(k for k in rows if rows[k]['edit']) if origin=='reworded' else [])

def run(d):
    target=d/'papers'
    target.mkdir(exist_ok=True)
    dest=target/'windows.jsonl'
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        # Node's readline also treats literal Unicode paragraph separators
        # as line breaks. Escape them in transit and reconstruct in JSON.parse.
        for r in papers(d):f.write(json.dumps(r,ensure_ascii=True).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node','--max-old-space-size=4896',str(HERE/'papers.cjs')],stdin=f,stdout=out,check=True)
        out.seek(0)
        summaries=[]
        excluded=[]
        ids=set()
        words=collections.Counter()
        with tempfile.TemporaryFile() as stream:
            for line in out:
                r=json.loads(line)
                if 'proof' in r:
                    excluded.append(r['proof'])
                    continue
                if 'summary' in r:
                    summaries.append(r['summary'])
                    continue
                assert r['id'] not in ids
                ids.add(r['id'])
                words[r['part']]+=r['n']
                stream.write(line)
            assert len(summaries)==10540
            stream.seek(0)
            if dest.exists():
                with dest.open('rb') as prev:
                    for a,b in zip(stream,prev,strict=True):assert a==b
            else:
                import shutil
                with dest.open('xb') as handle:shutil.copyfileobj(stream,handle)
    # Screened groups stay in the archive for the unfiltered readout.
    import gzip
    raw=b''.join(json.dumps(x,separators=(',',':')).encode()+b'\n' for x in summaries)
    path=OUT/'paper-views.jsonl.gz'
    if path.exists():assert gzip.decompress(path.read_bytes())==raw
    else:path.write_bytes(gzip.compress(raw,mtime=0))
    meta={'n':len(summaries),'windows':len(ids),'words':dict(words),'groups':{}}
    for tag in words:
        rows=[x for x in summaries if x['part']==tag]
        drops={x['paper'] for x in rows if any(x['overlap'].values())}
        meta['groups'][tag]=dict(views=len(rows),papers=len({x['paper'] for x in rows}),priorMatches=len(drops),
            total=sum(x['n'] for x in rows),compared=sum(x['compared'] for x in rows))
    dump(OUT/'paper-input.json',meta)
    assert set(r['id'] for r in excluded)<=ids
    dump(target/'proof-windows.json',excluded)
    print('Proof windows kept in original benchmark only',len(excluded))
    print(meta,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]))
