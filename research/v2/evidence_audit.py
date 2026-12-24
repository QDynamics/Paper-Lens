"""Numerical claim check. Hide decisions during pair review. No source prose in results."""
import argparse,collections,gzip,hashlib,json,subprocess,tempfile
from pathlib import Path
from papers import papers
from measure import OUT,HERE
digest=lambda s:hashlib.sha256(s.encode()).hexdigest()
def shard(p):return 1 if digest('evidence:'+p)[0]<'8' else 2

def freeze(file,value,check=False):
    if file.exists():
        assert json.loads(file.read_text('utf-8'))==value,file
    elif check:raise FileNotFoundError(file)
    else:file.write_text(json.dumps(value,indent=1,ensure_ascii=True)+'\n','utf-8')

def samples(d,wave):
    with gzip.open(OUT/'paper-views.jsonl.gz') as f:views=list(map(json.loads,f))
    seen={x['paper'] for x in views if x['part']=='strict'}
    for old in HERE.glob('reading*labels.json'):
        seen.update(x['paper'] for x in json.loads(old.read_bytes()))
    if wave==3:ref={x['paper']:x['checksum'] for x in views if x['part']=='physics2' and x['paper'] not in seen}
    else:ref={x['paper']:x['checksum'] for x in views if x['part']=='strict' and shard(x['paper'])==wave}
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        for row in papers(d,True,'verified' if wave==3 else 'strict'):
            p,t=row['paper'],row['text']
            if p not in ref:continue
            assert ref[p]==digest(t)
            f.write(json.dumps(dict(paper=p,text=t),ensure_ascii=True).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'evidence.cjs')],stdin=f,stdout=out,check=True)
        out.seek(0)
        rows=list(map(json.loads,out))
    assert len(rows)==len(ref) and {r['paper']:r['checksum'] for r in rows}==ref
    return rows

def extract(d,wave,revision,check,peek):
    rows=samples(d,wave)
    quotes={}
    links=[]
    for row in rows:
        for r in row['links']:
            if r['rule']=='abstract-value':
                assert r['key'] not in quotes and 'quote' in r,r
                quotes[r['key']]=r.pop('quote')
                links.append(r)
    used=set()
    selected=[]
    for status in ['conflict','supported','insufficient']:
        n=0
        for r in sorted(links,key=lambda r:r['key']):
            if r['actual']!=status or r['paper'] in used:continue
            used.add(r['paper'])
            selected.append(r)
            n+=1
            if n>=24:break
    selected.sort(key=lambda r:digest('shuffle:'+r['key']))
    stats=dict(papers=len(rows),abstracts=sum(bool(r['abstract']) for r in rows),
        **{k:sum(row[k] for row in rows) for k in ['abstract','claims','quantities']},
        rules=dict(collections.Counter(r['rule'] for row in rows for r in row['links'])),
        linked=dict(collections.Counter(r['actual'] for r in links)),selected=len(selected))
    out=dict(stats=stats,rows=rows,selected=[r['key'] for r in selected])
    freeze(OUT/('evidence-wave'+str(wave)+revision+'.json'),out,check)
    if peek:
        temp=HERE.parent.parent/'test-output'
        temp.mkdir(exist_ok=True)
        view=[dict(i=i+1,**quotes[r['key']]) for i,r in enumerate(selected)]
        freeze(temp/('evidence-blind'+str(wave)+revision+'.json'),view)
        print('Review pairs',len(view))
    else:print(stats)
    return out

def evaluate(wave,revision='',check=False):
    read=lambda suffix:json.loads((OUT/('evidence-wave'+str(wave)+suffix+'.json')).read_text('utf-8'))
    original=read('')
    current=read(revision)
    raw=json.loads((HERE/('evidence-labels'+str(wave)+'.json')).read_text('utf-8'))
    assert len(raw)==len(original['selected'])
    def index(value):return {x['key']:x for row in value['rows'] for x in row['links'] if x.get('pairHash')}
    old,new=index(original),index(current)
    decisions=[]
    for i,(key,item) in enumerate(zip(original['selected'],raw,strict=True)):
        num,code,why=item
        assert i+1==num and why
        expected={'s':'supported','c':'conflict','i':'insufficient'}[code]
        prev=old[key]
        candidate=new.get(key)
        same=candidate and candidate['pairHash']==prev['pairHash']
        status=candidate['actual'] if same else 'changed' if candidate else 'removed'
        decisions.append(dict(i=num,paper=prev['paper'],target=prev['target'],match=prev['match'],digest=prev['pairHash'],label=expected,why=why,status=status))
    stats={}
    for tag in ['supported','conflict','insufficient','removed','changed']:
        grp=[r for r in decisions if r['status']==tag]
        stats[tag]=dict(n=len(grp),reference=dict(collections.Counter(r['label'] for r in grp)))
    report=dict(wave=wave,stats=stats,judgments=decisions)
    print(current['stats'],stats)
    freeze(OUT/('evidence-audit'+str(wave)+revision+'.json'),report,check)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('path',type=Path)
    p.add_argument('wave',type=int,choices=[1,2,3])
    p.add_argument('--revision',choices=['','-revised','-release','-notation'],default='')
    p.add_argument('--check',action='store_true')
    p.add_argument('--peek',action='store_true')
    p.add_argument('--cached',action='store_true')
    opt=p.parse_args()
    if not opt.cached:extract(opt.path,opt.wave,opt.revision,opt.check,opt.peek)
    if not opt.peek:evaluate(opt.wave,opt.revision,opt.check)
