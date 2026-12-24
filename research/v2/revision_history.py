"""Historic author changes and archived labels. Show no positive results at calibration time."""
from pathlib import Path
from collections import Counter
import argparse,gzip,json,math,tempfile,subprocess
from authors import source,key,normalize,manual
from editing import digest
from measure import HERE,ROOT
from conditions_sources import DIR
from inspection_study import dh,read
from matched import save,fingerprint

RECORD=DIR/'history-changes.json.gz'
REFERENCE=DIR/'history-cuts.json'
ENGINES=('newOnly','paired','amount')
BUDGET={'p05':.05,'p01':.01}

def inputs(d):
    for split,paper,item in source(d):
        links=sorted(set(map(tuple,manual(item))))
        old=Counter(x for x,_ in links)
        new=Counter(y for _,y in links)
        code=digest('revision-author:'+paper)
        for a,b in links:
            if old[a]!=1 or new[b]!=1:continue
            x,y=[normalize(item[str(key(k)[0])][k]) for k in (a,b)]
            if not x or not y or x==y:continue
            # Pre-trim extreme rows for the transport. Final spans use the application tokenizer.
            if max(len(x),len(y))>5000:continue
            ident=digest('revision-author-pair:'+a+'-'+b)
            yield dict(id=ident,mode='author',part=split,paper=code,task='real-revision',order=ident,earlier=x,edited=y)
    texts={}
    path=d/'editing'/'windows.jsonl'
    with path.open('rb') as f:
        for line in f:
            v=json.loads(line)
            if v['set'] not in ('gen','apt') or v['size']!=0:continue
            if v['part']=='base' and v.get('clean') and not v.get('overlap'):
                texts[v['paper']]=v['text']
    with path.open('rb') as f:
        for line in f:
            v=json.loads(line)
            if v['set'] not in ('gen','apt') or v['part']!='edited' or v['size']!=0:continue
            if v['paper'] not in texts or v.get('overlap') or not v.get('clean'):continue
            ident=digest(v['id'])
            yield dict(id=ident,mode='archived',part=v['set'],paper=v['paper'],task=v['operation'],
                       order=digest('revision-version:'+ident),earlier=texts[v['paper']],edited=v['text'])

def run(d):
    meta={}
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as g:
        for case in inputs(d):
            row={k:case.pop(k) for k in ('earlier','edited')}
            assert case['id'] not in meta
            meta[case['id']]=case
            line=dict(mode=case['mode'],id=case['id'],**row)
            f.write(json.dumps(line,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
        print('Sentence and document candidates',Counter(r['part'] for r in meta.values()),flush=True)
        f.seek(0)
        subprocess.run(['node',str(HERE/'revision-language.cjs')],stdin=f,stdout=g,check=True)
        g.seek(0)
        data=[]
        for k,line in zip(meta,g,strict=True):
            r=json.loads(line)
            assert k==r['id']
            if 'order' in r:r['sentenceOrder']=r.pop('order')
            data.append({**meta[k],**r})
    return data

def collect(rows):
    pool=Counter();loss=Counter()
    choose={};used=set()
    train=[v for v in rows if v['part']=='train']
    other=[v for v in rows if v['part']!='train']
    for arr in (train,other):
        for v in sorted(arr,key=lambda r:r['order']):
            tag=v['part']+'/'+v['task']
            pool[tag]+=1
            if v.get('skip'):
                loss[tag+'/'+v['skip']]+=1
                continue
            key=(v['paper'],v['task'])
            if key in choose:
                loss[tag+'/same paper version']+=1
                continue
            if used.intersection(v['fragments']):
                loss[tag+'/overlap']+=1
                continue
            choose[key]=v
        if arr is train:
            for v in choose.values():used.update(v['fragments'])
    selected=list(choose.values())
    assert sum(pool.values())==len(selected)+sum(loss.values())
    return dict(count=dict(pool),drop=dict(loss),records=selected)

def derive(result):
    items=result['records']
    assert len(set((v['paper'],v['task']) for v in items))==len(items)
    cal=[v for v in items if v['part']=='train']
    cal_ids={r['paper'] for r in cal}
    blocked={p for v in cal for p in v['fragments']}
    for v in items:
        assert set(v['values'])==set(ENGINES)
        assert all(math.isfinite(x) for x in v['values'].values())
        if v['part']!='train':
            assert v['paper'] not in cal_ids and blocked.isdisjoint(v['fragments'])
    def limits(k):
        x=sorted((r['values'][k] for r in cal),reverse=True)
        return {b:x[math.floor(alpha*len(x))] for b,alpha in BUDGET.items()}
    return dict(n=len(cal),papers=fingerprint(sorted(cal_ids)),scores=fingerprint(items),
                code={s:dh(ROOT/s) for s in ['lib/signals.js','lib/phrasing.js','lib/revision.js',
                    'research/v2/revision-language.cjs','lib/abstract-language.json',
                    'lib/body-language.json','lib/cross-reference.json']},
                cuts={k:limits(k) for k in ENGINES})

def load_history():
    content=json.loads(gzip.decompress(RECORD.read_bytes()))
    assert read(REFERENCE)==derive(content)
    return content

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if not a.cache:
        if not a.check:p.error('Provide a public source cache or use --check')
        records=load_history()
    else:
        records=collect(run(a.cache))
        if a.check or RECORD.is_file():
            assert json.loads(gzip.decompress(RECORD.read_bytes()))==records
        else:
            blob=json.dumps(records,allow_nan=False,separators=(',',':')).encode()
            RECORD.write_bytes(gzip.compress(blob,mtime=0))
        save(REFERENCE,derive(records),a.check)
    print('Papers and tasks',Counter(r['part'] for r in records['records']))
    print('Historical cuts',dh(REFERENCE))

if __name__=='__main__':main()
