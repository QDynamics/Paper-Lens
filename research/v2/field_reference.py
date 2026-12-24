"""Export only prespecified passing references, with controls, costs and dates from both splits."""
import argparse,json
from field_eval import CALIBRATION,RETRIEVAL,MAIN,BUDGETS,ENGINES,RECEIPT,read,GROUPS,TASKS,decision,dh
from field_parity import OUT
from measure import ROOT
PATH=ROOT/'lib'/'references'/'subjects.json'

def public():
    raw=read(RETRIEVAL)
    cfg=read(CALIBRATION)
    meta=read(RECEIPT)
    check=read(OUT)
    assert cfg['ledger']==check['ledger'] and raw['calibration']==dh(CALIBRATION)
    assert check['windows']*len(ENGINES)*len(BUDGETS)*2==check['raw']==check['skipped']+check['comparisons']
    data=dict(corpus='GPABench2',source='7843f674c6d167e4e7baa1dc32b62530a6fa4ee6',
              study=dh(RETRIEVAL),method=MAIN,groups={})
    def rates(y):
        return {k:[*y[k]['rate']] for k in ('field','physics')}
    for g in GROUPS:
        z=raw['groups'][g]
        assert decision(z,MAIN)==z['decision']
        if not z['decision']['enabled']:continue
        rec=data['groups'][g]=dict(n=z['n'],dates=meta['dates'][g+'/cal'])
        assert z['n']==cfg['groups'][g]['n']
        for b in BUDGETS:
            t=cfg['groups'][g]['methods'][MAIN]
            item=rec[b]=dict(cutoff=t['field'][b],physics=t['physics'][b])
            for part in ('test','later'):
                subset=z[part]
                row=item[part]=dict(dates=meta['dates'][g+'/'+part],
                      original=rates(subset['original']['methods'][MAIN][b]))
                for task in TASKS:
                    y=subset['tasks'][task]['primary']['methods'][MAIN][b]
                    row[task]=rates({k:y[k]['variant'] for k in ('field','physics')})
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    data=public()
    if a.check or PATH.exists():assert data==read(PATH)
    else:
        PATH.parent.mkdir(exist_ok=True)
        PATH.write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf8',newline='\n')
    print(PATH.name,list(data['groups']),data['study'])
