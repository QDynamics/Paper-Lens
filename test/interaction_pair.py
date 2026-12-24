"""Matched, offline input timing in a disposable build. No manuscript files are read.

Use --run for a fresh eight-run series, --check for a replay of the recorded
format, hashes and summaries. The control changes only the redundant-event
guard. Old browser runs are logged separately and never pooled in summaries.
"""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import math
import pathlib
import statistics
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
GUARD = """  // Some tools emit one event per line after committing the full value.
  // Keep the existing scan and history when no characters changed.
  if(previous===draft.value){inputBefore=null;return;}
"""
SCHEDULE = ('control', 'release', 'release', 'control', 'release', 'control', 'control', 'release')
MEASURES = ('sync', 'total', 'maxFrameGap', 'frames', 'events')
SIZES = (129, 2000, 8409, 32000)
SCRIPT = ROOT / 'test' / 'interaction.cjs'
HTML = 'Paper Lens.html'
FORMAT = 'paper-lens-input-timing/1'

def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

def dump(file, doc):
    with file.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')

def build(folder):
    spec = importlib.util.spec_from_file_location('test_builder', ROOT / 'scripts' / 'build.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    read = module.read
    assert read('ui/app.js').count(GUARD) == 1, 'The guard changed. Review the comparison.'
    versions = {}
    for tag in ('release', 'control'):
        module.HTML = folder / tag / 'dist' / HTML
        module.HTML.parent.mkdir(parents=True)
        if tag == 'control':
            module.read = lambda name: read(name).replace(GUARD, '') if name == 'ui/app.js' else read(name)
        module.web()
        versions[tag] = sha(module.HTML)
    assert versions['release'] == sha(ROOT / 'dist' / HTML), 'Build the current release first.'
    assert versions['release'] != versions['control']
    return versions

def summary(runs, versions):
    assert len(runs) == len(SCHEDULE)
    assert {run['browser'] for run in runs} == {runs[0]['browser']}
    expected = {}
    for tag,run in zip(SCHEDULE, runs):
        assert run['variant'] == tag and run['script'] == sha(SCRIPT) and run['runtime'] == versions[tag]
        assert run['errors'] == [] and run['requests'] == 0
        assert [r['words'] for r in run['records']] == list(SIZES)
        for record in run['records']:
            w = record['words']
            assert record['restored'] is True and (w < 2000 or record['workers'] > 0)
            identity = (record['sha256'], record['original'])
            assert identity == expected.setdefault(w, identity)
            assert len(record['edits']) == 10
            for e in [record['load']] + record['edits']:
                assert e['complete'] is True and e['changed'] == 1 and e['events'] >= 1
                assert all(math.isfinite(e[k]) and e[k] >= 0 for k in MEASURES)
                assert e['total'] > e['sync']
            # The underlying JS utility uses a lower nearest-rank median.
            for k in MEASURES:
                values = sorted(e[k] for e in record['edits'])
                assert record['values'][k] == {'median':values[4], 'max':values[-1]}
    out = []
    for i, size in enumerate(SIZES):
        for tag in ('control','release'):
            rows = [run['records'][i] for run in runs if run['variant'] == tag]
            edits = [edit for row in rows for edit in row['edits']]
            def aggregate(samples):
                return {k:round(statistics.median(s[k] for s in samples), 3) for k in MEASURES}
            out.append(dict(words=size,variant=tag,fills=len(rows),edits=len(edits),
                            fillMedian=aggregate([row['load'] for row in rows]),editMedian=aggregate(edits)))
    return out

def collect(out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    folder = pathlib.Path(tempfile.mkdtemp(dir=out,prefix='input-crossover-'))
    print('Test directory',folder,flush=True)
    versions = build(folder)
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    runs = []
    for index,tag in enumerate(SCHEDULE,1):
        cwd = folder/tag
        print(index, tag, flush=True)
        with (folder/f'{index}-{tag}.log').open('xb') as log:
            subprocess.run(['node',str(SCRIPT)],cwd=cwd,check=True,stdout=log,stderr=subprocess.STDOUT)
        result = json.loads((cwd/'test-output'/'benchmark'/'interaction.json').read_bytes())
        result['variant'] = tag
        dump(folder/f'{index}-{tag}.json', result)
        runs.append(result)
    doc = dict(schema=FORMAT,startUtc=stamp,versions=versions,
               unit='Milliseconds except words, frames and counts. Median of four fills and forty edits per build and size.',
               summary=summary(runs,versions),runs=runs)
    dump(folder/'record.json', doc)
    print(folder/'record.json')

def verify(file):
    data = json.loads(file.read_bytes())
    assert data['schema'] == FORMAT
    with tempfile.TemporaryDirectory(prefix='paper-lens-check-') as d:
        versions = build(pathlib.Path(d))
    assert versions == data['versions']
    assert data['summary'] == summary(data['runs'], versions)
    print('Matched builds and all raw records checked. 32 fills, 320 edits and 32 undo checks.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--run', action='store_true', help='Runs the full series under test-output/benchmark.')
    mode.add_argument('--check', type=pathlib.Path, help='Check a recorded series, without launching a browser.')
    args = parser.parse_args()
    if args.run:
        collect(ROOT/'test-output'/'benchmark')
    else:
        verify(args.check)
