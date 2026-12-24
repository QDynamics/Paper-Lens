"""Test note-draft similarity on unmodified revision inputs. Store no manuscript text."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import re
import subprocess
from pathlib import Path
import numpy as np
from measure import HERE, ROOT, rate, auc, load
from editing import arxiv, digest
from paste_extract import selected, BATCHES, encode
from instrument_select import packages
from instrument_lock import lock
from new_revision_drafts import group
from new_revision_input import verify_inputs

LEDGER = HERE / 'notes-transfer.jsonl.gz'
RESULT = HERE / 'notes-results.json'
BUDGETS = ['p05', 'p01']
CHANNELS = ['note', 'rank', 'combined']
REPS = 2000
SOURCES = ['notes-transfer.cjs', 'paste_extract.py', 'new_revision_drafts.py',
    'measurement/control-scores.json', 'measurement/assignment.json', 'measurement/draft-lock.json',
    'quantum-revisions/inputs.json', 'quantum-revisions/locked.json', 'matched-drafts.json',
    'results/editing-scores.jsonl.gz', 'results/raw-scores.jsonl.gz']
CORE = ['manuscript.js','journal.js','structure.js','prose.js','signals.js','abstract-scan.js',
    'note-comparison.js','note-pattern.js','note-reference.json','abstract-language.json',
    'physics-guard.json','budgets.json']

def read(name):
    return json.loads((HERE/name).read_bytes())

def stamp():
    files = [HERE/name for name in SOURCES] + [ROOT/'lib'/name for name in CORE]
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

def phrases(t):
    words = re.findall('[a-z]+', t.lower())
    for i in range(len(words)-17):
        yield ' '.join(words[i:i+18])

def reference(cache):
    # Same input hashes and pilot choice as note-fit.cjs. Include the two other roles.
    controls = read('measurement/control-scores.json')
    hashes = {v['hash'] for section in controls.values() for v in section['early']}
    design = {row['paper'] for section in controls.values() for row in section['early']}
    passages = {}
    for r in load(cache/'temporal'/'windows.jsonl'):
        h = digest(r['text'])
        if h in hashes:
            passages[h] = r['text']
    assert passages.keys() == hashes
    old = read('matched-drafts.json')
    pilot = {r['id']:r['text'] for r in load(cache/'matched-study'/'windows.jsonl')}
    assert len(old)==40 and not design.intersection(x['paper'] for x in old)
    pilot_hashes = []
    for paper in old:
        design.add(paper['paper'])
        for role in ('abstract','introduction','figure'):
            path = 'app' if role=='abstract' else 'equal'
            for arm in ('original','generated'):
                s = pilot['-'.join((paper['paper'],role,arm,path))]
                h = digest(s)
                passages[h] = s
                pilot_hashes.append(h)
    summary = dict(calibration=len(hashes), development=len(pilot_hashes), papers=len(design),
        digests=digest('\n'.join(sorted(passages))), slices=18)
    return summary, set(passages), set(word for s in passages.values() for word in phrases(s)), design

def collect(cache):
    raw, papers = {}, {}
    def add(key,paper,text):
        assert key not in raw and text.strip()
        raw[key] = text
        papers[key] = paper
    refs, pairs = selected()
    for r in arxiv(cache,{}):
        key = r['paper']+'-'+r['origin']+'-abstract-0'
        if key in refs:
            assert digest(r['text']) == refs[key]['rawHash']
            add(digest(key), digest(r['paper']), r['text'])
    assert {digest(k) for k in refs} == raw.keys()
    panels = {'gen-'+k:[list(map(digest,x)) for x in v] for k,v in pairs.items()}
    panels['same-session'] = []
    for (meta,original),draft in zip(packages(cache),lock(),strict=True):
        p = meta['paper']
        assert p == draft['paper']
        key = digest(p)+'/abstract/'
        add(key+'original',digest(p),original['abstract'])
        add(key+'draft',digest(p),draft['abstract'])
        panels['same-session'].append([key+'original',key+'draft'])
    panels['versions'] = []
    panels['quantum'] = []
    for proof,(r,forms,_) in zip(verify_inputs(),group(cache),strict=True):
        assert r['number'] == proof['number']
        prefix = f"qt-{r['number']:03}-"
        for side,text in forms.items():
            stored = proof['fields'][side]
            if 'skip' not in stored:
                assert digest(text)==stored['rawTextHash']
            add(prefix+side,digest(r['code']),text)
        panels['versions'].append([prefix+'initial',prefix+'original'])
        if 'light' in forms:
            panels['quantum'].append([prefix+'original',prefix+'light',prefix+'rewrite'])
    return raw, papers, panels

def record(cache):
    raw,papers,panels = collect(cache)
    info,source,words,prior = reference(cache)
    ids = {digest(v) for v in prior}
    header = dict(schema='paper-lens-notes-transfer/1', files=stamp(), panels=panels, reference=info)
    rows = [encode(header)]
    keys = sorted(raw)
    for start in range(0,len(keys),240):
        chunk = keys[start:start+240]
        stdin = b''.join(encode(dict(key=k,text=raw[k])) for k in chunk)
        proc = subprocess.run(['node', str(HERE/'notes-transfer.cjs')], cwd=ROOT, input=stdin,
                              stdout=subprocess.PIPE, check=True)
        for line,k in zip(proc.stdout.splitlines(),chunk,strict=True):
            z = json.loads(line)
            assert z['key']==k and z['hash']==digest(raw[k])
            z['paper'] = papers[k]
            z['match'] = dict(exact=z['hash'] in source or z.get('input') in source,
                              phrase=any(w in words for w in phrases(raw[k])),
                              sharedID=z['paper'] in ids)
            rows.append(encode(z))
        print('Abstracts checked',len(rows)-1,'of',len(keys),flush=True)
    return b''.join(rows)

def validate(raw):
    first,*lines = raw.splitlines()
    header = json.loads(first)
    assert header['schema']=='paper-lens-notes-transfer/1' and header['files']==stamp()
    rows = {}
    for line in lines:
        x = json.loads(line)
        assert x['key'] not in rows
        assert set(x['match'])=={'exact','phrase','sharedID'}
        assert ('noteHit' in x)==(x['note']=='ready')
        if x['state']=='ready':
            assert x['windows']==1 and 120<=x['n']<=260
            assert len(x['hash'])==len(x['paper'])==len(x['input'])==64
            for b in BUDGETS:
                assert set(x[b])==set(CHANNELS)
                for m,v in x[b].items():
                    assert v['raw']==x['p05'][m]['raw'] and v['hit']==(v['raw']>v['cut'])
                    assert x['p05'][m]['cut']<=x['p01'][m]['cut']
                assert x['noteHit'][b]==x[b]['note']['hit']
        else:
            assert all(b not in x for b in BUDGETS)
        rows[x['key']] = x
    panels = header['panels']
    expected = {'gen-'+k:v for k,v in BATCHES.items()}
    expected.update({'versions':115,'quantum':60,'same-session':60})
    assert {k:len(v) for k,v in panels.items()}==expected
    assert {key for groups in panels.values() for keys in groups for key in keys} == rows.keys()
    for name,groups in panels.items():
        assert len({rows[keys[0]]['paper'] for keys in groups})==len(groups)
        for keys in groups:
            assert len(keys)==(3 if name=='quantum' else 2)
            assert len({rows[k]['paper'] for k in keys})==1
    assert [v[1] for v in panels['versions'][:60]]==[v[0] for v in panels['quantum']]
    blocked = {r['paper'] for r in rows.values() if any(r['match'].values())}
    return header, rows, blocked

def count(r, mask):
    n = len(mask)
    words = sum(x['n'] for x in r)
    return dict(rate=rate(int(mask.sum()),n), words=words, perK=1000*int(mask.sum())/words)

def bounds(value,draws):
    return [float(value),*np.quantile(draws,[.025,.975]).tolist()]

def one_side(arm,draws):
    n = len(arm)
    out = {}
    for b in BUDGETS:
        masks = {m:np.asarray([int(r[b][m]['hit']) for r in arm]) for m in CHANNELS}
        readings = out[b] = {}
        for m,s in masks.items():
            readings[m] = count(arm,s)
            cuts = set(r[b][m]['cut'] for r in arm)
            assert len(cuts)==1
            readings[m]['threshold'] = next(iter(cuts))
            if m=='note':
                continue
            diff = masks['note']-s
            readings[m].update(onlyNote=int((diff>0).sum()),onlyMain=int((diff<0).sum()),
                both=int((masks['note']*s).sum()), delta=bounds(diff.mean(),diff[draws].mean(axis=1)))
    return out

def compare(name, groups, names):
    total = len(groups)
    usable = [g for g in groups if all(x['state']=='ready' for x in g)]
    assert all(len(g)==len(names) for g in groups)
    population = {}
    for i,label in enumerate(names):
        side = [g[i] for g in groups]
        assessable = [x for x in side if x['note']=='ready']
        population[label] = dict(offered=total,states=dict(Counter(x['state'] for x in side)),
            eligible=len(assessable),hits={b:rate(sum(x['noteHit'][b] for x in assessable),len(assessable)) for b in BUDGETS})
    n = len(usable)
    out = dict(population=population,n=n,skipped=total-n)
    if not n:
        return out
    seed = int(digest('notes-transfer/1/'+name)[:16],16)
    draws = np.random.default_rng(seed).integers(n,size=(REPS,n))
    out['seed'] = str(seed)
    results = out['joint'] = {}
    for i,label in enumerate(names):
        results[label] = one_side([g[i] for g in usable],draws)
        if i==0:
            continue
        measures = results[label]['auc'] = {}
        for method in CHANNELS:
            a,v = [np.asarray([g[side]['p05'][method]['raw'] for g in usable]) for side in (0,i)]
            measures[method] = bounds(auc(a,v),[auc(a[ids],v[ids]) for ids in draws])
        for b in BUDGETS:
            d = np.array([int(g[i][b]['note']['hit'])-int(g[0][b]['note']['hit']) for g in usable])
            results[label][b]['pairedChange'] = dict(gained=int((d>0).sum()), lost=int((d<0).sum()),
                delta=bounds(d.mean(),d[draws].mean(axis=1)))
    return out

def evaluate(raw):
    header,rows,blocked = validate(raw)
    meta = dict(schema='paper-lens-notes-transfer-results/1', ledger=hashlib.sha256(raw).hexdigest(),
        code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), replicates=REPS,
        rows=len(rows), papers=len({x['paper'] for x in rows.values()}),reference=header['reference'],
        overlaps={k:sum(x['match'][k] for x in rows.values()) for k in ('exact','phrase','sharedID')},
        overlapPapers=len(blocked), panels={})
    for label,panel in header['panels'].items():
        arms = {'quantum':['original','light','rewrite'],'versions':['initial','original']}.get(label,['original','draft'])
        groups = [[rows[k] for k in v] for v in panel]
        out = meta['panels'][label] = compare(label,groups,arms)
        isolated = [g for g in groups if g[0]['paper'] not in blocked]
        if len(isolated)<len(groups):
            out['isolated'] = compare(label+'-separate',isolated,arms)
    return encode(meta)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,help='Reparse the unchanged public-data cache.')
    p.add_argument('--record',action='store_true',help='Write first results. Never overwrite an existing record.')
    a=p.parse_args()
    if not __debug__:p.error('Assertions required.')
    if a.record and not a.source:p.error('Recording requires the original source cache.')
    if a.record and (LEDGER.exists() or RESULT.exists()):raise FileExistsError('Existing evaluation')
    raw=record(a.source) if a.source else gzip.decompress(LEDGER.read_bytes())
    result=evaluate(raw)
    if a.record:
        with LEDGER.open('xb') as f:f.write(gzip.compress(raw,mtime=0))
        with RESULT.open('xb') as f:f.write(result)
    assert gzip.decompress(LEDGER.read_bytes())==raw
    assert RESULT.read_bytes()==result
    print('Verified',json.loads(result)['rows'],'inputs',hashlib.sha256(result).hexdigest())

if __name__=='__main__':
    main()
