"""Rebuild the exact 2.0 tree for checks bound to 2.0 bytes. No Git or download needed."""
from pathlib import Path
import gzip, json, hashlib, subprocess, sys
ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'test-output'/'pinned-20'
OVERLAY=ROOT/'research/v21/baseline.json.gz'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def install():
    if not __debug__:raise ValueError('Run with assertions')
    snapshot=json.loads(gzip.decompress(OVERLAY.read_bytes()))
    hashes=snapshot['files']
    if sha(json.dumps(hashes,sort_keys=True).encode())!='4d96607074f77cff8dfb237a132833efa4c8ae3cfc63a3c764939979a5b89151':
        raise ValueError('Invalid baseline manifest')
    if TARGET.resolve()!=TARGET:raise ValueError('Unexpected test path')
    for name,expected in hashes.items():
        path=TARGET/name
        if not path.resolve().is_relative_to(TARGET) or path.resolve()!=path:raise ValueError(name)
        if path.exists():
            if sha(path.read_bytes())!=expected:raise ValueError('Modified baseline '+name)
            continue
        old=snapshot['overrides'].get(name)
        data=old.encode() if old is not None else (ROOT/name).read_bytes()
        if sha(data)!=expected:raise ValueError('Baseline bytes unavailable for '+name)
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(data)
    if not (TARGET/'dist/SHA256SUMS').exists():
        subprocess.run([sys.executable,'-B','scripts/build.py'],cwd=TARGET,check=True)
    for name,expected in {'Paper Lens.html':'385ac662b7afea8a4639fb731d3e435989aa5411fa8f08b96eaca7c22b1fde57',
                          'paper-lens-2.0.0.vsix':'2edbf0b7627a47b04f2a5b1b666119150df342b97f2482bf7b6de6ee2ec24649'}.items():
        assert sha((TARGET/'dist'/name).read_bytes())==expected
    return TARGET
if __name__=='__main__':print(install())
