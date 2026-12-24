"""Generate only the reference of a method passing the prospective conditions."""
from pathlib import Path
import json,sys

HERE=Path(__file__).resolve().parent
R=HERE/'results'
def read(name):return json.loads((R/('quarter-'+name+'.json')).read_bytes())
def build():
    report,frozen=read('comparison'),read('frozen')
    assert {m for m,g in report['gate'].items() if g['ready']}=={'edits'}
    selection=report['screened']['metrics']['edits']
    config=dict(method='edits',calibration=frozen['n'],minimum=5,measured={})
    for b in ('p05','p01'):
        fixed=frozen['values']['edits']
        row=selection['rolling'][b]
        mixed=row['mixed']
        assert not row['introduction']
        config['measured'][b]=dict(cutoff=fixed['rolling'][b],single=fixed['single'][b],
            controls=row['fpr'],mixed=mixed['articles'],precision=mixed['precision'],recall=mixed['recall'],
            effect=mixed['change']['f1'],boundary=row['boundary']['change']['f1'],
            original=row['lateFpr'],any=row['later']['any'],originalWords=row['later']['false'],
            figureRecall=row['figure']['recall'])
    return config
if __name__=='__main__':
    dest=HERE.parents[1]/'lib/quarter-reference.json'
    b=(json.dumps(build(),indent=2)+'\n').encode()
    if '--check' in sys.argv:assert dest.read_bytes().replace(b'\r\n',b'\n')==b
    else:dest.write_bytes(b)
    print('Rebuilt settings for the portable 30-word view.')
