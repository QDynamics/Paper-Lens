"""Keep raw scores in the same order as the checked quarter context index."""
from pathlib import Path
import json,gzip,subprocess,tempfile,sys,math,hashlib
from measure import OUT,HERE
from quarters import install
from paper_eval import readgz
from mixed import sha

def lines(f):
    for row in f:yield json.loads(row)

def inputs():
    for entry in readgz('quarter-index.jsonl.gz'):
        for slot,offset,digest in entry['inputs']:
            yield (entry['part']+'-'+str(entry['paper'])+'-'+str(slot)+'-'+str(offset),digest)

def run(folder,metric):
    directory=folder/'quarters'
    with tempfile.TemporaryFile() as stream,tempfile.TemporaryFile() as ledger:
        if metric=='edits':
            with (directory/'windows.jsonl').open('rb') as f:
                subprocess.run(['node',str(HERE/'quarter-portable.cjs')],stdin=f,stdout=stream,check=True)
            stream.seek(0)
            rows=((k,h,x,False) for k,h,x in lines(stream))
        else:
            with (directory/'desklib.jsonl').open('rb') as f:
                for r in lines(f):
                    assert [r['margin']]==r['raw']
                    stream.write(json.dumps((r['id'],r['hash'],r['margin'],r['clipped'])).encode()+b'\n')
            stream.seek(0)
            rows=lines(stream)
        clipped=n=0
        digest=hashlib.sha256()
        with (directory/'windows.jsonl').open('rb') as f:
            for (key,h),(k,value,x,clip),source in zip(inputs(),rows,lines(f),strict=True):
                assert source['id']==k==key and sha(source['text'])==h==value and math.isfinite(x)
                digest.update((k+' '+h+'\n').encode())
                clipped+=int(clip);n+=1
                ledger.write(json.dumps([x,int(clip)],separators=(',',':')).encode()+b'\n')
        ledger.write(json.dumps(dict(inputs=n,order=digest.hexdigest(),clipped=clipped,method=metric)).encode()+b'\n')
        install(ledger,OUT/('quarter-'+metric+'.jsonl.gz'),True)
        print(metric,n,'clipped',clipped,digest.hexdigest())

if __name__=='__main__':
    for method in sys.argv[2:]:
        assert method in ('edits','desklib')
        run(Path(sys.argv[1]),method)
