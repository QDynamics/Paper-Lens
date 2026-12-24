"""Check both measurement snapshots with the exact CLI and driver that produced each one."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
PRIOR=ROOT/'research'/'v2'/'cli-archive'
OLD=ROOT/'docs'/'LOCAL-RUNTIME.json'
NEW=ROOT/'docs'/'LOCAL-RELEASE.json'
DRIVER='test/long-local.cjs'
OVERRIDES={'scripts/analyze.cjs',DRIVER}
STATIC=['scripts/classify.py','scripts/classifiers.json','research/v2/speed-release.json','test/long_local.py']

def verify(cwd,record):
    subprocess.run(['node',DRIVER,'--check',str(record)],cwd=cwd,check=True)
    return json.loads(record.read_bytes())['ledger']

def prior():
    # Use an empty folder so no files in the active program can be overwritten.
    with tempfile.TemporaryDirectory(prefix='paper-lens-prior-') as t:
        base=Path(t)
        for name in STATIC+sorted(OVERRIDES):
            to=base/name
            to.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile((PRIOR if name in OVERRIDES else ROOT)/name,to)
        for name in (ROOT/'scripts'/'offline-files.txt').read_text('utf8').splitlines():
            if name.startswith('lib/') and name.endswith(('.js','.json')):
                target=base/name
                assert target.resolve().is_relative_to(base)
                target.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(ROOT/name,target)
        return verify(base,OLD)

def compare(old,new):
    assert list(old)==list(new)
    n=0
    for name,first in old.items():
        second=new[name]
        changed={k for k in first['methods'] if first['methods'][k]!=second['methods'][k]}
        assert changed==OVERRIDES
        assert set(second['methods'])-set(first['methods'])=={'scripts/repeatability.cjs'}
        for a,b in zip(first['articles'],second['articles'],strict=True):
            assert set(a)==set(b)
            for key in ('id','hash','words','windows','at','unique','newInputs'):
                assert a.get(key)==b.get(key)
            for part in ['cli','first','edit','omit']:
                if part not in a:continue
                x,y=a[part],b[part]
                assert set(x)==set(y)
                for k in x:
                    if k not in ('ms','pythonMs','setupMs'):
                        assert x[k]==y[k],(name,b['words'],part,k)
                n+=len(x.get('rows',[]))
        print(name,'CLI milliseconds at 8397 words',
              first['articles'][0]['cli']['ms'],'->',second['articles'][0]['cli']['ms'])
    print('Checked',n,'exact window records, including repeated observations.')
    return n

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior',action='store_true')
    args=parser.parse_args()
    if not __debug__:parser.error('Assertions required.')
    previous=prior()
    if not args.prior:compare(previous,verify(ROOT,NEW))
