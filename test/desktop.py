"""Inspect and extract the desktop kit and test it without the full source tree."""
import argparse
from base64 import b64encode
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote,urlsplit
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import desktop
sys.path.insert(0,str(Path(__file__).resolve().parent))
from package_links import restored, source_set

def links(html):
    assert b"script-src 'none'" in html and b"connect-src 'none'" in html
    styles=re.findall(b'<style>(.*?)</style>',html,re.S)
    assert len(styles)==1
    h=b64encode(sha256(styles[0]).digest())
    assert b"style-src 'sha256-"+h+b"'" in html
    for value in re.findall(r'href="([^"]+)"',html.decode('utf8')):
        u=urlsplit(value)
        assert not u.netloc and not u.scheme and not u.query
        yield unquote(u.path)

def verify():
    assert desktop.page()==desktop.DOC.read_bytes()
    for target in links(desktop.page()):
        dst=(desktop.DOC.parent/target).resolve()
        assert dst.is_relative_to(ROOT) and dst.is_file(),target
    content=desktop.files()
    source=source_set(desktop.VERSION)
    for name,b in content.items():
        if name.endswith('.md'):
            assert restored(name,b,set(content),source)==(ROOT/name).read_bytes(),name
    for target in links(content['Start.html']):
        assert target in content,target
    assert not any(f.startswith(('research/','test/','reports/','drafts/')) or f.endswith(('.safetensors','.pt','.bin')) for f in content)
    data=desktop.KIT.read_bytes()
    assert data==desktop.archive()
    assert desktop.CHECK.read_bytes()==f'{sha256(data).hexdigest()}  {desktop.KIT.name}\n'.encode()
    with ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None
        assert z.namelist()==[desktop.NAME+'/'+s for s in sorted(content)]
        for s,b in content.items():
            assert z.read(desktop.NAME+'/'+s)==b
    sums=content['CHECKSUMS.sha256'].decode().splitlines()
    expected=set(content)-{'CHECKSUMS.sha256'}
    assert len(sums)==len(expected)
    for line in sums:
        h,p=line.split('  ',1)
        assert p in expected and sha256(content[p]).hexdigest()==h
        expected.remove(p)
    assert not expected
    print('Verified kit',len(content),'entries',len(data),'bytes',flush=True)
    return data

def exercise(data,edge=False,local=False):
    with tempfile.TemporaryDirectory(prefix='paper-lens-package-') as tmp:
        box=Path(tmp)/'写作 空间'
        directory=box/desktop.NAME
        with ZipFile(io.BytesIO(data)) as z:
            # verify() has already matched every path and byte to the allowlist.
            for name in z.namelist():
                assert (box/name).resolve().is_relative_to(directory)
            z.extractall(box)
        env={**os.environ,'PYTHONUTF8':'1'}
        for k in ('PYTHONPATH','NODE_OPTIONS','NODE_PATH'):env.pop(k,None)
        def run(*cmd):
            return subprocess.run(cmd,cwd=directory,env=env,stdout=subprocess.PIPE,check=True).stdout
        for script in ['setup_local','score_file','classify']:
            assert b'usage:' in run(sys.executable,'-B','scripts/'+script+'.py','--help')
        expected=['scope-count','figure-comparison']
        for k,status in [('manuscript','conflict'),('manuscript-revised','supported')]:
            body='examples/'+k+'.md'
            p=json.loads(run('node','scripts/analyze.cjs',body,'--data','examples/figure.csv'))
            assert p['inputs']['sha256']['draft']==sha256((directory/body).read_text('utf8').encode()).hexdigest()
            assert p['research']['summary']['alertWords']==0
            assert sorted(x['rule'] for x in p['science']['findings'] if x['status']==status)==sorted(expected)
            if k.endswith('revised'):
                assert any(x['rule']=='figure-link' and x['status']=='insufficient' for x in p['science']['findings'])
            print(k,status,'and zero flagged words',flush=True)
        if local:
            for key in ['desklib','luca']:
                r=json.loads(run('node','scripts/analyze.cjs','examples/coincidence.md','--engine',key,'--check-batches'))
                t=r['research']['batchReview']
                assert t['engine']==key and t['compared']==t['uniqueInputs']==4
                print('Paired local device run',key,t['device'],t['precision'],t['rawChanged'],t['lost'],t['added'],flush=True)
        if edge:
            subprocess.run(['node',str(ROOT/'test/desktop.cjs'),str(directory)],cwd=ROOT,check=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--browser',action='store_true',help='Run an installed Chromium-family browser using Playwright.')
    ap.add_argument('--local',action='store_true',help='Also exercise two previously installed local classifiers.')
    arg=ap.parse_args()
    if not __debug__:ap.error('Use assertions.')
    exercise(verify(),arg.browser,arg.local)
