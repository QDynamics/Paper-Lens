"""Run claim checks. Labels and identities stay on the evaluation side."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
from collections import Counter
from argument_sources import split
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DEST=HERE/'argument'
PRE=DEST/'pilot.json'
LOCK=DEST/'rule.json'
DATA=DEST/'claims.jsonl.gz'
SAMPLE=DEST/'sample.json'
LABELS=DEST/'labels.csv'
FILES=('lib/claim-strength.js','lib/claim-match.js','lib/prose.js','lib/revision.js','lib/structure.js',
       'research/v2/claim-score.cjs','research/v2/argument_sources.py')
def sha(text):return hashlib.sha256(text.encode()).hexdigest()
def methods():return {k:sha((ROOT/k).read_text('utf8')) for k in FILES}
def read(p):return json.loads(p.read_bytes())
def save(p,obj,check=False):
    if check or p.exists():
        if read(p)!=obj:raise AssertionError(p)
    else:
        p.parent.mkdir(exist_ok=True,parents=True)
        with p.open('xb') as f:f.write((json.dumps(obj,sort_keys=True,indent=1,ensure_ascii=False)+'\n').encode())
def measurement(d,part):
    data,_=split(d,'press')
    for r in data[part]:
        a,b=r['abstract_strength'],r['press_release_strength']
        assert r['exaggeration_label']==('exaggerates' if b>a else 'downplays' if b<a else 'same')
        yield dict(id=sha(r['original_file_id']),version=part,x=r['abstract_conclusion'],
                   y=r['press_release_conclusion'],press=True),dict(truth=b>a,strengths=[a,b])
def natural(d):
    from new_revision_drafts import group
    from timeline_prepare import chosen
    for r,raw,_ in group(d):
        for name in ['original','light','rewrite']:
            if name in raw:
                yield dict(id=r['code'],version={'original':'B','light':'L','rewrite':'R'}[name],
                           x=raw['initial'],y=raw[name]),dict(number=r['number'])
    for x,doc in chosen(d):
        yield dict(id=x['code'],version='archive',x=doc['initial'],y=doc['original']),dict(part=x['part'])
def encode(r):
    return json.dumps(r,sort_keys=True,separators=(',',':')).encode()+b'\n'
def apply(inputs):
    data=list(inputs)
    raw=b''.join(encode(x) for x,_ in data)
    rows=subprocess.check_output(['node',str(HERE/'claim-score.cjs')],input=raw)
    result=[]
    for line,(x,y) in zip(rows.splitlines(),data,strict=True):
        z=json.loads(line)
        assert z['source']==sha(x['x']) and z['draft']==sha(x['y']) and z['id']==x['id'] and z['version']==x['version']
        assert set(z).isdisjoint(y)
        result.append({**z,**y})
    return result
def quick(rows):
    for k in ('afterOnly','priorCheck','givenPair','matchedCause'):
        print(k,Counter((r['truth'],r[k]) for r in rows))
    print('sentences matched',sum(r['counts']['compared'] for r in rows))
def sample(rows):
    groups={False:[],True:[]}
    for r in rows:
        if r['version']=='archive' and r['part']!='cal' or r['version']=='B' and r['number']>60:
            groups[bool(r['claims'])].append(r['id'])
    ids=[]
    for key,items in groups.items():
        ids.extend(sorted(items,key=lambda x:sha('review30'+x))[:40 if key else 20])
    assert len(ids)==len(set(ids))
    return sorted(ids,key=lambda x:sha('mixed30'+x))
def show(d,first,last):
    s=read(SAMPLE)
    assert 1<=first<=last<=len(s)
    subset=s[first-1:last]
    pairs={r['id']:r for r,_ in natural(d) if r['id'] in subset}
    for i,id in enumerate(subset,first):
        r=pairs[id]
        print(i,'A',r['x'],'\nB',r['y'])
def cached():
    assert methods()==read(LOCK)['methods']
    rows=[json.loads(line) for line in gzip.open(DATA,'rb')]
    assert Counter(r['version'] for r in rows)==dict(train=100,test=563,archive=1716,B=115,L=60,R=60)
    assert len({(r['id'],r['version']) for r in rows})==len(rows)
    assert sha(b''.join(encode(x) for x in rows if x['version']=='train').decode())==read(LOCK)['train']
    assert read(SAMPLE)==sample(rows)
    return rows
def main(a):
    if a.mode=='cached':
        print('cached',len(cached()))
        return
    if a.mode=='review':
        show(a.d,*a.show)
        return
    train=apply(measurement(a.d,'train'))
    quick(train)
    if a.mode=='pilot':
        save(PRE,dict(methods=methods(),rows=train),a.check)
    elif a.mode=='freeze':
        save(LOCK,dict(methods=methods(),train=sha(b''.join(encode(x) for x in train).decode())),a.check)
    elif a.mode=='run':
        assert methods()==read(LOCK)['methods']
        rows=train+apply(measurement(a.d,'test'))+apply(natural(a.d))
        buf=b''.join(encode(r) for r in rows)
        if a.check or DATA.exists():
            assert gzip.decompress(DATA.read_bytes())==buf
        else:
            with DATA.open('xb') as f:f.write(gzip.compress(buf,mtime=0))
        save(SAMPLE,sample(rows),a.check)
        print('cases',len(cached()),'review',len(read(SAMPLE)))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['pilot','dev','freeze','run','review','cached'])
    p.add_argument('d',nargs='?',type=Path)
    p.add_argument('--show',nargs=2,type=int)
    p.add_argument('--check',action='store_true')
    main(p.parse_args())
