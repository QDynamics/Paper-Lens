"""Local QA for the two implementations of ConPara's pinned vocabulary.

Reports tokenization differences only. No encoder, network, or thresholds.
"""
from collections import Counter
import argparse, hashlib, json
from pathlib import Path
from conpara_component import normalize, FOLDER, verify, HERE
from matched import save
from measure import load

def inspect(cache):
    from transformers import DebertaV2TokenizerFast, DebertaV2Tokenizer
    import transformers, tokenizers, sentencepiece
    verify()
    f=DebertaV2TokenizerFast.from_pretrained(str(FOLDER),local_files_only=True)
    s=DebertaV2Tokenizer.from_pretrained(str(FOLDER),local_files_only=True)
    assert s.unk_token_id==f.unk_token_id and not s.is_fast and f.is_fast
    result={'libraries':dict(transformers=transformers.__version__,tokenizers=tokenizers.__version__,
                             sentencepiece=sentencepiece.__version__),'checks':{}}
    for part in ('cal','test'):
        root=cache/('conpara-'+part)
        rows=load(root/'windows.jsonl')
        scores=load(root/'conpara.jsonl')
        for version in ('default','preserved'):
            summary=Counter({k:0 for k in ('n','diff','lengthDiff','fastUnknown','slowUnknown','fastClip','slowClip','clipChange')})
            digest=hashlib.sha256()
            for i in range(0,len(rows),256):
                pairs=list(zip(rows[i:i+256],scores[i:i+256],strict=True))
                batch=[normalize(r['text']) if version=='default' else ' '.join(r['text'].split()) for r,z in pairs]
                opts=dict(truncation=False,padding=False,verbose=False)
                fast=f(batch,**opts)['input_ids']
                slow=s(batch,**opts)['input_ids']
                for (r,z),a,b in zip(pairs,fast,slow,strict=True):
                    assert r['id']==z['id'] and hashlib.sha256(r['text'].encode()).hexdigest()==z['hash']
                    assert (len(a)>512)==z[version]['clipped']
                    if a!=b:digest.update(z['hash'].encode('ascii'))
                    summary.update(n=1,diff=int(a!=b),lengthDiff=int(len(a)!=len(b)),
                         fastUnknown=int(f.unk_token_id in a),slowUnknown=int(s.unk_token_id in b),
                         fastClip=int(len(a)>512),slowClip=int(len(b)>512),clipChange=int((len(a)>512)!=(len(b)>512)))
            assert len(rows)==len(scores)==summary['n']
            result['checks'][part+'/'+version]={**summary,'differentIds':digest.hexdigest()}
            print(part,version,dict(summary),flush=True)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    save(HERE/'results/conpara-tokens.json',inspect(args.cache),args.check)
