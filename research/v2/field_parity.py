"""Check all five methods against the real application path starting from raw source abstracts."""
import argparse,json,subprocess,tempfile
from collections import defaultdict
from pathlib import Path
from field_eval import archive,BASE
from field_input import content,regenerate,save
from field_run import cached,LEDGER,HERE,dh

OUT=BASE/'application.json'
def verify(d,checking):
    by=defaultdict(list)
    for row in cached()['rows']:by[row['paper']].append(row)
    n=sum(map(len,by.values()))
    settings=archive()
    with tempfile.TemporaryFile() as f:
        for panel,raw in content(d,regenerate(d)):
            entries=by.pop(panel['paper'],None)
            if not entries:continue
            data=dict(raw=raw,entries=entries,reference=settings)
            f.write(json.dumps(data,separators=(',',':')).encode()+b'\n')
        assert not by
        f.seek(0)
        result=subprocess.run(['node',str(HERE/'field-parity.cjs')],stdin=f,stdout=subprocess.PIPE,check=True)
        summary=json.loads(result.stdout)
    assert summary['windows']==n
    print(summary)
    save(OUT,dict(ledger=dh(LEDGER),**summary),checking)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    verify(a.cache,a.check)
