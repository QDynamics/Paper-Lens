"""Export negative-control counts, never cutoffs, for the user-facing score card."""
import json
import sys
from measure import ROOT,OUT,dump
from strict_eval import read
def extract():
    test=read('strict.json')['screened']['roles']
    context=read('context-guard.json')['domains']['screened']
    by={k:v['methods'] for k,v in test.items()}
    by['abstractContext']={k[6:]:v for k,v in context.items() if k.startswith('dense-')}
    result={}
    for k,engines in by.items():
        role=result[k]={}
        for e,options in engines.items():
            method=role[e]={}
            for budget,panel in options.items():
                method[budget]={domain:panel[key]['rate'] for domain,key in [('general','unadjusted'),('physics','guarded')]}
    # A new offline score remains optional. Preserve estimates on every
    # negative control, even when the requested budget is exceeded.
    test=read('editing-summary.json')['other']['strict']
    for engine in ('combined','shift'):
        result['abstract0'][engine]={b:{d:test[engine][d+'-'+b]['rate'] for d in ('general','physics')} for b in ('p05','p01')}
    return result

def language():
    result=read('phrase-settings.json')
    for k in ['base','physics']:result[k].pop('rank')
    result['weights']=read('phrase-counts.json')['weights']
    assert read('editing-summary.json')['decision']['combined']['passGate']
    return result

if __name__=='__main__':
    dest=ROOT/'lib/field-checks.json'
    data=extract()
    if '--check' in sys.argv:assert data==json.loads(dest.read_text(encoding='utf8'))
    else:dump(dest,data)
    dest=ROOT/'lib/abstract-language.json'
    if '--check' in sys.argv:assert language()==json.loads(dest.read_bytes())
    else:dump(dest,language())
    print('Empirical checks',len(data),'roles')
