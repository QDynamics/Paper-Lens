"""Check the writing brief and freeze the draft, study, classifier and calibration identities."""
import json,subprocess,sys
from measure import ROOT,HERE
from matched_lock import read,ROLES
from instrument_select import EXTRA,PANEL,PICTURES,PRIOR,fingerprint,digest,save

LOCK=EXTRA/'draft-lock.json'
WRITING=EXTRA/'drafts.json'
CALIBRATION=EXTRA/'calibration.json'
CAL='1762a61ae59901520bc5eda147897a94c530633a317556b0a53b360127e89151'
def validate_fixed():
    assert digest(CALIBRATION.read_bytes())==CAL
    cfg=read(CALIBRATION)
    for name,h in cfg['receipts'].items():
        b=(HERE/name).read_bytes()
        assert h==digest(b),name
    assert cfg['weights']==digest((EXTRA/'direction.json').read_bytes())
    assert cfg['controlScores']==digest((EXTRA/'control-scores.json').read_bytes())
    return cfg

def lock(check=True):
    validate_fixed()
    a=read(PANEL);figs=read(PICTURES)
    assert a['claimSelection']==fingerprint(read(PRIOR)['selected'])
    assert not set(a['picked'])&{r['paper'] for r in read(PRIOR)['selected']}
    assert [r['paper'] for r in figs]==a['picked']
    eligible=[r['paper'] for r in figs if r['status']=='ok']
    drafts=read(WRITING)
    assert eligible==[r['paper'] for r in drafts]
    assert len({row[k] for row in drafts for k in ROLES})==len(drafts)*3
    assert len(a['picked'])==len(set(a['picked']))<=60
    assert all(set(r)=={'number','paper','intent','scope',*ROLES} for r in drafts)
    opts=[] if len(eligible)==len(figs) else ['--subset']
    subprocess.run(['node',str(HERE/'instrument-check.cjs'),str(WRITING),'--quiet',*opts],check=True)
    settings={name:fingerprint(read(ROOT/'lib'/(name+'.json'))) for name in
              ('budgets','physics-guard','body-statistics','abstract-language','body-language','cross-reference')}
    save(LOCK,dict(sha256=fingerprint(drafts),selection=fingerprint(a),pictures=fingerprint(figs),
           calibration=CAL,settings=settings,model='gpt-6.3-astra',
           provenance='Experimental reconstructions by the same development session from additional papers. No independent writer or reader.',
           items=[dict(number=r['number'],paper=r['paper'],sha256=fingerprint(r)) for r in drafts]),check)
    return drafts

if __name__=='__main__':
    print(len(lock('--check' in sys.argv)),read(LOCK)['sha256'])
