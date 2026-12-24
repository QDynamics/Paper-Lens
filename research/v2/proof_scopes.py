"""Check the text scope policy on the exact original article renderings."""
import argparse,gzip,json,re,subprocess,tempfile
from pathlib import Path
from papers import papers
from measure import HERE,OUT
from evidence_audit import digest

def run(d,check,compare):
    with gzip.open(OUT/'paper-views.jsonl.gz') as f:
        views=[json.loads(line) for line in f]
    with tempfile.TemporaryFile() as f:
        for r,v in zip((row for row in papers(d) if not row.get('fit')),views,strict=True):
            assert v['paper']==r['paper'] and v['origin']==r['origin'] and v['checksum']==digest(r['text'])
            if re.search('proof',r['text'],re.I):
                f.write(json.dumps(r,ensure_ascii=True).encode()+b'\n')
        f.seek(0)
        cmd=['node',str(HERE/'proof-scopes.cjs'),'--sources']
        if check:cmd.append('--check')
        if compare:cmd.extend(['--compare',str(d)])
        subprocess.run(cmd,stdin=f,check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--check',action='store_true')
    p.add_argument('--compare',action='store_true')
    a=p.parse_args()
    run(a.path,a.check,a.compare)
