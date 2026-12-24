"""Verify LLMTrace static JSONL. No prompts executed, no remote code or weights."""
import argparse,collections,hashlib,json,time,urllib.request
from pathlib import Path
REV='332053804f8798177ff2ecb1148e1839ed429ba3'
BASE='https://huggingface.co/datasets/iitolstykh/LLMTrace_detection/resolve/'+REV+'/'
FILES={
    'train':(183111035,'1bb15183e4156365cb67c870052730ea3691c30a6a975dfe3e25554688048b84'),
    'valid':(35713963,'478c91dc43e07024388853e87cddac4e1cf347e3d93f4ade00f3b48c69d66910'),
    'test': (50418167,'0b879a39d7a1c1147636f87e8f6a626a46c8e5cdf83a85d0c00a636c1c08e97e')}
def local(split):return 'trace/'+split+'.jsonl'
def sha(x):return hashlib.sha256(x.encode('utf8')).hexdigest()
def get(root,mode):
    for split,(n,h) in FILES.items():
        p=root/local(split)
        if mode=='download' and not p.exists():
            p.parent.mkdir(exist_ok=True,parents=True)
            for i in range(3):
                try:
                    with urllib.request.urlopen(BASE+p.name,timeout=160) as f:b=f.read(n+1)
                    break
                except OSError:
                    if i==2:raise RuntimeError('Failed to retrieve '+p.name) from None
                    time.sleep(3*(i+1))
            if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise ValueError(p)
            with p.open('xb') as f:f.write(b)
            del b
        with p.open('rb') as f:
            if p.stat().st_size!=n or hashlib.file_digest(f,'sha256').hexdigest()!=h:raise ValueError(p)
        print(p.name,n,'verified',flush=True)
def entries(root,split):
    with (root/local(split)).open('rb') as f:
        for i,line in enumerate(f):
            x=json.loads(line)
            if x.get('lang') in ('en','eng') and x['data_type']=='paper_abstract':
                yield i,x
def summary(root):
    for split in FILES:
        rows=list(entries(root,split))
        def count(key):
            return dict(collections.Counter(x[key] for i,x in rows))
        print(split,len(rows),'topics',len(count('topic_id')),count('lang'),count('label'),count('prompt_type'))
        print('Intervals',collections.Counter((x['label'],bool(x['ai_char_intervals'])) for _,x in rows))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['download','check'])
    p.add_argument('root',type=Path);p.add_argument('--summary',action='store_true')
    args=p.parse_args()
    get(args.root,args.mode)
    if args.summary:summary(args.root)
