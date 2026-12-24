"""Can a figure reference be recovered after removing the number?"""
import gzip,hashlib,json,re,sys,subprocess
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter
import numpy as np
from physics import jats
from measure import OUT,HERE,rate,dump
from strict_eval import table

def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def mask(t):
    return re.sub(r'\b(?:fig(?:ure)?s?|tab(?:le)?s?)\.?\s*[s]?\d+(?:\s*\(?[a-z]\)?)?(?!\w)',' ',t,flags=re.I)
def letters(s):return len(re.findall(r'[A-Za-z]{2,}',s))
def extract(article,paper):
    root=article.find('body')
    if root is None:return None,'no body'
    parents={c:n for n in root.iter() for c in n}
    def omit(node):
        while node in parents:
            node=parents[node]
            if node.tag in ('fig','table-wrap','fn','caption','supplementary-material','table','td'):return True
        return False
    refs={}
    for p in root.iter('p'):
        if omit(p):continue
        links=set()
        for r in p.iter('xref'):
            if r.get('ref-type')=='fig':links.update(r.get('rid','').split())
        if len(links)==1:refs[p]=next(iter(links))
    for x in root.iter('xref'):
        x.text=' '
        for child in list(x):x.remove(child)
    caps={}
    for f in root.iter('fig'):
        if omit(f):continue
        cap=f.find('caption')
        tag=f.get('id')
        if cap is None or not tag:continue
        t=mask(' '.join(jats(s) for s in cap.iter() if s.tag in ('title','p')).strip())
        if letters(t)>=8 and t not in caps.values() and tag not in caps:caps[tag]=t
    keys=sorted(caps,key=lambda k:digest('caption:'+paper+':'+k))
    if len(keys)<3:return None,'few captions'
    eligible=[]
    for p,target in refs.items():
        if target not in caps:continue
        s=mask(jats(p))
        if letters(s)>=12:eligible.append((s,keys.index(target)))
    if not eligible:return None,'no reference'
    ordinal=min(range(len(eligible)),key=lambda i:digest('link:'+paper+':'+str(i)))
    query,answer=eligible[ordinal]
    return dict(paper=paper,answer=answer,ordinal=ordinal,targets=[caps[k] for k in keys],query=query),None

def inputs(d,part):
    rows={};drops=Counter()
    archive='strict' if part=='strict' else 'verified'
    manifest=table('strict-index.csv' if part=='strict' else 'physics-index.csv')
    with gzip.open(OUT/'paper-views.jsonl.gz') as f:views=[json.loads(line) for line in f]
    exclude={x['paper'] for x in views if x['part']==part and any(x['overlap'].values())}
    if part=='strict':
        exclude.update(x['paper'] for x in views if x['part'] in ('physics1','physics2'))
    for row in sorted(manifest,key=lambda x:x['paper']):
        if row['split']!=part:continue
        if row['status']!='ok':drops['source']+=1;continue
        paper=row['paper']
        if paper in exclude:drops['overlap']+=1;continue
        xml=(d/archive/'xml'/(paper+'.xml')).read_bytes()
        assert hashlib.sha256(xml).hexdigest()==row['sha256']
        r,why=extract(ET.fromstring(xml),paper)
        if why:drops[why]+=1;continue
        assert paper not in rows
        rows[paper]=r
    return list(rows.values()),dict(drops)
def measure(rows):
    def row(r):
        answer=r['answer']
        def top(items,k=1):return int(answer in items[:k])
        ids=lambda m:[x[0] for x in m]
        raw=ids(r['candidates'])
        visible=lambda m:ids([x for x in m if x[-1]])
        display=visible(r['candidates'])
        shown=visible(r['negative'])
        return [top(r['old']),top(r['old'],3),top(raw),top(raw,3),top(display),top(display,3),
                int(not display),int(bool(shown)),int(bool(display) and answer!=display[0])]
    cols=['base1','base3','new1','new3','shown1','shown3','abstain','withheld','wrong']
    values=np.array([row(r) for r in rows])
    result={k:rate(int(values[:,i].sum()),len(values)) for i,k in enumerate(cols)}
    result['random']=float(np.mean([1/r['n'] for r in rows]))
    def delta(baseline,key):
        x=values[:,cols.index(key)]-values[:,cols.index(baseline)]
        boot=x[np.random.default_rng(20261223).integers(len(x),size=(4000,len(x)))].mean(axis=1)
        return [float(x.mean()),*np.quantile(boot,[.025,.975]).tolist()]
    result['newGain']=delta('base1','new1')
    result['shownGain']=delta('base1','shown1')
    return result
def run(part,d):
    dest=OUT/('trace-'+part+'.json.gz')
    if d is None:
        payload=json.loads(gzip.decompress(dest.read_bytes()))
    else:
        inputs_,exclusion=inputs(d,part)
        lines=[json.dumps(x,ensure_ascii=True,separators=(',',':')) for x in inputs_]
        out=subprocess.run(['node',str(HERE/'trace.cjs')],input='\n'.join(lines).encode(),stdout=subprocess.PIPE,check=True)
        rows=[]
        for x,plain,result in zip(inputs_,lines,out.stdout.splitlines(),strict=True):
            rows.append(dict(paper=x['paper'],digest=digest(plain),n=len(x['targets']),answer=x['answer'],**json.loads(result)))
        payload=dict(exclusion=exclusion,rows=rows)
        assert part=='physics1' or len(rows)>100
        if dest.exists():assert json.loads(gzip.decompress(dest.read_bytes()))==payload
        else:dest.write_bytes(gzip.compress(json.dumps(payload,separators=(',',':')).encode(),mtime=0))
    summary=dict(groups=len(payload['rows']),drops=payload['exclusion'],metrics=measure(payload['rows']))
    print(part,summary['groups'],summary['drops'])
    for k,v in summary['metrics'].items():print(k,round(v[2] if len(v)==5 else v[0],4) if isinstance(v,list) else round(v,4))
    path=OUT/('trace-'+part+'.json')
    if path.exists() or d is None:assert json.loads(path.read_bytes())==summary
    else:dump(path,summary)
    def qualified(arr,n):
        return bool(n>=2 and arr and arr[0][1]>=3 and arr[0][2]>=2 and (len(arr)<2 or arr[0][3]>=3*arr[1][3]))
    rows=payload['rows']
    chosen=[r for r in rows if qualified(r['candidates'],r['n'])]
    hit=sum(r['candidates'][0][0]==r['answer'] for r in chosen)
    result=dict(shown=rate(len(chosen),len(rows)),precision=rate(hit,len(chosen)),recovered=rate(hit,len(rows)),
        withheld=rate(sum(qualified(r['negative'],r['n']-1) for r in rows),len(rows)))
    print('qualified',result)
    path=OUT/('trace-qualified-'+part+'.json')
    if path.exists() or d is None:assert json.loads(path.read_bytes())==result
    else:dump(path,result)
if __name__=='__main__':
    for part in sys.argv[2:]:run(part,None if sys.argv[1]=='--cached' else Path(sys.argv[1]))
