"""Pinned, text-only corpora for version wording and sentence function checks."""
import argparse, hashlib, json, pathlib, re, urllib.request
from collections import Counter

BASE='https://raw.githubusercontent.com/'
IN='copenlu/scientific-exaggeration-detection/6e535ca60e1e5b09bb2b9b6119637073036660f0/data/'
CS='allenai/sequential_sentence_classification/cf5ad6c663550dd8203f148cd703768d9ee86ff4/data/CSAbstruct/'
SOURCES={
 'press-train':(IN+'insciout_train.jsonl',100,52426,'ee5f42661e28d30271060047cdc7a284885ac6dc4e20cc6d780f21a76a56efd5'),
 'press-test':(IN+'insciout_test.jsonl',563,295696,'41429cc76860e56b96791be8478c2eb831e19e5d605b529c626b5327f2ed7f0a'),
 'cs-train':(CS+'train.jsonl',1668,2023915,'0d184597fc87640e0a51d439ed3e3ccff68a28125da6151a3e86005b202829b1'),
 'cs-dev':(CS+'dev.jsonl',295,357396,'37d8fc9a932516b290afacd4d294111141ce31c503260de8be145bd4b28d62f5'),
 'cs-test':(CS+'test.jsonl',226,242501,'de6dfac6e8efed842b45764b1b1c551d72d14da849022544bba95a8a1dcc09cc')
}
def path(name):
    return 'argument/'+name+'.jsonl'
def load(d,name,download=False):
    relative,n,length,checksum=SOURCES[name]
    p=pathlib.Path(d)/path(name)
    if not p.exists() and download:
        p.parent.mkdir(exist_ok=True,parents=True)
        with urllib.request.urlopen(BASE+relative, timeout=90) as stream:
            data=stream.read(length+1)
        if len(data)!=length or hashlib.sha256(data).hexdigest()!=checksum:raise ValueError(name)
        with p.open('xb') as f:f.write(data)
    data=p.read_bytes()
    if len(data)!=length or hashlib.sha256(data).hexdigest()!=checksum:raise ValueError(name)
    rows=[json.loads(x) for x in data.splitlines() if x.strip()]
    if len(rows)!=n:raise ValueError('Row count in '+name)
    return rows
def group(r):
    if 'original_file_id' in r:return r['original_file_id']
    # Every abstract_id shipped in CSAbstruct is zero. Stable text identity.
    return hashlib.sha256(' '.join(' '.join(r['sentences']).lower().split()).encode()).hexdigest()
def keys(r):
    sentences=r.get('sentences') or [r['abstract_conclusion'],r['press_release_conclusion']]
    clean=[' '.join(s.split()).lower() for s in sentences if s.strip()]
    key=[('id',group(r)),('all',' '.join(clean))]
    if clean:key.extend([('first',clean[0]),('last',clean[-1])])
    words=re.findall(r'\w+',' '.join(clean))
    key.extend(('18',' '.join(words[i:i+18])) for i in range(len(words)-17))
    return key
def split(d,base,download=False):
    data={};seen=set();summary={}
    for kind in (['test','dev','train'] if base=='cs' else ['test','train']):
        rows=load(d,base+'-'+kind,download)
        selected=[r for r in rows if not seen.intersection(keys(r))]
        summary[kind]={'total':len(rows),'used':len(selected),'removed':len(rows)-len(selected),
                       'uniqueGroup':len({group(r) for r in rows}),
                       'distinctSourceIds':len({r.get('abstract_id',r.get('original_file_id')) for r in rows})}
        seen.update(k for r in rows for k in keys(r))
        data[kind]=selected
    return data,summary
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['download','check'])
    p.add_argument('d',type=pathlib.Path)
    a=p.parse_args()
    for base in ('press','cs'):
        data,summary=split(a.d,base,a.mode=='download')
        print(base,summary)
        print('fit labels',Counter(r['exaggeration_label'] for r in data['train']) if base=='press'
              else Counter(x for r in data['train'] for x in r['labels']))
