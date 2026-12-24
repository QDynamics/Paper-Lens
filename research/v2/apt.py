"""Retrieve public APT-Eval pairs at a pinned commit. Never rely on merged CSV row numbers."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json,sys
import hashlib
import time
import urllib.request
from measure import OUT,dump

BASE='https://raw.githubusercontent.com/ShoumikSaha/ai-polished-text/53b1d2619a633e025998d6c7d0a12b0228b589da/data/polished_json/'
MODELS=('gpt','deepseek','llama','llama2','llama70b')
DEGREES=('1','5','10','20','35','50','75','extreme_minor','minor','slight_major','major')
NAMES=['polished_texts_'+deg+'_'+model+'.json' for model in MODELS for deg in DEGREES]
INDEX=OUT/'apt-versions.json'

def read(path,download=False):
    if not path.is_file():
        if not download:raise FileNotFoundError('Run apt.py to cache the public pairs first')
        for retry in range(3):
            try:
                with urllib.request.urlopen(BASE+path.name,timeout=35) as r:blob=r.read(1500000)
                break
            except OSError:
                if retry==2:raise
                time.sleep(2**retry)
        if len(blob)>=1500000:raise ValueError('unexpected size')
        parsed=json.loads(blob)
        if not isinstance(parsed,list) or not all('original' in x and 'polished' in x for x in parsed):
            raise ValueError('missing pairs')
        with path.open('xb') as f:f.write(blob)
    return hashlib.sha256(path.read_bytes()).hexdigest()

def fetch(folder,offline=False):
    f=folder/'apt'
    if not offline:f.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        table=dict(zip(NAMES,pool.map(lambda name:read(f/name,not offline),NAMES),strict=True))
    if offline or INDEX.exists():assert table==json.loads(INDEX.read_bytes())
    else:dump(INDEX,table)
    print('Verified',len(table),'APT-Eval files')

def pairs(folder):
    meta=json.loads(INDEX.read_bytes())
    assert set(meta)==set(NAMES)
    for model in MODELS:
        for level in DEGREES:
            name=f'polished_texts_{level}_{model}.json'
            p=folder/'apt'/name
            assert read(p)==meta[name]
            for x in json.loads(p.read_bytes()):
                if x['domain']=='paper_abstract':yield model,level,x

if __name__=='__main__':fetch(Path(sys.argv[1]),'--offline' in sys.argv)
