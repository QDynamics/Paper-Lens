"""Describe the average direction of within-paper changes on the derivation subset only."""
import argparse,hashlib,json,math,subprocess,tempfile
from collections import Counter,defaultdict
from fresh_windows import HERE,ROOT,BASE,PART,FRAME,Path,validate,records,read,sha,save,dh,install,ordered
WEIGHTS=BASE/'wording.json'
SPEC=BASE/'direction.json'
MARGINS=BASE/'wording.jsonl.gz'
CODES=['lib/note-pattern.js','lib/structure.js','research/v2/fresh-pattern.cjs','research/v2/fresh_direction.py']
def pins():return {k:dh(ROOT/k) for k in CODES}
def assign(rows):
    papers=defaultdict(list)
    for r in rows:
        if r['group']!='derive' or not r['included']:continue
        h,g=r['paragraphs'][1:3]
        if 'skip' in h or 'skip' in g:continue
        papers[r['article']].append((r['venue'],h['tidy'],g['tidy']))
    return papers
def extract(folder,slots):
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        ids=[]
        for i,data in enumerate(records(folder/'windows.jsonl')):
            if i not in slots:continue
            assert data['id']=='p'+str(i)
            ids.append((i,sha(data['text'])))
            f.write(json.dumps(data).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'fresh-pattern.cjs')],stdin=f,stdout=out,check=True)
        out.seek(0)
        output={}
        for (i,h),x in zip(ids,map(json.loads,out),strict=True):
            assert x['id']=='p'+str(i) and h==x['hash']
            output[i]=dict(x['x'])
        return output
def estimate(papers,values):
    # Do not give any paper more influence simply because it supplies more pairs.
    # Aggregate paired differences per article first. Require a common direction
    # in the three venues. Retain no names, numbers or multi-word source passages.
    moments=defaultdict(Counter)
    groups=Counter()
    total=len(papers)
    for paper,items in sorted(papers.items()):
        group=items[0][0]
        groups[group]+=1
        pairs=[(values[x],values[y]) for _,x,y in items]
        keys=set().union(*(set(a)|set(b) for a,b in pairs))
        for key in keys:
            v=moments[key]
            v['papers']+=1
            a=[x.get(key,0) for x,y in pairs];b=[y.get(key,0) for x,y in pairs]
            u=math.fsum(a)/len(a)
            t=math.fsum(b)/len(b)
            v['mean']+=u
            v['square']+=math.fsum(z*z for z in a)/len(pairs)
            delta=t-u
            v['delta']+=delta
            v['delta2']+=delta*delta
            v[group]+=delta
            v['changed']+=int(abs(delta)>1e-12)
    assert len(groups)==3
    output=[];reasons=Counter()
    for key,v in sorted(moments.items()):
        if v['papers']<20 or v['changed']<15:
            reasons['rare']+=1;continue
        mean=v['mean']/total
        diff=v['delta']/total
        if not all(diff*v[k]>0 for k in groups):
            reasons['reversal']+=1;continue
        strength=abs(v['delta'])/math.sqrt(v['delta2'])
        if strength<2:
            reasons['unstable']+=1;continue
        scale=math.sqrt(max(0,v['square']/total-mean**2)+(.20 if key.startswith('w/') else .45)**2)
        weight=diff/scale*(1-1/strength)
        if ' ' in key:weight*=.65
        if key.startswith('g/p/'):weight*=.5
        output.append([key,dict(mean=round(mean,12),scale=round(scale,12),delta=round(weight,12),papers=v['papers'])])
        reasons[key[0]]+=1
    return output,dict(papers=total,venues=groups,pairs=sum(map(len,papers.values())),features=len(moments),used=reasons)
def derive(d,check):
    rows=validate()
    papers=assign(rows)
    values=extract(d/PART,{z for items in papers.values() for _,x,y in items for z in (x,y)})
    weights,meta=estimate(papers,values)
    save(WEIGHTS,weights,check)
    info=dict(cohort=dh(FRAME),weights=dh(WEIGHTS),source=pins(),units=len(values),information=meta)
    save(SPEC,info,check)
    print(meta,dh(SPEC),flush=True)
def scores(d,check):
    if check:assert MARGINS.is_file()
    meta=read(SPEC)
    assert meta['weights']==dh(WEIGHTS) and meta['cohort']==dh(FRAME) and meta['source']==pins()
    source=d/PART/'windows.jsonl'
    sig=hashlib.sha256()
    n=0
    with tempfile.TemporaryFile() as output:
        with source.open('rb') as f:
            subprocess.run(['node',str(HERE/'fresh-pattern.cjs'),str(WEIGHTS)],stdin=f,stdout=output,check=True)
        output.seek(0)
        for z,src in zip(map(json.loads,output),records(source),strict=True):
            assert z['id']==src['id'] and z['hash']==sha(src['text'])
            assert abs(z['raw']-z['lexical']-z['grammar'])<1e-8
            sig.update((z['id']+' '+z['hash']+'\n').encode())
            n+=1
        assert sig.hexdigest()==read(FRAME)['ordered']
        install(output,MARGINS,True)
    print(n,dh(MARGINS))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    derive(a.cache,a.check)
    scores(a.cache,a.check)
