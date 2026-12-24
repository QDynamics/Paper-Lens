"""Package aggregate counts only when the declared out-of-sample check passes."""
import argparse,json
from role_trial import ROOT,STATS,read,sealed
from role_eval import OUT
REFERENCE=ROOT/'lib'/'role-reference.js'
def library(check):
    plan=sealed()
    trial=read(OUT)
    product=read(OUT.parent/'product.json')
    assert trial['entry']
    def result(part):
        d=trial['groups'][part]
        m=d['actual']['metrics']
        return dict(papers=d['abstracts'],groups=d['groups'],sentences=d['sentences'],
                    offered=product[part]['covered'],correct=product[part]['correct'],
                    skippedPapers=product[part].get('skippedPapers',0),forced=m['winner']['diagonal'],
                    forcedResultAsMethod=m['winner']['matrix'][3][2],result=sum(m['winner']['matrix'][3]))
    config=dict(counts=read(STATS),rule=plan['runs']['winner'],margin=plan['margin'],
                study='CSAbstruct • Paper Lens 2.0 / 31',training=1595,
                test=result('test'),physics=result('physics'))
    source=("'use strict';\n// Aggregate counts of short expressions and roles from CSAbstruct (Cohan et al., 2019).\n"
            "// Rebuild with research/v2/role_reference.py. No source sentences or model weights.\n"
            "module.exports="+json.dumps(config,ensure_ascii=True,sort_keys=True,separators=(',',':'))+';\n')
    if check:assert REFERENCE.read_text('utf8')==source
    else:REFERENCE.write_bytes(source.encode())
    print('Export',len(config['counts']['words']),len(source))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true')
    library(p.parse_args().check)
