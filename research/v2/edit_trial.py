"""Application and source-score rehearsal for paper-level, independently edited regions."""
import argparse
from collections import Counter
from pathlib import Path
import gzip,json,subprocess,tempfile
from conditions_sources import DIR
from revision_history import REFERENCE,load_history
from inspection_study import dh,read
from revision_select import material,PANEL,ROLES,TASKS
from matched import save,digest,fingerprint
from measure import ROOT,HERE,load
from instrument_score import append_scores

TRIAL='local-edits'
SPEC=DIR/'edits-methods.json'
EDITS=DIR/'edits.json'
SEAL=DIR/'edits-seal.json'
SCORE=DIR/'edits-scores.json.gz'
SPEED=DIR/'edits-timing.json'
ALGS=['lib/revision-scope.js','lib/revision.js','lib/signals.js','lib/phrasing.js',
      'lib/structure.js','research/v2/edit-windows.cjs','research/v2/revision-language.cjs',
      'research/v2/revision-targets.cjs','research/v2/instrument-stats.cjs','research/v2/revision_select.py',
      'research/v2/measurement/calibration.json','research/v2/measurement/direction.json']

def lock(check=True):
    load_history()
    old=read(REFERENCE)
    sources={n:dh(ROOT/n) for n in ALGS}
    save(SPEC,dict(algorithms=sources,historical=dh(REFERENCE),cuts=old['cuts'],tasks=list(TASKS),
                roles=list(ROLES),seed=20261223,draws=10000,
                areaRule=dict(delta=.05,lower=0,roleLoss=.02,spill=.05),
                languageRule=dict(minHistorical=100,minTask=45,fpr=.07,minGain=.10,
                                  minLower=0,maxLoss=.03,required=2,publicGain=.10)),check)
    print('Edit methods',dh(SPEC))

def seal(check=True):
    lock()
    plan=read(PANEL)['items']
    rows=read(EDITS)
    tally=Counter()
    for item,row in zip(plan,rows,strict=True):
        assert row['i']==item['i'] and set(row)==set(ROLES)|{'i'}
        for role in ROLES:
            text=row[role]
            assert len(text.strip())>3 and text==text.strip() and len(text)<2400
            assert '\n' not in text and '\r' not in text and '\ufffd' not in text
            tally[role+'/'+item[role]['op']]+=1
    result=dict(method=dh(SPEC),sample=dh(PANEL),drafts=fingerprint(rows),n=len(rows),tasks=dict(tally),
                model='gpt-6.3-astra',scope='One developer session. Only selected fragments edited. No independent humans.')
    save(SEAL,result,check)
    print('Edited fragments',tally,'digest',result['drafts'])
    return rows

def prepare(d,check):
    edits=seal()
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g:
        for change,(item,parts,whole) in zip(edits,material(d),strict=True):
            for role in ROLES:
                v=dict(paper=item['paper'],before=whole[role],edit=change[role],role=role,slot=item[role])
                f.write(json.dumps(v,ensure_ascii=True).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'edit-windows.cjs')],stdin=f,stdout=g,check=True)
        g.seek(0)
        entries=list(map(json.loads,g))
    windows=[];missing=[];time=[]
    assert len(entries)==len(edits)*3
    for r in entries:
        for x in r.pop('windows'):
            if x.get('skip'):missing.append(x)
            else:windows.append(x)
        time.append(r['readings'].pop('timing'))
    assert len({x['id'] for x in windows})==len(windows)
    folder=d/TRIAL
    path=folder/'windows.jsonl'
    targets=[dict(id=r['id'],text=r['text']) for r in windows]
    if path.exists() or check:
        assert load(path)==targets
    else:
        folder.mkdir(exist_ok=True)
        with path.open('x',encoding='utf8',newline='\n') as f:
            for row in targets:print(json.dumps(row),file=f)
    if not check and not SPEED.exists():
        save(SPEED,dict(cases=len(entries),ids=fingerprint([w['id'] for w in windows]),
             elapsedMs=time,columns=['ordinary version changes','whole affected sentences']),False)
    prev=read(SPEED)
    assert prev['cases']==len(entries) and prev['ids']==fingerprint([w['id'] for w in windows])
    print('windows',len(windows),'missing',len(missing))
    return dict(seal=dh(SEAL),records=windows,missing=missing,edits=entries)

def score(d,check):
    data=prepare(d,check)
    append_scores(d,TRIAL,data['records'])
    assert not any('text' in r for r in data['records'])
    if check or SCORE.exists():assert json.loads(gzip.decompress(SCORE.read_bytes()))==data
    else:
        raw=json.dumps(data,allow_nan=False,separators=(',',':')).encode()
        SCORE.write_bytes(gzip.compress(raw,mtime=0))
    print('Scores verified',dh(SCORE))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['lock','seal','prepare','score'])
    p.add_argument('cache',nargs='?',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if (a.action in ('lock','seal'))!=(a.cache is None):p.error('Only prepare and score take a cache path.')
    if a.action=='lock':lock(a.check)
    elif a.action=='seal':seal(a.check)
    elif a.action=='prepare':prepare(a.cache,a.check)
    else:score(a.cache,a.check)
