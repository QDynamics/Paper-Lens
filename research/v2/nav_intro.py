"""Does the paper state an aim or name earlier work? Compare retrieval with MuLMS-AZ."""
from pathlib import Path
from collections import defaultdict,Counter
import argparse,re,json,subprocess,xml.etree.ElementTree as ET
from nav_sources import BASE,LEDGER,ROOT,HERE,read,save,dh,meta,corpus
from fresh_input import codeunits
from matched import fingerprint
TAGS={'purpose':'Motivation','prior':'Background_PriorWork'}
METHODS=['reader','explicit','context','late','strict','anchored']
CODE=['lib/'+k+'.js' for k in ('reading','reading-links','science','structure','typesetting','purpose')]
CODE+=['research/v2/'+k for k in ['nav-intro.cjs','nav_sources.py','nav_intro.py']]
def code():return {k:dh(ROOT/k) for k in CODE}
def filepath(split):return BASE/('intro-scope-'+split+'.json')
def field(x):return x.tag.split('}')[-1]
def coord(x):return int(x.get('begin')),int(x.get('end'))
def text(u,x):return u[x[0]*2:x[1]*2].decode('utf-16-le')
def match(u,source,ranges):
    first=text(u,source)
    total=sum(c.isalnum() for c in first)
    if not total:return None
    found=[]
    for i,y in enumerate(ranges):
        p,q=max(source[0],y[0]),min(source[1],y[1])
        if q<=p:continue
        same=sum(c.isalnum() for c in text(u,(p,q)))
        if 2*same>=total and 2*same>=sum(c.isalnum() for c in text(u,y)):
            found.append((i,same))
    return max(found,key=lambda r:r[1])[0] if found else None
def sample(z,doc):
    article=doc['name']
    tree=ET.fromstring(z.read('mulms_corpus/xmi/'+article+'.xmi'))
    u=next(x.get('sofaString') for x in tree if field(x)=='Sofa').encode('utf-16-le')
    spans=sorted({coord(x) for x in tree if field(x)=='Sentence'})
    tags=defaultdict(set)
    moves=Counter()
    for s in tree:
        if field(s)!='MatSci_Sentence':continue
        label=s.get('StructureInformation') or s.get('ContentInformation')
        key=coord(s)
        if key not in spans:
            i=match(u,key,spans)
            if i is None:
                moves['unmapped']+=1
                if label in TAGS.values():moves['unmappedTarget']+=1
                continue
            key=spans[i];moves['overlap']+=1
        tags[key].add(label)
    heads=[i for i,k in enumerate(spans) if 'Heading' in tags[k]]
    item=dict(id=article,split=doc['set'],area=doc['category'],alignment=moves)
    starts=[i for i in heads if re.fullmatch(r'[\s\dIi.\u25a0#]*Introduction[\s.:]*',text(u,spans[i]),re.I)]
    if not starts:return dict(item,excluded='heading')
    lo=starts[0]+1;hi=next((i for i in heads if i>=lo),len(spans))
    # Check the text under study. One excluded document contains a nested
    # one-character span far outside any introduction.
    relevant=spans[lo:hi]
    assert all(x[1]<=y[0] for x,y in zip(relevant,relevant[1:]))
    rows=[];source=''
    for k in spans[lo:hi]:
        s=' '.join(text(u,k).split())
        if not s:continue
        if source:source+=' '
        a=codeunits(source)
        source+=s
        rows.append(dict(begin=a,end=a+codeunits(s),y=[key for key,v in TAGS.items() if v in tags[k]]))
    if not rows:return dict(item,excluded='empty')
    return dict(item,rows=rows,text=source,digest=fingerprint(source),bounds=[lo,hi])
def records(d,split):
    with corpus(d) as z:
        for doc in meta(z):
            if doc['set'].startswith(split):yield sample(z,doc)
