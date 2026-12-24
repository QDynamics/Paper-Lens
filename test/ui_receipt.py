"""Build a path-free receipt for a tested runtime. Offline checks inspect records, never relaunch the UI."""
from pathlib import Path
import argparse,hashlib,json,re

ROOT=Path(__file__).resolve().parents[1]
FILES=['test/browser-v2.cjs','test/length-ui.cjs','test/host.cjs','test/host-qa.ps1','test/panel-host.cjs','test/panel-ui.cjs',
       'test/panel-qa.ps1','test/ui_receipt.py','extension.js','lib/editor.js','lib/section-selection.js','package.json']
TARGET=ROOT/'docs/UI-CHECKS.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def methods():return {k:sha((ROOT/k).read_text('utf8').encode()) for k in FILES}
def html():return sha((ROOT/'dist/Paper Lens.html').read_bytes())
def audit(obj):
    assert obj['scripts']==methods() and obj['html']==html()
    assert obj['version']==load(ROOT/'package.json')['version']
    c=obj['host']
    assert set(c)=={'checks','version','passed'} and c['version']==obj['version'] and c['passed']
    assert len(c['checks'])==len(set(c['checks'])) and len(c['checks'])>=28
    for e in ['desklib','luca']:assert any('local '+e+' on cuda' in s for s in c['checks'])
    p=obj['panel']
    assert p['html']==obj['html'] and p['extension']==obj['version']
    assert set(p)=={'version','extension','selection','lineEnding','bodyLength','editor','ui','html','playwright','utc'}
    assert p['lineEnding']=='CRLF' and p['selection'][1]-p['selection'][0]==p['bodyLength']>0
    assert 'one WorkspaceEdit on section body' in p['editor'] and 'disabled after more typing' in p['ui']
    assert p['version'] and p['playwright'] and 'Apply to VS Code' in p['ui']
    b=obj['browser']
    assert set(b)=={'offline','classifierChecks','workers','externalRequests','errors','results'}
    assert b['offline'] and b['classifierChecks'] and b['workers']>=2
    assert not b['errors'] and not b['externalRequests']
    assert len(b['results'])>=53 and len(set(b['results']))==len(b['results'])
    assert any(r.startswith('rapid replacements, grouped typing, navigation, deletion, simulated paste') for r in b['results'])
    assert sum(r.startswith(('same-text reference test,','eligibility at both ends,','actual Desklib and Lukkinen imports ')) for r in b['results'])==3
    assert sum(s.startswith('simulated VS Code') or s.startswith('simulated current section') for s in b['results'])==2
    assert not re.search(r'(?i)\\users\\|/users/|[A-Za-z]:[\\/]|[A-Za-z]:/{2}|/home/',str(obj))
    return len(c['checks']),len(b['results'])
def prepare():
    out=ROOT/'test-output'
    host=load(out/'host-v2.json')
    required=('checks','version','passed')
    raw=dict(version=load(ROOT/'package.json')['version'],scripts=methods(),html=html(),
             host={k:host[k] for k in required},browser=load(out/'v2-browser/checks.json'),
             panel=load(out/'panel/result.json'),
             scope='One Windows PC. Browser checks include two simulated host message cases. The VS Code extension host and the isolated Electron keyboard session are separate runs. This record contains no manuscript strings or profile paths.')
    audit(raw)
    return raw
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--export',type=Path,help='Write results of the three fresh tests to an unused file.')
    a=p.parse_args()
    if not __debug__:p.error('Run with assertions.')
    if a.export:
        record=prepare()
        with a.export.open('x',encoding='utf8',newline='\n') as f:json.dump(record,f,indent=2);f.write('\n')
    data=load(a.export or TARGET)
    host,browser=audit(data)
    print('Verified UI receipt for',data['html'],host,'host checks and',browser,'browser scenarios, plus the installed panel run.')
