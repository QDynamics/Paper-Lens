"""Count presence on the two sides of a replacement. Only train/derive may contribute."""
import argparse,subprocess,json,tempfile,math
from pathlib import Path
from collections import defaultdict,Counter
from scan_input import ROOT,BASE,HERE,PANEL,validate,dh,save,load
from scan_prepare import INPUTS,records,NAME,sha,read,install
WORDS=BASE/'words.json'
SOURCE=BASE/'word-scores.jsonl.gz'
FILES=['lib/phrasing.js','lib/contrast.js','lib/cross-reference.json','lib/body-statistics.json',
       'research/v2/paragraph-stat.cjs','research/v2/scan-stat.cjs','research/v2/scan_words.py']
def fit(d,check):
    group={k:v['id'] for v in validate() if v['group']=='derive' and v['reason']=='ok' for k in v['pairs']}
    by=defaultdict(lambda:[set(),set()]);keys=[]
    sizes=[0,0];terms=defaultdict(Counter)
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        for row in load(d):
            if row['pair'] not in group:continue
            assert row['group']=='derive'
            r=row['views']['neutral']
            for a,b,x,y in r['changes']:
                for k,t in enumerate([r['original'][x:y],r['mixed'][a:b]]):
                    f.write(json.dumps(t).encode()+b'\n')
                    keys.append((group[row['pair']],k))
        f.seek(0)
        subprocess.run(['node',str(HERE/'scan-stat.cjs'),'counts'],stdin=f,stdout=out,check=True)
        out.seek(0)
        for (i,k),(n,words) in zip(keys,map(json.loads,out),strict=True):
            sizes[k]+=n
            by[i][k].update(words)
    assert len(by)==300
    for x,y in by.values():
        for word in x|y:terms[word][(word in x,word in y)]+=1
    scores={};details={}
    for term,r in sorted(terms.items()):
        if sum(r.values())<12:continue
        h,a,b=r[True,False],r[False,True],r[True,True]
        # Smooth toward equal frequencies and downweight commonly shared items.
        scores[term]=round((a-h)/(a+h+b+12),8)
        details[term]=[h,a,b]
    blob=dict(source=dh(PANEL),methods={p:dh(ROOT/p) for p in FILES},articles=len(by),records=len(group),
              spans=len(keys)//2,words=sizes,counts=details,weights=scores)
    save(WORDS,blob,check)
    print('Frequency comparison',len(scores),len(group),sizes,dh(WORDS))
def score(d,check):
    if check:assert SOURCE.exists()
    with (d/NAME/'windows.jsonl').open('rb') as f,tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as data:
        subprocess.run(['node',str(HERE/'scan-stat.cjs'),str(WORDS)],stdin=f,stdout=out,check=True)
        out.seek(0);f.seek(0)
        n=0
        for i,(x,y) in enumerate(zip(map(json.loads,f),map(json.loads,out),strict=True)):
            assert x['id']==y['id']=='p'+str(i)
            for k in ['contrast','cross','paired']:assert math.isfinite(y[k])
            y['hash']=sha(x['text'])
            data.write(json.dumps(y,separators=(',',':')).encode()+b'\n')
            n+=1
        assert n==read(INPUTS)['rows']
        install(data,SOURCE,True)
    print('Portable scan',n,dh(SOURCE))
def validate_words():
    x=read(WORDS)
    assert x['source']==dh(PANEL) and x['methods']=={p:dh(ROOT/p) for p in FILES}
    assert x['articles']==300 and x['counts'].keys()==x['weights'].keys()
    for term,(h,a,b) in x['counts'].items():
        assert h+a+b>=12 and x['weights'][term]==round((a-h)/(a+h+b+12),8)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path);p.add_argument('--check',action='store_true')
    a=p.parse_args();fit(a.cache,a.check);validate_words();score(a.cache,a.check)
