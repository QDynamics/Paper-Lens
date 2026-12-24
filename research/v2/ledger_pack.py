"""Package only the contender that passed the prospectively declared check."""
import json,sys
from measure import ROOT
from strict_eval import read
from ledger_eval import verify

def main():
    counts=read('ledger-counts.json');ref=read('ledger-reference.json')
    result=read('ledger-final.json')
    assert result['candidate']=='edits' and result['decision']['passGate']
    release=dict(normal={k:ref['normal'][k] for k in ('contrast','paraphrase','summary')},
       weights={k:counts[k]['weights'] for k in ('paraphrase','summary')},
       bounds={k:ref[k]['edits'] for k in ('archive','introduction120','figure120')},historical={})
    for role in ('figure','introduction'):
        info=result['known']['strict-'+role]['methods']['edits']
        release['historical'][role+'120']={b:{d:info[d+'-'+b]['fp'] for d in ('physics','general')} for b in ('p05','p01')}
    path=ROOT/'lib/body-language.json'
    verify(path,release)
    print(path.name,path.stat().st_size)
if __name__=='__main__':main()
