"""Explicit, opt-in setup for one of the two score-only text classifiers."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fetch_classifiers import ROOT,valid
from score_file import STORE,PY

def run(*args):
    subprocess.run([str(x) for x in args],check=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine',choices=['desklib','luca','all'])
    parser.add_argument('--install',action='store_true',help='Download packages and pinned classifier files. Omit this flag for offline checks only.')
    parser.add_argument('--cuda',action='store_true',help='Use the CUDA 12.6 build instead of CPU when installing PyTorch.')
    parser.add_argument('--research',action='store_true',help='Include the public evaluation dependencies.')
    args=parser.parse_args()
    manifest=json.loads((HERE/'classifiers.json').read_text(encoding='utf8'))
    chosen=[x for x in manifest if x['name']==args.engine or args.engine=='all']
    for item in chosen:
        print(item['repo'],item['sha'],sum(f['length'] for f in item['files'])//1000000,'MB')
    print('Private Python environment:',STORE/'env',flush=True)
    if args.install:
        if not PY.is_file():
            if sys.version_info[:2] not in ((3,11),(3,12)):
                parser.error('Start setup with Python 3.12 or 3.11.')
            if (STORE/'env').exists():
                parser.error('An incomplete environment exists. Preserve it before retrying.')
            run(sys.executable,'-I','-m','venv',STORE/'env')
        if not (STORE/'env'/'pyvenv.cfg').is_file():parser.error('Expected an isolated virtual environment.')
        base=[PY,'-I','-m','pip','--disable-pip-version-check','install','--only-binary=:all:']
        if sys.platform=='darwin':
            if args.cuda:parser.error('CUDA wheels are unavailable here.')
            run(*base,'torch==2.8.0')
        else:
            channel='cu126' if args.cuda else 'cpu'
            run(*base,'--index-url','https://download.pytorch.org/whl/'+channel,'torch==2.8.0+'+channel)
        deps=['transformers==4.57.6','sentencepiece==0.2.1','safetensors==0.8.0','tokenizers==0.22.2']
        if args.research:deps+=['duckdb==1.4.4','numpy==2.5.5' if sys.version_info>=(3,12) else 'numpy==2.3.5']
        run(*base,*deps)
        run(PY,'-I','-B',HERE/'fetch_classifiers.py',args.engine)
    if not PY.is_file():
        parser.error('Optional environment missing. Use --install to set it up. Offline quick scan still works.')
    run(PY,'-I','-B','-c','import torch,transformers,sentencepiece,safetensors,tokenizers; print("torch",torch.__version__,"transformers",transformers.__version__,"CUDA available",torch.cuda.is_available())')
    if args.research:run(PY,'-I','-B','-c','import numpy,duckdb; print("numpy",numpy.__version__,"duckdb",duckdb.__version__)')
    for item in chosen:
        failed=[f['name'] for f in item['files'] if not valid(ROOT/item['name']/f['name'],f)]
        if failed:parser.error('Missing or invalid files for '+item['name']+' (use --install): '+', '.join(failed))
        print('Verified',item['name'],len(item['files']),'files')

if __name__=='__main__':main()
