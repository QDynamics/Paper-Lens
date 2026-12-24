"""Export only the frozen word indicators and the independent conference limits."""
import argparse,json
from fresh_eval import (read,dh,DEVELOP,FROZEN,REPORT,FILTER,ROOT,reconcile,
                        lock,eligible,scores,thresholds,BUDGETS)
from fresh_compare import gate
from fresh_transfer import RESULT

OUTPUT=ROOT/'lib/triple-reference.js'
def build():
    lock()
    dev=read(DEVELOP);test=read(REPORT);x=read(RESULT)
    assert test['reference']==dh(FROZEN) and x['primary']==dh(REPORT)
    assert test['decision']==gate(test) and gate(test)['cs'] and not x['extendToPhysics']
    key=test['candidate']
    assert key==dev['candidate']=='lexical-0'
    terms=[[k[2:],v['mean'],v['scale'],v['delta']] for k,v in read(FILTER) if k.startswith('w/')]
    assert len({k[0] for k in terms})==len(terms)
    rows,ledger=reconcile()
    cal,_,_,_=eligible(rows,ledger,'cal')
    peaks=sorted(scores(cal,ledger,'raw',key)[0].max(axis=1).tolist())
    import numpy as np
    assert dev['thresholds']['raw'][key]==thresholds(np.array(peaks))
    repeated=test['extra']['all']['methods'][key]
    def brief(b):
        panel=test['primary']['raw'][b]
        z=panel['measures'][key]
        h=x['draft']['figure']['measures']
        return dict(cut=dev['thresholds']['raw'][key][b],papers=z['n'],false=z['fpr'][0],
             found=z['target'][0],spill=z['spill'][0],f1=z['f1'],auc=z['auc'],
             changeCI=panel['interval']['target'],comparison=panel['measures']['luca']['target'][0],
             physicalOriginal=x['original']['one']['measures'][key][b]['fpr'][:2],
             physicalFigure=h[key][b]['target'][:2],physicalLuca=h['luca'][b]['target'][0])
    data=dict(source=dh(FROZEN),study=dh(REPORT),transfer=dh(RESULT),terms=terms,peaks=peaks,
              repeated=dict(sets=repeated['n'],papers=repeated['papers'],false=round(repeated['anyFP']*repeated['papers'])),
              budgets={k:brief(k) for k in BUDGETS})
    print('Conference word reference',len(terms),'terms,',len(peaks),'peaks,',data['repeated'])
    return ("'use strict';\n// Generated with research/v2/fresh_reference.py\nmodule.exports="+
            json.dumps(data,separators=(',',':'),allow_nan=False)+";\n").encode()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    raw=build()
    if p.parse_args().check:assert raw==OUTPUT.read_bytes()
    else:
        with OUTPUT.open('xb') as f:f.write(raw)