def run(d,split):
    rows=list(records(d,split))
    if split!='train':
        def sets(part):
            for row in records(d,part):
                t=re.findall('[a-z0-9]+',row.get('text','').lower())
                for i in range(len(t)-17):yield tuple(t[i:i+18])
        other=set(sets('train'))
        if split=='test':other.update(sets('dev'))
        assert not set(sets(split))&other
    lines=[]
    for r in rows:
        if 'text' in r:lines.append(json.dumps(dict(text=r['text'],marks=[[x['begin'],x['end']] for x in r['rows']])))
    q=subprocess.run(['node',str(HERE/'nav-intro.cjs')],input=('\n'.join(lines)+'\n').encode(),capture_output=True)
    if q.returncode:raise RuntimeError(q.stderr.decode(errors='replace')[:1500])
    for item,info in zip([r for r in rows if 'text' in r],map(json.loads,q.stdout.splitlines()),strict=True):
        source=item.pop('text').encode('utf-16-le')
        ranges=[(x['begin'],x['end']) for x in item['rows']]
        for key,view in info.items():
            view['aligned']=[match(source,x,ranges) for x in view['ranges']]
        item.update(info)
    return rows
def decision(v,role,method,kind):
    yes={i for i,r in enumerate(v['rows']) if role in r['y']}
    predicted=[v[kind]['aligned'][i] for i in v[kind]['ranking'][method][role][:3]]
    return dict(n=len(yes),top=bool(predicted and predicted[0] in yes),
        three=any(i in yes for i in predicted),offered=len(predicted),ranks=predicted)
def count(rows,role,method,kind):
    ds=[decision(v,role,method,kind) for v in rows if 'rows' in v]
    return dict(n=len(ds),answer=sum(bool(v['n']) for v in ds),
     top=sum(v['top'] for v in ds),hits=sum(v['three'] for v in ds),
     abstained=sum(not v['offered'] and not v['n'] for v in ds),allBlank=sum(not v['offered'] for v in ds),
     unanswered=sum(not v['n'] for v in ds))
def summarize(rows):
    return {k:{m:{r:count(rows,r,m,k) for r in TAGS} for m in METHODS} for k in ('gold','app')}
def rank(record):
    return tuple(sum(x[k] for x in record.values()) for k in ('top','abstained','hits'))
def choose(scores):
    # First prefer improvements to the two primary outcomes. Do not select on the test split.
    result=scores['app']
    a,b,_=rank(result['reader'])
    pool=[m for m in METHODS[1:] if rank(result[m])[0]>=a and rank(result[m])[1]>=b]
    return max(pool,key=lambda m:rank(result[m])) if pool else 'reader'
def inspect(split,folder=None,check=False,pilot=False):
    dest=filepath(split)
    prev={'dev':'train','test':'dev'}.get(split)
    if prev:
        ref=read(filepath(prev))
        assert ref['code']==code() and ref['input']==dh(LEDGER)
    rows=run(folder,split) if folder else read(dest)['rows']
    assert len(rows)==(36 if split=='train' else 7)
    scores=summarize(rows)
    sel=choose(scores) if split!='test' else ref['selected']
    a,b,_=rank(scores['app']['reader']);x,y,_=rank(scores['app'][sel])
    data=dict(split=split,code=code(),input=dh(LEDGER),previous=dh(filepath(prev)) if prev else None,
              rows=rows,scores=scores,selected=sel,release=x>a and y>=b)
    if split in ('train','dev'):
        original=read(BASE/('intro-'+split+'.json'))
        for k in ('rows','scores','selected','release'):assert data[k]==original[k]
        assert all(v==original['code'][k] for k,v in data['code'].items() if k!='research/v2/nav_intro.py')
    if not pilot:save(dest,data,check)
    print(split,len([x for x in rows if 'rows' in x]),sel,data['release'],[(m,rank(v)) for m,v in scores['app'].items()])
    print(scores['app']['reader'],scores['app'][sel])
    return data
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('split',choices=['train','dev','test']);p.add_argument('cache',type=Path,nargs='?')
    p.add_argument('--check',action='store_true');p.add_argument('--pilot',action='store_true')
    a=p.parse_args();assert not a.pilot or a.split=='train'
    inspect(a.split,a.cache,a.check,a.pilot)
