"""Supplementary transfer for the optional offline abstract modes."""
import gzip
import json
import sys
from measure import OUT,dump
from shift_scores import loadshift,insert
from editing_eval import P,pair_results
from transfer_eval import paired,grouped

def main():
    with gzip.open(OUT/'transfer-scores.jsonl.gz','rt',encoding='utf8') as f:
        data=[x for line in f if (x:=json.loads(line))['set']=='idm' and x['section']=='abstract']
    rows=insert(data,loadshift(),'idm',P['normal'])
    stats={}
    for name,subset in [('all',rows),('screened',[r for r in rows if r['clean']])]:
        by=grouped([r for r in subset if r['complete']])
        h=by['idm','abstract0','original']
        g=by['idm','abstract0','reworded']
        out=stats[name]={}
        for tag,predicate in [('changed',lambda x:x['edit']),('unchanged',lambda x:not x['edit']),
                              ('quantum',lambda x:x['edit'] and x['domain']=='quant-ph')]:
            a,b=paired(h,{k:r for k,r in g.items() if predicate(r)})
            out[tag]=dict(n=len(a),methods=pair_results(a,b,0,name=='screened'))
            if name=='screened':
                print(tag,len(a),' | '.join(m+' %.1f/%.1f'%(100*x['physics-p05']['before'][2],100*x['physics-p05']['after'][2])
                   for m,x in out[tag]['methods'].items()))
    path=OUT/'language-transfer.json'
    if '--check' in sys.argv:assert json.loads(path.read_bytes())==stats
    else:dump(path,stats)

if __name__=='__main__':main()
