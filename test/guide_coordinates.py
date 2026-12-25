"""Exercise the documented CLI examples and audit nested source coordinates in UTF-16."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / 'examples/project'
FILES = ('main.tex', 'summary.tex', 'results.tex', 'plots.tex')
QUOTES = ['all four devices', 'rises']


def run(*args, success=True):
    process = subprocess.run(['node', 'scripts/analyze.cjs', *map(str, args)],
                             cwd=ROOT, capture_output=True)
    assert (process.returncode == 0) == success, process.stderr.decode('utf-8', 'replace')
    return process.stdout


def encoded(path):
    # Match the published text convention without calling the JS implementation.
    return path.read_text(encoding='utf-8-sig').encode('utf-16-le')


def quote(text, span):
    i, j = span['start'], span['end']
    assert 0 <= i <= j <= len(text) // 2
    prefix = text[:2*i].decode('utf-16-le')
    assert span['line'] == prefix.count('\n') + 1
    column = len(prefix.rsplit('\n', 1)[-1].encode('utf-16-le')) // 2 + 1
    assert span['column'] == column
    return text[2*i:2*j].decode('utf-16-le')


def with_sources(obj):
    if isinstance(obj, dict):
        if {'sources', 'start', 'end'} <= obj.keys():
            yield obj
        for v in obj.values():
            yield from with_sources(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from with_sources(v)


def examine(report, tex=False, budget='p05'):
    assert report['schema'] == 'paper-lens-review/2' and report['version'] == json.loads((ROOT/'package.json').read_bytes())['version']
    settings = report['settings']
    assert settings['tex'] is tex and settings['budget'] == budget
    return [v['anchor'] for v in report['science']['findings'] if v['status'] == 'conflict']


def project_check(folder):
    flags = [arg for f in FILES[1:] for arg in ('--include', folder/f)]
    r = json.loads(run(folder/FILES[0], *flags, '--domain', 'physics', '--budget', 'p01'))
    conflicts = examine(r, True, 'p01')
    assert [s['kind'] for s in r['document']['sections']] == ['abstract', 'introduction', 'results']
    project = r['inputs']['project']
    files = project['files']
    assert tuple(v['name'] for v in files) == FILES
    texts = [encoded(folder/name) for name in FILES]
    for i, (v, data) in enumerate(zip(files, texts, strict=True)):
        assert v['id'] == i and 2 * v['characters'] == len(data)
        assert sha256(data.decode('utf-16-le').encode('utf8')).hexdigest() == v['sha256']
    located = [a for conflict in conflicts for a in conflict['sources']]
    assert [a['file'] for a in located] == [1, 2]
    assert [quote(texts[a['file']], a) for a in located] == QUOTES
    # Include the new flow anchors while preserving the original 63-span check.
    def located_spans(view):
        return {(s['file'],s['start'],s['end']) for ref in with_sources(view) for s in ref['sources']}
    flow = r['research'].pop('flow')
    original = located_spans(r)
    r['research']['flow'] = flow
    if folder == PROJECT:
        assert len(original) == 63
        assert len(located_spans(flow)) == 16
        assert len(located_spans(flow) - original) == 2
    spans = set()
    for ref in with_sources(r):
        expected = []
        for block in project['segments']:
            x = max(ref['start'], block['start'])
            y = min(ref['end'], block['end'])
            if x < y:
                offset = block['offset'] - block['start']
                expected.append((block['file'], x + offset, y + offset))
        actual = [(s['file'], s['start'], s['end']) for s in ref['sources']]
        if ref['end'] > ref['start']:
            assert actual == expected, (expected, actual)
        for source in ref['sources']:
            quote(texts[source['file']], source)
        spans.update(actual)
    assert {i for i, start, end in spans} == set(range(len(FILES)))
    return len(spans)


def check():
    assert project_check(PROJECT) == 65
    with TemporaryDirectory(prefix='Paper Lens ') as parent:
        folder = Path(parent) / '改稿 一'
        folder.mkdir()
        result = folder / '核查 一.json'
        args = ['examples/manuscript.md', '--data', 'examples/figure.csv', '--output', result]
        run(*args)
        saved = result.read_bytes()
        run(*args, success=False)
        assert saved == result.read_bytes()
        report = json.loads(saved)
        figures = report['document']['series']
        assert len(figures) == 1
        fields = ('figure', 'panel', 'xLabel', 'xUnit', 'yLabel')
        assert [figures[0][k] for k in fields] == ['2', 'a', 'delay', 'ms', 'visibility']
        source = encoded(ROOT/'examples/manuscript.md')
        assert [quote(source, s) for s in examine(report)] == QUOTES
        for name in FILES:
            text = (PROJECT/name).read_text('utf-8-sig')
            # A non-BMP math letter before the prose adds two UTF-16 code units.
            text = '% \U0001d6fc\n' + text
            (folder/name).write_bytes(text.replace('\n', '\r\n').encode('utf-8-sig'))
        shifted = project_check(folder)

    abstract = json.loads(run('examples/abstract.txt', '--profile', 'abstract',
                              '--abstract', 'combined', '--contexts'))
    examine(abstract)
    settings = abstract['settings']
    assert settings['profile'] == 'abstract' and settings['abstractMetric'] == 'combined'
    research = abstract['research']
    assert research['summary']['assessed'] == 129 and len(research['windows']) == 1
    contexts = research['windows'][0]['contexts']
    assert contexts['complete'] and contexts['method'] == 'rank' and len(contexts['rows']) == 5
    print('CLI examples verified. Figure 2a, two conflicts, five abstract contexts,',
          '65 source ranges (63 existing plus 2 new) and', shifted, 'in a BOM/CRLF copy with non-BMP comments.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions to run the coordinate checks.')
    check()
