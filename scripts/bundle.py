"""Build the offline source archive using only reviewed, explicitly listed files."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

ROOT=Path(__file__).resolve().parents[1]
META=json.loads((ROOT/'package.json').read_bytes())
RELEASE=META['name']+'-'+META['version']
DIST=ROOT/'dist'
ARCHIVE=DIST/(META['name']+'-offline-'+META['version']+'.zip')
SIDE=ARCHIVE.with_suffix('.zip.sha256')
BUILDS=['dist/Paper Lens.html','dist/'+RELEASE+'.vsix','dist/SHA256SUMS']
TOP={'.gitattributes','.gitignore','package.json','extension.js','README.md','CHANGELOG.md'}
FOLDERS={'docs','examples','lib','research','scripts','test','ui','vendor'}
DISALLOWED={'node_modules','test-output','reports','.git','.vscode','__pycache__','data','drafts'}
FORBIDDEN={'.key','.env','.pem','.safetensors','.pkl','.pyc','.parquet','.pdf','.docx','.zip','.log'}
INDEX='scripts/offline-files.txt'
def names(root=ROOT):
    lines=(root/INDEX).read_text(encoding='utf-8').splitlines()
    if lines!=sorted(lines) or len(lines)!=len(set(s.casefold() for s in lines)):
        raise ValueError('Sort the release list. Remove empty or duplicated paths.')
    if not (TOP|{INDEX,'test/bundle.py','scripts/bundle.py','research/v2/REPORT.md','docs/ACCEPTANCE.md','docs/EXECUTION.md'})<=set(lines):
        raise ValueError('Incomplete release list.')
    for s in lines+BUILDS:
        p=PurePosixPath(s)
        if not s or p.is_absolute() or s!=p.as_posix() or any(c in s for c in '\\:\0') or '..' in p.parts:
            raise ValueError('Unsafe path '+s)
        if s not in TOP and s not in BUILDS and not (p.parts[0] in FOLDERS and len(p.parts)>1):
            raise ValueError('Unknown top-level file '+s)
        if DISALLOWED.intersection(x.lower() for x in p.parts) or p.suffix.lower() in FORBIDDEN:
            raise ValueError('Excluded file '+s)
        path=root/p
        if path.resolve()!=path or not path.is_file() or any(d.is_symlink() for d in (path,*path.parents) if d!=root and root in d.parents):
            raise ValueError('Missing file or unsafe link '+s)
    return sorted(lines+BUILDS)

def sums(paths,root=ROOT):
    return ''.join(sha256((root/s).read_bytes()).hexdigest()+'  '+PurePosixPath(s).name+'\n' for s in paths).encode('utf8')

def build():
    inputs=names()
    if (DIST/'SHA256SUMS').read_bytes()!=sums(BUILDS[:2]):
        raise ValueError('Rebuild with python scripts/build.py first.')
    if any(f.is_symlink() for f in (ARCHIVE,SIDE)):raise ValueError('Unexpected link in dist.')
    with tempfile.TemporaryDirectory(dir=DIST) as temp:
        candidate=Path(temp)/ARCHIVE.name
        with ZipFile(candidate,'w') as z:
            for s in inputs:
                item=ZipInfo(RELEASE+'/'+s,(2026,12,23,0,0,0))
                item.create_system=3
                item.external_attr=0o100644<<16
                stored=s.endswith(('.gz','.png','.vsix'))
                z.writestr(item,(ROOT/s).read_bytes(),compress_type=ZIP_STORED if stored else ZIP_DEFLATED)
        with ZipFile(candidate) as z:
            if z.testzip() is not None:raise ValueError('Corrupt archive')
        check=Path(temp)/SIDE.name
        check.write_bytes(sums([candidate.name],candidate.parent))
        candidate.replace(ARCHIVE)
        check.replace(SIDE)
    print(ARCHIVE.name,ARCHIVE.stat().st_size,'bytes,',len(inputs),'files')
    print(SIDE.read_text(encoding='ascii').strip())

if __name__=='__main__':build()
