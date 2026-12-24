"""Prepare raw scientific prose and disjoint targets. Omit all text in the released archive."""
from pathlib import Path
import hashlib,json,gzip,sys,tempfile,subprocess,shutil,collections
from figure_study import papers,known,sha
from papers import papers as jats
from measure import OUT,HERE

def records(d):
    yield from known(d)
    yield from papers(d,quarters=True)
    for r in jats(d,True,'temporal'):
        assert r['part']=='later'
        yield dict(**r,digest=sha(r['text']))

def install(f,path,compress=False):
    f.seek(0)
    if path.exists():
        with (gzip.open if compress else open)(path,'rb') as g:
            for x,y in zip(f,g,strict=True):assert json.loads(x)==json.loads(y),path.name
    elif compress:
        with path.open('xb') as g,gzip.GzipFile(fileobj=g,mode='wb',mtime=0) as z:shutil.copyfileobj(f,z)
    else:
        with path.open('xb') as g:shutil.copyfileobj(f,g)

def prepare(d):
    project=d/'quarters'
    project.mkdir(exist_ok=True)
    f=tempfile.TemporaryFile()
    with f,tempfile.TemporaryFile() as output,tempfile.TemporaryFile() as index,tempfile.TemporaryFile() as entries:
        for r in records(d):f.write(json.dumps(r,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
        print('Ready to align',flush=True)
        f.seek(0)
        subprocess.run(['node','--max-old-space-size=8100',str(HERE/'quarter-input.cjs')],stdin=f,stdout=output,check=True)
        output.seek(0)
        ids=set();papers=set();summary=collections.defaultdict(collections.Counter)
        recent=[]
        for line in output:
            item=json.loads(line)
            if 'id' in item:
                assert item['id'] not in ids
                recent.append((item['id'],sha(item['text'])))
                ids.add(item['id'])
                entries.write(json.dumps(item,separators=(',',':'),ensure_ascii=True).encode()+b'\n')
                continue
            x=item['article'];p=x['part'];s=summary[p]
            assert x['paper'] not in papers and x['aligned']
            papers.add(x['paper'])
            assert len(x['rows'])==(4*x['windows'] if x['windows']>=5 else 0)
            assert recent==[(f"{p}-{x['paper']}-{slot}-{offset}",h) for slot,offset,h in x['inputs']]
            recent=[]
            s.update(articles=1,seen=int(x['seen']),fitted=int(x['fitted']),active=int(bool(x['rows'])),
                     eligible=int(bool(x['rows']) and not x['seen'] and not x['fitted']),inputs=len(x['inputs']),targets=len(x['rows']))
            index.write(json.dumps(x,separators=(',',':')).encode()+b'\n')
        assert not recent and summary['cal']['articles']==768 and summary['test']['articles']==1024 and summary['later']['articles']>=450
        print(len(ids),'inputs',dict(summary),flush=True)
        install(index,OUT/'quarter-index.jsonl.gz',True)
        install(entries,project/'windows.jsonl')

if __name__=='__main__':prepare(Path(sys.argv[1]))
