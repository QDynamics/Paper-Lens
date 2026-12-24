"""Prepare and score full scientific abstracts for a predeclared transfer comparison."""
import argparse, json, gzip, subprocess, tempfile, math
from pathlib import Path
from collections import Counter
from field_input import BASE,RECEIPT,PIN,sha,TASKS,regenerate,content,dh,read
from instrument_score import append_scores
from instrument_eval import CLASSIFIERS, OFFSETS
from measure import HERE,ROOT,load
from matched import save,fingerprint

NAME='fields'
FRAME=BASE/'windows.json'
LEDGER=BASE/'scores.json.gz'
CODES=['lib/structure.js','lib/prose.js','lib/signals.js','lib/detect.js','lib/phrasing.js','lib/abstract-language.json',
       'lib/physics-guard.json','lib/budgets.json','research/v2/field-windows.cjs','research/v2/field-overlap.cjs']

def prompt(paper,kind):
    return '1' if int(sha('field-prompt:'+paper+':'+kind)[0],16)<8 else '4'

def parsed(d):
    sample=regenerate(d)
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g:
        for r,raw in content(d,sample):
            x=dict(paper=r['paper'],calibration=r['part']=='cal',raw=raw)
            f.write(json.dumps(x,separators=(',',':')).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'field-windows.cjs')],stdin=f,stdout=g,check=True)
        g.seek(0)
        index={r['paper']:r for r in sample}
        labels=set()
        for line in g:
            entry=json.loads(line)
            r=index[entry['paper']]
            assert entry['paper'] not in labels
            labels.add(entry['paper'])
            for name,window in entry['panels'].items():
                chosen=name=='original' or any(name==task+prompt(r['paper'],task) for task in TASKS)
                yield dict(id=r['paper']+'-'+name,paper=r['paper'],name=name,chosen=chosen,
                           role='abstract',group=r['group'],part=r['part'],**window)
        assert set(index)==labels

def prepare(d,verify):
    folder=d/NAME
    folder.mkdir(exist_ok=True)
    path=folder/'windows.jsonl'
    good=[];excluded=[]
    for x in parsed(d):
        if 'skip' in x:excluded.append(x)
        else:good.append(x)
    assert len({r['id'] for r in good+excluded})==len(good)+len(excluded)
    windows=[dict(id=v['id'],text=v['text']) for v in good]
    if path.exists() or verify:assert load(path)==windows
    else:
        with path.open('x',encoding='utf8',newline='\n') as f:
            for r in windows:f.write(json.dumps(r)+'\n')
    raw=dict(unavailable=excluded,rows=[{k:v for k,v in r.items() if k!='text'} for r in good])
    m=dict(selection=dh(RECEIPT),sources=dh(PIN),algorithms={name:dh(ROOT/name) for name in CODES},
       retained=len(good),skips=dict(Counter(r['skip'] for r in excluded)),inputs=fingerprint(raw),
       texts=fingerprint([(s['id'],s['hash']) for s in good]))
    save(FRAME,m,verify)
    save(folder/'prepared.json',raw,verify)
    print('Prepared',m['retained'],'summary',m['skips'],m['texts'])

def verify_inputs():
    info=read(FRAME)
    assert info['selection']==dh(RECEIPT) and info['sources']==dh(PIN)
    assert info['algorithms']=={path:dh(ROOT/path) for path in CODES}
    return info

def score(d,verify):
    frame=verify_inputs()
    meta=read(d/NAME/'prepared.json')
    assert fingerprint(meta)==frame['inputs']
    for r,t in zip(meta['rows'],load(d/NAME/'windows.jsonl'),strict=True):
        assert r['id']==t['id'] and r['hash']==sha(t['text'])
        r['text']=t['text']
    append_scores(d,NAME,meta['rows'])
    assert not any('text' in v for v in meta['rows'])
    if verify or LEDGER.exists():
        assert json.loads(gzip.decompress(LEDGER.read_bytes()))==meta
    else:
        raw=json.dumps(meta,allow_nan=False,separators=(',',':')).encode()
        with LEDGER.open('xb') as f:f.write(gzip.compress(raw,mtime=0))
    print('Score archive',dh(LEDGER))

def cached():
    frame=verify_inputs()
    raw=json.loads(gzip.decompress(LEDGER.read_bytes()))
    assert len(raw['rows'])==frame['retained']
    assert fingerprint([(v['id'],v['hash']) for v in raw['rows']])==frame['texts']
    prepared=dict(unavailable=raw['unavailable'],rows=[])
    for r in raw['rows']:
        prepared['rows'].append({k:v for k,v in r.items() if k not in (*CLASSIFIERS,'values')})
        assert 80<=r['n']<=360 and 'text' not in r
        for m in CLASSIFIERS:
            z=r[m]
            assert type(z['clipped']) is bool
            assert abs(z['margin']-max(v-u for u,v in zip(OFFSETS[m],z['raw'],strict=True)))<1e-8
            if not z['clipped']:r['values'][m]=z['margin']
        assert all(math.isfinite(v) for v in r['values'].values())
    assert frame['inputs']==fingerprint(prepared)
    return raw

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.prepare:prepare(a.cache,a.check)
    else:score(a.cache,a.check)
