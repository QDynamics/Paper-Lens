"""Freeze all matched writing and reference settings before opening the targets."""
import json,re,sys
from measure import OUT,HERE,ROOT
from matched import SLATE,SOURCE,fingerprint,save

WRITING=HERE/'matched-drafts.json'
LOCK=OUT/'matched-lock.json'
ROLES=('abstract','introduction','figure')

def read(p):
    return json.loads(p.read_bytes())

def lock(check=True):
    selection=read(SLATE)
    pictures=read(SOURCE)
    fixed=selection['reserved']
    assert len(set(fixed))==len(fixed)==40
    drafts=read(WRITING)
    assert [r['paper'] for r in drafts]==fixed==[r['paper'] for r in pictures]
    assert all(r['status']=='ok' for r in pictures)
    assert len({r[k] for r in drafts for k in ROLES})==3*len(fixed)
    for i,z in enumerate(drafts):
        assert z['number']==i+1 and z['scope'] and set(z)=={'number','scope','paper',*ROLES}
        assert all(isinstance(z[r],str) and len(z[r].split())>=110 and '\n' not in z[r] for r in ROLES)
        item=next(x for x in selection['selection'] if x['paper']==z['paper'])
        assert re.search(r'\bFig(?:ure)?\.?\s*'+re.search(r'\d+',item['figure'])[0]+r'(?!\d)',z['figure'][:400],re.I)
    config={s:fingerprint(read(ROOT/'lib'/(s+'.json'))) for s in
            ['budgets','body-statistics','abstract-language','body-language','physics-guard']}
    save(LOCK,dict(sha256=fingerprint(drafts),selection=fingerprint(selection),pictures=fingerprint(pictures),
         model='gpt-6.3-astra',origin='Current main session. Synthetic, not an independent author or blind test.',
         settings=config,items=[dict(number=r['number'],paper=r['paper'],sha256=fingerprint(r)) for r in drafts]),check)
    return drafts
if __name__=='__main__':
    print(len(lock('--check' in sys.argv)),read(LOCK)['sha256'])
