"""Fetch static source files only. Never import remote modules, run writers, or save originals to the product."""
import argparse,hashlib,urllib.request,time
from pathlib import Path
import duckdb

REVISION='c8a59b129c34cfd9c67f739ae049abfff26fc2d3'
BASE='https://huggingface.co/datasets/open-text-detector/heterogeneous-ai-spans/resolve/'+REVISION+'/'
PATHS={
    'data/all/test.parquet':(3900307,'13d4598592c65947892e863203dacc4d13ef3c71dfaf78c8d741492d070a13b5'),
    'data/all/train.parquet':(30359329,'7e78146ea1ea42d0dc07a8d8e4b09c601881015e02329fa18eb277ef542bef2b'),
    'data/all/validation.parquet':(1806729,'2ad93d454456ac1f64cd8f360fc37bc29a21b6f0071e41f26b78f20b0a64ec9f'),
    'data/all_layout_neutral/test.parquet':(3875501,'7609b3a6a008ffac940211398ba5121dbb076d2bde82fd95f1b49229f3d2a499'),
    'data/all_layout_neutral/train.parquet':(30145958,'8efff46288399bbcf260c5c83af22002355f37bce0982fafc2bece7c6140e8cb'),
    'data/all_layout_neutral/validation.parquet':(1805000,'0b73e2364f6572ed9b5c4a541b1dcef54dc027cc7f1e6f06a4f68205557ed317'),
}
SPLITS=['train','validation','test']
VIEWS=['all','all_layout_neutral']
def filename(remote):return 'scans/'+remote[5:]
def file(d,view,part):return d/filename('data/'+view+'/'+part+'.parquet')
def get(d,mode):
    for remote,(size,h) in PATHS.items():
        p=d/filename(remote)
        if not p.is_file() and mode=='download':
            p.parent.mkdir(parents=True,exist_ok=True)
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(BASE+remote,timeout=120) as f:buf=f.read(size+1)
                    break
                except OSError as e:
                    if attempt==2:raise RuntimeError('Static archive retrieval failed: '+remote) from e
                    time.sleep(3*(attempt+1))
            if len(buf)!=size or hashlib.sha256(buf).hexdigest()!=h:raise ValueError(remote)
            with p.open('xb') as f:f.write(buf)
        if p.stat().st_size!=size or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError(p)
        print(remote,size,'verified',flush=True)
def connection():
    return duckdb.connect(config={'threads':1,'memory_limit':'1100MB','autoinstall_known_extensions':False,
        'autoload_known_extensions':False})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['download','check'])
    p.add_argument('root',type=Path);p.add_argument('--schema',action='store_true')
    a=p.parse_args();get(a.root,a.mode)
    if a.schema:
        db=connection()
        print([x[0] for x in db.execute('describe select * from read_parquet(?)',[str(file(a.root,'all','train'))]).fetchall()])
