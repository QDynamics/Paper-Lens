"""Fetch pinned public classifier data. Never loads executable model code."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = Path(os.getenv('LOCALAPPDATA') or Path.home()/'.local'/'share')/'PaperLens'/'v2'/'models'

def valid(file, entry):
    if not file.is_file() or file.stat().st_size != entry['length']:
        return False
    # Large files have LFS SHA-256 digests. Small files have Git blob IDs.
    digest = entry['digest']
    h = hashlib.sha256() if len(digest) == 64 else hashlib.sha1(
        f"blob {entry['length']}\0".encode(), usedforsecurity=False)
    with file.open('rb') as src:
        for block in iter(lambda: src.read(2**20), b''):
            h.update(block)
    return h.hexdigest() == digest

def acquire(root, model, entry):
    dest = root/model['name']/entry['name']
    if valid(dest, entry):
        return
    dest.parent.mkdir(exist_ok=True, parents=True)
    tmp = dest.with_suffix(dest.suffix+'.part')
    url = f"https://huggingface.co/{model['repo']}/resolve/{model['sha']}/{entry['name']}"
    for attempt in range(4):
        try:
            offset = tmp.stat().st_size if tmp.exists() else 0
            if offset >= entry['length']:
                offset = 0
            request = urllib.request.Request(url+'?download=true', headers={'Range':f'bytes={offset}-'} if offset else {})
            with urllib.request.urlopen(request, timeout=100) as src:
                if src.status == 206 and not src.headers['Content-Range'].startswith(f'bytes {offset}-'):
                    raise ValueError('Wrong range')
                with tmp.open('ab' if src.status == 206 and offset else 'wb') as f:
                    for block in iter(lambda:src.read(1024*1024), b''):
                        f.write(block)
            if not valid(tmp,entry):
                raise ValueError('File verification failed')
            tmp.replace(dest)
            print('Verified', model['name'], entry['name'], entry['length'],flush=True)
            return
        except (ValueError, OSError) as exc:
            print('Retry', dest.name, type(exc).__name__, getattr(exc,'code',''),flush=True)
            time.sleep(2**attempt)
    raise RuntimeError('Cannot download verified '+str(dest))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('which',choices=['desklib','luca','all'])
    p.add_argument('--root',type=Path,default=ROOT)
    args=p.parse_args()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(acquire,args.root,m,f) for m in json.loads((HERE/'classifiers.json').read_text())
              if args.which in ('all',m['name']) for f in m['files']]
        for job in jobs:
            job.result()

if __name__=='__main__':
    main()
