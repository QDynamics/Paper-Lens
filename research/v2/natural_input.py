"""§56. Corresponding sentences and annotated edits. No external code or raw text in the archive."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import json
import re
import subprocess
from tempfile import TemporaryFile

from alignment import pairs
from intent_input import annotations, file as intent_file, origin, PUBLIC, check
from authors import files as paper_files
from whole_input import HERE, ROOT, funcs, enc, load, sha

SOURCE=HERE/'natural.cjs'
STORE=HERE/'natural-pairs.jsonl.gz'
KS=(6,10,18)
TYPES=('identical','other','manual')
PARTS=('papers','edits')
STATES=('missing','entered','left','both','neither','incomparable')
WHY=('noSequence','repeated','gaps','conflict','noScore','type','method','reference','length','context','batch','fixed')
def version():
    files=[HERE/'natural-plan.md',HERE/'natural_input.py',HERE/'natural.cjs',HERE/'natural_collect.py',
           HERE/'authors.py',HERE/'alignment.py',HERE/'intent_input.py',intent_file('test'),
           ROOT/'ui/draft-review.js',ROOT/'ui/pair-core.js',ROOT/'ui/draft-changes.js',
           ROOT/'ui/overlap-core.js',ROOT/'scripts/change-csv.cjs']
    return dict(schema='paper-lens-revision-location/1',links=paper_files['test'],
                edits=PUBLIC[origin('test')][1],files={**funcs(),**{
                  f.relative_to(ROOT).as_posix():sha(f.read_bytes()) for f in files}})

def u(t):return t.encode('utf-16-le')
def assemble(parts):
    # Same sentence order as the archive. Preserve all punctuation and placeholders.
    text=[]
    rows=[]
    last=None
    pos=0
    for p,t in parts:
        if text:
            sep=' ' if p==last else '\n\n'
            text.append(sep);pos+=len(sep)
        n=len(u(t))//2
        rows.append((pos,pos+n,t))
        pos+=n;last=p;text.append(t)
    return ''.join(text),rows

def spaces(t):
    spans=[]
    start=0
    prev=0
    for match in re.finditer(r'\S+',t):
        start+=len(u(t[prev:match.start()]))//2
        v=match[0]
        after=start+len(u(v))//2
        spans.append((start,after,v))
        prev=match.end()
        start=after
    assert [x[2] for x in spans]==t.split()
    return spans

def material(cache):
    for r in pairs(cache,'test'):
        ax,ac=assemble(r['a']);bx,bc=assemble(r['b'])
        yield dict(part='papers',paper=r['paper'],version=r['version'],texts=[ax,bx],refs=[ac,bc],links=r['links'])
    f=cache/origin('test')
    check(f,PUBLIC[origin('test')][1])
    for j,(r,q) in enumerate(zip(load(f).values(),load(intent_file('test'))['rows'],strict=True)):
        ts=[r['sentence-1'],r['sentence-2']]
        labels=annotations(r)
        assert labels==q['annotation'] and 'skip' not in labels
        assert sha(r['arxiv-id'].encode())==q['paper']
        assert sha(enc(ts).rstrip())==q['key']
        yield dict(part='edits',paper=q['paper'],version=j,texts=ts,refs=list(map(spaces,ts)),labels=labels)

def run(items):
    with TemporaryFile() as inp,TemporaryFile() as out:
        for r in items:
            # Escape embedded Unicode line separators in paper text.
            inp.write((json.dumps(r['texts'],ensure_ascii=True,separators=(',',':'))+'\n').encode('ascii'))
        inp.seek(0)
        subprocess.run(['node',str(SOURCE)],cwd=ROOT,stdin=inp,stdout=out,check=True)
        out.seek(0)
        for line in out:yield json.loads(line)

class Draft:
    def __init__(self,text,refs,doc):
        self.words=doc['words']
        self.raw=u(text)
        self.refs=refs
        self.parts=[]
        self.owner=[]
        self.local=[{} for _ in refs]
        self.score=[None]*len(self.words)
        self.n=len(self.words)
        i=0
        for j,(a,b,p) in enumerate(self.words):
            assert a<b and (not j or self.words[j-1][1]<=a)
            while i<len(refs) and refs[i][1]<=a:i+=1
            start,end,_=refs[i]
            assert start<=a and b<=end
            self.parts.append(self.raw[2*a:2*b])
            self.owner.append(i)
            self.local[i][a-start,b-start]=j
        for window in doc['windows']:
            a,b=window[:2]
            assert a<b<=self.n and all(x is None for x in self.score[a:b])
            self.score[a:b]=[window]*(b-a)

    def phrases(self,k):
        ans={}
        for j in range(self.n-k+1):
            if self.words[j][-1]==self.words[j+k-1][-1]:
                key=tuple(self.parts[j:j+k])
                ans[key]=None if key in ans else j
        return ans

    def take(self,i,k):
        return self.raw[self.words[i][0]*2:self.words[i+k-1][1]*2]

    def gap(self,j):
        if not j or self.words[j-1][2]!=self.words[j][2]:return None
        return self.raw[2*self.words[j-1][1]:2*self.words[j][0]]

def match(a,c,k):
    # Independent Python implementation. Index by byte strings, use a set of
    # offsets for each word, and exclude both sides of a changed internal gap.
    X,Y=a.phrases(k),c.phrases(k)
    if not X or not Y:return None
    forward=defaultdict(set)
    backward=defaultdict(set)
    for key in X.keys()&Y.keys():
        i,j=X[key],Y[key]
        if i is None or j is None or a.take(i,k)!=c.take(j,k):continue
        for d in range(k):
            backward[j+d].add(i+d);forward[i+d].add(j+d)
    positions={}
    for j,q in backward.items():
        if len(q)!=1:continue
        i=next(iter(q))
        if forward[i]=={j}:positions[j]=i
    lost=set()
    for j,i in positions.items():
        if i and j and positions.get(j-1)==i-1:
            left,right=a.gap(i),c.gap(j)
            if left is not None and right is not None and left!=right:lost.update((j-1,j))
    return {j:i for j,i in positions.items() if j not in lost}

def state(x,y):
    # Direct source windows, not the two-draft reason codes.
    if not x or not y or x[7] is None or y[7] is None:return 5,4
    role=lambda v:(v[2],re.sub(r'\d+$','',v[3] or ''))
    if role(x)!=role(y):return 5,5
    if x[4]!=y[4]:return 5,6
    z=((4,1),(2,3))[x[6]>x[7]][y[6]>y[7]]
    if x[5]!=y[5] or x[7]!=y[7]:return z,7
    if x[1]-x[0]!=y[1]-y[0]:return z,8
    if x[-1]!=y[-1]:return z,9
    return z,10 if x[6]!=y[6] else 11

def read():
    with gzip.open(STORE,'rb') as f:
        assert json.loads(next(f))==version()
        return list(map(json.loads,f))
