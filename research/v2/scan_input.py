"""Verify public partial replacements, group by article and screen exact text reuse before scoring."""
import argparse
from collections import defaultdict,Counter
from pathlib import Path
import scan_sources as ss
from timeline_sources import HERE,sha,clean,papers,SETS,dh,read,fingerprint,save
from new_revision_prepare import earlier,overlap,ROOT
from fresh_input import codeunits
NAME='scans'
BASE=HERE/NAME
PANEL=BASE/'panel.json'
SIZE={'train':1392,'validation':151,'test':157}
FILES=['research/v2/scan_sources.py','research/v2/scan_input.py','research/v2/field-overlap.cjs','lib/prose.js']
def signature():return {p:dh(ROOT/p) for p in FILES}
def part(split,g):
    if split!='train':return split
    return 'derive' if int(sha('scan-split:'+g)[0],16)<8 else 'cal'
def strip(t):return ''.join(t.split())
def verified(db,file,split):
    sql="""select id,split,kind,cohort,generator_backend,source_id,group_id,
          source_title,source_text,text,text_sha256,offset_unit,human_verified,end_exclusive,spans
          from read_parquet(?) where source_dataset='jmlr_pre2015' order by source_id,kind"""
    rows=db.execute(sql,[str(file)]).fetchall()
    assert len(rows)==2*SIZE[split]
    pairs={}
    for rid,k,kind,cohort,backend,s,g,title,src,t,h,unit,checked,exclusive,spans in rows:
        assert k==split and unit=='unicode_codepoint' and exclusive and not checked
        assert sha(t)==h and s.startswith(g+':') and kind in ('human_control','mixed')
        a=b=0;changes=[]
        for v in spans:
            x,y=v['end'],v['source_end']
            assert v['start']==a<x<=len(t) and v['source_start']==b<y<=len(src)
            if v['label']=='human':assert t[a:x]==src[b:y]
            else:
                assert v['label']=='ai' and v['backend']==backend
                changes.append([a,x,b,y])
            a,b=x,y
        assert (a,b)==(len(t),len(src))
        if kind=='human_control':
            assert not changes and t==src and s not in pairs and backend is None
            pairs[s]=dict(g=g,s=s,split=k,group=part(k,g),cohort=cohort,title=sha(clean(title)),original=t,ids=[rid])
        else:
            u=pairs[s]
            assert u['g']==g and u['original']==src and u['cohort']==cohort and 'mixed' not in u and changes
            u.update(mixed=t,changes=changes,backend=backend)
            u['ids'].append(rid)
    assert len(pairs)==SIZE[split]
    return pairs
def load(d):
    db=ss.connection()
    seen=set()
    try:
        for split in ss.SPLITS:
            old,neutral=[verified(db,ss.file(d,v,split),split) for v in ss.VIEWS]
            assert old.keys()==neutral.keys()
            for s,x in old.items():
                y=neutral[s]
                assert not seen.intersection(x['ids']) and len(set(x['ids']))==2
                seen.update(x['ids'])
                common={k:v for k,v in x.items() if k not in ('original','mixed','changes')}
                assert all(y[k]==v for k,v in common.items())
                for a,b,k in ((0,1,'mixed'),(2,3,'original')):
                    def slices(r):return [strip(r[k][z[a]:z[b]]) for z in r['changes']]
                    assert strip(x[k])==strip(y[k]) and slices(x)==slices(y)
                yield dict(**common,pair=sha('scan-pair:'+s),choice=sha('scan-choice:'+s),
                           views={'neutral':y,'original':x})
    finally:db.close()
def ranges(r,kind):
    k=0 if kind=='mixed' else 2
    return [[codeunits(r[kind][:i]) for i in span[k:k+2]] for span in r['changes']]
def previous(d):
    from new_revision_drafts import group
    from argument_sources import load as other
    yield from earlier(d)
    for _,doc,_ in group(d):
        for t in doc.values():yield dict(reference='historical',text=t)
    for part in ('cs-test','cs-train','cs-dev','press-train','press-test'):
        for r in other(d,part):
            yield dict(reference='historical',text=' '.join(r.get('sentences') or
                [r['abstract_conclusion'],r['press_release_conclusion']]))
def screen(d,check):
    ss.get(d,'check')
    groups={};names=defaultdict(set)
    pairs=list(load(d))
    for r in pairs:
        ident=r['g']
        group=groups.setdefault(ident,dict(article=sha('scan-article:'+ident),id=len(groups)+1,
               group=r['group'],pairs={}))
        assert group['group']==r['group']
        names[r['title']].add(group['id'])
        group['pairs'][r['pair']]=r['choice']
    assert len(groups)==810
    historical={sha(clean(row['title'])) for k in SETS for row in papers(d,k).values()}
    from fresh_input import load as triples
    historical.update(r['title'] for r in triples(d))
    repeated={i for title,ids in names.items() if len(ids)>1 or title in historical for i in ids}
    def stream():
        for r in pairs:
            for v in r['views'].values():
                for k in ['original','mixed']:yield groups[r['g']]['id'],v[k]
    z=overlap(stream(),previous(d))
    same=set(z['other']);old=set(z['earlier'])
    for v in groups.values():
        v.update(primary=min(v['pairs'],key=v['pairs'].get),pairs=sorted(v['pairs']))
        i=v['id']
        v['reason']='title' if i in repeated else 'duplicate' if i in same else 'prior' if i in old else 'ok'
    counts=Counter((v['group'],v['reason']) for v in groups.values())
    summary=dict(sizes=SIZE,checked=z['candidates'],prior=z['previous'],title=len(repeated),
                 shared=len(same),previous=len(old),counts={'/'.join(k):n for k,n in counts.items()})
    BASE.mkdir(exist_ok=True)
    save(PANEL,dict(source=fingerprint(ss.PATHS),methods=signature(),summary=summary,groups=list(groups.values())),check)
    print('Screened',summary,dh(PANEL),flush=True)
def validate():
    x=read(PANEL)
    assert x['source']==fingerprint(ss.PATHS) and x['methods']==signature()
    ids=set()
    for i,v in enumerate(x['groups'],1):
        assert i==v['id'] and v['primary'] in v['pairs'] and not ids.intersection(v['pairs'])
        ids.update(v['pairs'])
    assert len(ids)==1700 and len(x['groups'])==810
    return x['groups']
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    screen(a.cache,a.check)
    validate()
