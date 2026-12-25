"""Check archive contents and rebuild from an isolated copy without network access."""
import argparse
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('release_bundle',ROOT/'scripts/bundle.py')
bundle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle)

def run(cwd,*cmd):
    env={**os.environ,'PYTHONUTF8':'1','PYTHONOPTIMIZE':'0','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
    for x in ['NODE_PATH','NODE_OPTIONS','PYTHONPATH']:env.pop(x,None)
    subprocess.run(cmd,check=True,cwd=cwd,env=env)

def validate(full=False):
    manifest=bundle.names()
    assert bundle.SIDE.read_bytes()==bundle.sums([bundle.ARCHIVE.name],bundle.DIST)
    tests=ROOT/'test-output'
    tests.mkdir(exist_ok=True)
    assert tests.resolve()==tests and not tests.is_symlink()
    target=Path(tempfile.mkdtemp(dir=tests,prefix='source-'))/bundle.RELEASE
    target.mkdir()
    print('Testing '+str(target),flush=True)
    with ZipFile(bundle.ARCHIVE) as z:
        assert z.testzip() is None
        assert z.namelist()==[bundle.RELEASE+'/'+s for s in manifest]
        for s,info in zip(manifest,z.infolist(),strict=True):
            dest=target/s
            assert info.external_attr>>16==0o100644 and info.file_size==(ROOT/s).stat().st_size
            data=z.read(info)
            assert data==(ROOT/s).read_bytes(),s
            assert dest.resolve().is_relative_to(target)
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as f:f.write(data)
    assert bundle.names(target)==manifest
    run(target,sys.executable,'-B','test/release.py')
    run(target,sys.executable,'-B','scripts/build.py')
    for s in bundle.BUILDS:
        actual=(target/s).read_bytes()
        assert actual==(ROOT/s).read_bytes(),s
        print('Rebuilt',s,sha256(actual).hexdigest(),flush=True)
    run(target,sys.executable,'-B','test/release.py')
    run(target,'node','--test','--test-isolation=none','--test-reporter=dot','test/*.test.js')
    run(target,'node','test/guide.cjs')
    run(target,sys.executable,'-B','test/guide_coordinates.py')
    # The following archived demo and UI receipts contain hashes of the 2.0 release.
    old=target/'test-output/pinned-20'
    run(old,'node','scripts/pair-example.cjs')
    run(target,sys.executable,'-B','test/score_request.py')
    run(old,sys.executable,'-B','test/ui_receipt.py')
    run(old,sys.executable,'-B','test/interaction_pair.py','--check','docs/INTERACTION.json')
    run(old,sys.executable,'-B','test/prior_runtime.py')
    # Historical BATCH-CPU/CUDA receipts contain checksums of the 2.0 CLI modules.
    run(old,'node','test/repeat-run.cjs')
    run(target,sys.executable,'-B','scripts/desktop.py')
    run(target,sys.executable,'-B','test/desktop.py')
    for suffix in ('.zip','.zip.sha256'):
        name='paper-lens-desktop-'+bundle.META['version']+suffix
        assert (target/'dist'/name).read_bytes()==(ROOT/'dist'/name).read_bytes(),name
    if full:
        run(target,sys.executable,'-B','research/v21/section.py',str(old))
        run(old,sys.executable,'-B','research/v2/verify.py')
        run(old,sys.executable,'-B','research/v2/paste_review.py')
        run(old,sys.executable,'-B','research/v2/section_replay.py')
        run(old,sys.executable,'-B','research/v2/refit_precision.py')
        run(old,sys.executable,'-B','research/v2/second_read.py')
        run(old,sys.executable,'-B','test/section-studies.py')
        run(old,sys.executable,'-B','test/mix-studies.py')
        run(old,sys.executable,'-B','test/shared-study.py')
        run(old,sys.executable,'-B','test/edge-study.py')
        run(old,sys.executable,'-B','test/natural-study.py')
        run(old,sys.executable,'-B','research/v2/edge_location.py','--reports')
        for name in ('notes_transfer','notes_secondary','length_drafts','length_inputs',
                     'length_scores','length_eval','length_tables',
                     'batch_study','batch_analysis','batch_tables',
                     'whole_input','whole_scores','whole_replay','whole_analysis',
                     'whole_leads','whole_switch','whole_tables','whole_order','whole_fixed',
                     'intro_inputs','intro_scores','intro_review','intro_metrics','intro_tables',
                     'version_scans','version_results','version_tables','raw_release',
                     'mix_positions','mix_metrics','mix_tables','shared_eval','shared_tables',
                     'edge_inputs','edge_scores','edge_replay','edge_metrics','edge_location',
                     'edge_position_tables','edge_tables','edge_guide','natural_collect',
                     'natural_tables','ambiguity','ambiguity_tables'):
            run(old,sys.executable,'-B','research/v2/'+name+'.py')
    run(target,sys.executable,'-B','scripts/bundle.py')
    for p in (bundle.ARCHIVE,bundle.SIDE):
        assert (target/'dist'/p.name).read_bytes()==p.read_bytes(),p.name
    print('Verified',len(manifest),'files and identical offline archive',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--research',action='store_true',help='Also run the offline score and source checks that need numpy and duckdb.')
    if not __debug__:p.error('Run without -O. Assertions are required.')
    validate(p.parse_args().research)
