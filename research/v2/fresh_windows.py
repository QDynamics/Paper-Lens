"""Extract each paragraph separately. Do not pass its position or other metadata to a scorer."""
import argparse,tempfile,hashlib,subprocess,json
from collections import Counter
from fresh_input import HERE,ROOT,BASE,PANEL,PART,read,load,sha,save,dh,Path,records
from quarters import install
from paragraph_prepare import ordered
FRAME=BASE/'inputs.json'
UNITS=BASE/'units.jsonl.gz'
SCRIPTS=['lib/structure.js','lib/prose.js','lib/signals.js','research/v2/fresh_input.py',
         'research/v2/fresh_windows.py','research/v2/fresh-units.cjs','research/v2/field-overlap.cjs']
def signatures():return {x:dh(ROOT/x) for x in SCRIPTS}
def extract(texts):
    with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out:
        for t in texts:src.write(json.dumps(t,ensure_ascii=True).encode()+b'\n')
        src.seek(0)
        subprocess.run(['node',str(HERE/'fresh-units.cjs')],stdin=src,stdout=out,check=True)
        out.seek(0)
        yield from map(json.loads,out)
def prepare(d,verify):
    panel=read(PANEL)
    groups={v['article']:v for v in panel['articles']}
    folder=d/PART
    folder.mkdir(exist_ok=True)
    if verify:assert (folder/'windows.jsonl').exists() and UNITS.exists()
    docs=list(load(d))
    inputs=extract(t for item in docs for t in item['texts'])
    rows=[];contents={};skips=Counter()
    for r in docs:
        v=groups[r['article']]
        assert r['pair'] in v['records'] and r['group']==v['group']
        line=dict(article=v['sequence'],group=r['group'],venue=r['venue'],year=r['year'],included=v['included'],
                  pair=r['pair'],same=r['texts'][1]==r['texts'][2],paragraphs=[])
        for size in r['ranges']:
            item=next(inputs)
            assert size==item['length']
            if not item.get('skip'):
                for k in ('raw','tidy'):
                    raw=item.pop(k)
                    h=sha(raw)
                    if h in contents:assert raw==contents[h]
                    contents[h]=raw
                    item[k]=h
            skips[item.get('skip','kept')]+=1
            line['paragraphs'].append(item)
        rows.append(line)
    assert next(inputs,None) is None
    numbers=hashlib.sha256()
    slots={h:i for i,h in enumerate(sorted(contents))}
    with tempfile.TemporaryFile() as q,tempfile.TemporaryFile() as out:
        for h,i in slots.items():
            key='p'+str(i)
            numbers.update((key+' '+h+'\n').encode())
            q.write(json.dumps(dict(id=key,text=contents[h]),ensure_ascii=True,separators=(',',':')).encode()+b'\n')
        for r in rows:
            for e in r['paragraphs']:
                if 'skip' in e:continue
                for k in ('raw','tidy'):e[k]=slots[e[k]]
            out.write(json.dumps(r,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
        install(q,folder/'windows.jsonl')
        install(out,UNITS,True)
    stamp=dict(source=dh(PANEL),rows=len(slots),ordered=numbers.hexdigest(),requested=ordered(rows),
               scripts=signatures(),validity=skips,pairs=len(rows))
    save(FRAME,stamp,verify)
    print('Triples',len(rows),len(slots),skips,dh(FRAME))
def validate():
    p=read(PANEL);stamp=read(FRAME)
    assert stamp['source']==dh(PANEL) and stamp['scripts']==signatures()
    lines=list(records(UNITS))
    assert stamp['requested']==ordered(lines) and stamp['pairs']==len(lines)==9750
    for r in lines:
        meta=p['articles'][r['article']-1]
        assert r['pair'] in meta['records'] and all(meta[k]==r[k] for k in ('included','year','group','venue'))
        assert len(r['paragraphs'])==4
        for member in r['paragraphs']:
            if 'skip' in member:continue
            assert 0<=member['start']<member['end']<=member['length'] and 45<=member['n']<=360
            for k in ('raw','tidy'):assert 0<=member[k]<stamp['rows']
    return lines
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    prepare(args.cache,args.check)
