"""Assemble the small, offline writing kit, without any classifier weights or research ledgers."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED
import argparse
import base64
import csv
import io
import json
import re
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import bundle
import packaged_docs
VERSION=bundle.META['version']
DOC=ROOT/'docs'/'Start.html'
NAME='Paper Lens '+VERSION
KIT=bundle.DIST/('paper-lens-desktop-'+VERSION+'.zip')
CHECK=KIT.with_suffix('.zip.sha256')
SCRIPTS='analyze.cjs compare-grammarly.cjs repeatability.cjs score_file.py classify.py setup_local.py fetch_classifiers.py classifiers.json'.split()
STATIC=['docs/UPGRADE-2.1.md','package.json','docs/Compare.html','docs/Drafts.html','docs/Sections.html','docs/DetectorVersions.html','docs/Benchmarks.html','docs/PRIVACY.md','vendor/NOTICES.md','vendor/STUDIES.md']

def plot():
    rows=list(csv.DictReader((ROOT/'examples/figure.csv').read_text('utf8').splitlines()))
    points=[tuple(float(x[k]) for k in ('x','y','error')) for x in rows]
    # The surrounding labels, conclusion and limits refer to exactly this
    # fictional sample. Fail closed if the underlying measurements change.
    if points!=[(1,.81,.02),(2,.62,.02),(4,.43,.02)]:raise ValueError('Review the fictional chart and labels.')
    if any((z['figure'],z['panel'],z['series'],z['xUnit'])!=('2','a','echo','ms') for z in rows):
        raise ValueError('Check the panel, labels and units.')
    pos=[(round(72+(x-1)*90),round(113-(y-.4)*200),round(e*200),y) for x,y,e in points]
    coords=' '.join(str(x)+','+str(y) for x,y,_,_ in pos)
    lines=[f'<polyline fill="none" points="{coords}" stroke="#186b59" stroke-width="2.6"/>']
    for x,y,e,n in pos:
        lines.append(f'<path stroke="#164637" stroke-width="1.8" d="M{x} {y-e}v{2*e}m-5 0h10m-10 -{2*e}h10"/>')
        lines.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#18473a"/>')
        lines.append(f'<text x="{x}" y="{y-11}" fill="#164638" text-anchor="middle" font-weight="650" font-size="14">{n:.2f}</text>')
    return '\n    '.join(lines)

def page(portable=False):
    html=(ROOT/'ui/start.html').read_text('utf8')
    css=(ROOT/'ui/start.css').read_text('utf8').strip()
    h=base64.b64encode(sha256(css.encode()).digest()).decode()
    top='' if portable else '../'
    docs='docs/' if portable else ''
    values=dict(UPGRADE=docs+'UPGRADE-2.1.md',STYLEHASH=h,STYLE=css,VERSION=VERSION,POINTS=plot(),APP=top+'dist/Paper%20Lens.html',
                VSIX=top+bundle.BUILDS[1],BENCH=docs+'Benchmarks.html',PAIR=docs+'Compare.html',
                SCOPE=docs+'Sections.html',DRAFTS=docs+'Drafts.html',VERSIONS=docs+'DetectorVersions.html',
                EXAMPLES=top+'examples/',VENDOR=top+'vendor/')
    for key,v in values.items():
        label='@'+key+'@'
        if label not in html:raise ValueError(label)
        html=html.replace(label,v)
    if re.search(r'@[A-Z]+@|<script',html,re.I):raise ValueError('Unexpected page dependency.')
    return html.encode()

def files():
    manifest=set(bundle.names())
    sources={s for s in manifest if s.startswith('lib/') and s.endswith(('.js','.json')) or
             s.startswith('examples/') and s.endswith(('.csv','.md','.txt','.tex'))}
    sources.update(STATIC)
    sources.update('scripts/'+s for s in SCRIPTS)
    sources.update(bundle.BUILDS)
    if not sources<=manifest:raise ValueError('Desktop kit includes unreviewed files.')
    if (ROOT/'dist/SHA256SUMS').read_bytes()!=bundle.sums(bundle.BUILDS[:2]):
        raise ValueError('Build the HTML and VSIX first.')
    payload={s:(ROOT/s).read_bytes() for s in sorted(sources)}
    packaged_docs.prepare(payload)
    payload['Start.html']=page(True)
    payload['CHECKSUMS.sha256']=''.join(f'{sha256(v).hexdigest()}  {k}\n' for k,v in sorted(payload.items())).encode()
    return payload

def archive():
    stream=io.BytesIO()
    with ZipFile(stream,'w') as z:
        for name,data in sorted(files().items()):
            info=ZipInfo(NAME+'/'+name,(2026,12,23,0,0,0))
            info.external_attr=0o100644<<16
            info.create_system=3
            info.compress_type=ZIP_STORED if name.endswith('.vsix') else ZIP_DEFLATED
            z.writestr(info,data)
    return stream.getvalue()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--page',action='store_true',help='Generate only docs/Start.html.')
    mode.add_argument('--check',action='store_true',help='Check all three saved files without writing.')
    a=p.parse_args()
    html=page()
    if a.page:
        DOC.write_bytes(html)
        print('Updated',DOC.name)
        return
    if DOC.read_bytes()!=html:raise ValueError('Use --page and rebuild the extension.')
    blob=archive()
    side=f'{sha256(blob).hexdigest()}  {KIT.name}\n'.encode()
    if not a.check:
        if KIT.is_symlink() or CHECK.is_symlink():raise ValueError('Unexpected symbolic link.')
        with tempfile.TemporaryDirectory(dir=KIT.parent) as temp:
            for path,data in ((KIT,blob),(CHECK,side)):
                draft=Path(temp)/path.name
                draft.write_bytes(data)
                draft.replace(path)
    if KIT.read_bytes()!=blob or CHECK.read_bytes()!=side:raise ValueError('Different archive.')
    print('Verified',len(blob),'bytes',side.decode().strip())

if __name__=='__main__':
    main()
