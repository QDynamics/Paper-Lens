"""External sentence and panel annotations. Only read TSV and XMI data, never import external code."""
import argparse,csv,hashlib,io,json,re,urllib.request,zipfile
from pathlib import Path
from collections import Counter
from timeline_sources import HERE,save,read,dh
ROOT=HERE.parents[1]
BASE=HERE/'navigation'
LEDGER=BASE/'sources.json'
FILES=read(LEDGER)
MAG='https://raw.githubusercontent.com/boschresearch/mulms-az-codi2023/21cc89f5d4a01d363c61fabaec25042e83195090/data/'
FIG='https://raw.githubusercontent.com/jacklxc/FigureSpanDetection/2e3068e2ace0c22d026c6360454f66367b60664b/'
M='mulms_corpus.zip'
def relative(key):return 'structure-ext/'+key
def file(d,k,download=False):
    size,digest=FILES[k];p=Path(d)/relative(k)
    if download and not p.exists():
        with urllib.request.urlopen((MAG if k==M else FIG)+k,timeout=100) as f:data=f.read(size+1)
        assert len(data)==size and hashlib.sha256(data).hexdigest()==digest
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(data)
    assert p.stat().st_size==size and dh(p)==digest
    return p
def figures(d,part):
    for k in FILES:
        if k.startswith('data/'+part+'/'):
            with file(d,k).open(encoding='utf-8-sig',newline='') as f:
                rows=list(csv.DictReader(f,delimiter='\t'))
            assert rows and not any(None in r for r in rows)
            yield Path(k).name.split('_')[0],rows
def corpus(d):
    return zipfile.ZipFile(file(d,M))
def meta(z):
    return list(csv.DictReader(io.StringIO(z.read('mulms_corpus/MuLMS_Corpus_Metadata.csv').decode('utf-8-sig'))))
def check(d,download=False):
    for k in FILES:file(d,k,download)
    with corpus(d) as z:
        docs=meta(z)
        assert len(docs)==len({r['DOI'] for r in docs})==len({r['name'] for r in docs})==50
        for r in docs:
            assert z.getinfo('mulms_corpus/xmi/'+r['name']+'.xmi').file_size<12_000_000
    names=[Path(k).stem.split('_')[0] for k in FILES if k!=M]
    assert len(names)==len(set(names))==20
    print('FigureSpanDetection',len(names),'MuLMS-AZ',len(docs),'ledger',dh(LEDGER))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['check','download'])
    p.add_argument('cache',type=Path)
    args=p.parse_args()
    check(args.cache,args.action=='download')
