"""§56. Check two-draft output against source positions and fixed archival alignments."""
import argparse
from collections import Counter

from natural_input import (HERE,ROOT,Path,KS,TYPES,PARTS,STATES,WHY,Draft,sha,enc,match,state,
                           material,run,version,STORE,read,gzip)

def gold(a,c,links):
    # Require a direct one-to-one link, unique sentences and the same
    # application token intervals relative to the start of those sentences.
    refs=[Counter(v for _,_,v in d.refs) for d in (a,c)]
    na,nb=Counter(i for i,j,t in links),Counter(j for i,j,t in links)
    out={}
    for i,j,t in links:
        s=a.refs[i][2]
        if na[i]!=1 or nb[j]!=1 or s!=c.refs[j][2] or refs[0][s]!=1 or refs[1][s]!=1:continue
        x,y=a.local[i],c.local[j]
        if x.keys()!=y.keys():continue
        for k,word in y.items():
            assert c.parts[word]==a.parts[x[k]]
            out[word]=x[k]
    return out

def sentences(a,c,links,pairs,known,changed):
    z=Counter()
    edge={(i,j):t for i,j,t in links}
    assert len(edge)==len(links)
    na,nb={i for i,j in edge},{j for i,j in edge}
    for name in TYPES:
        for prefix in ('links','touch','words'):z[prefix+'_'+name]=0
    for t in edge.values():z['links_'+TYPES[t]]+=1
    z.update({'unlisted':0,'otherLinks':0,'missingLinks':0,'right':0,'wrong':0,
              'known':len(known),'movedKnown':0,'lost':0,'movedManual':0,'movedLinked':0})
    touched=set()
    misses=[]
    for j,i in pairs.items():
        link=a.owner[i],c.owner[j]
        if link not in edge:
            z['unlisted']+=1
            z['otherLinks' if link[0] in na and link[1] in nb else 'missingLinks']+=1
            continue
        t=edge[link]
        touched.add(link)
        z['words_'+TYPES[t]]+=1
        if j in changed:
            z['movedLinked']+=1
            z['movedManual']+=int(t==2)
    for link in touched:z['touch_'+TYPES[edge[link]]]+=1
    for j,i in known.items():
        if j not in pairs:z['lost']+=1
        elif pairs[j]==i:
            z['right']+=1
            z['movedKnown']+=int(j in changed)
        else:
            z['wrong']+=1
            misses.append([j,i,pairs[j],c.owner[j],a.owner[i],a.owner[pairs[j]]])
    return z,misses

def labels(a,c,pairs,annotation):
    rev={x:j for j,x in pairs.items()}
    assert len(rev)==len(pairs)
    z=Counter()
    for name,d,v,mapping,indices in zip(('before','after'),(a,c),(c,a),(rev,pairs),
                                       annotation['labels'],strict=True):
        marked=set(indices)
        allwords=set(range(len(d.refs)))
        taken={d.owner[j] for j in mapping}
        same={d.owner[j] for j,i in mapping.items() if d.refs[d.owner[j]][2]==v.refs[v.owner[i]][2]}
        assert marked<=allwords and same<=taken<=allwords
        row=dict(total=len(allwords),target=len(marked),clear=len(allwords-marked),kept=len(taken),
                 overlap=len(taken&marked),clean=len(taken-marked),equal=len(taken&marked&same),
                 different=len((taken&marked)-same),visible=len(set(d.owner)),covered=len(taken&same))
        for key,value in row.items():z[name+'_'+key]=value
    z['differentSurface']=sum(a.refs[a.owner[i]][2]!=c.refs[c.owner[j]][2] for j,i in pairs.items())
    z['content']=int(annotation['content'])
    return z

def collect(r,d):
    a,c=[Draft(*row) for row in zip(r['texts'],r['refs'],d['docs'],strict=True)]
    primary=r['part']=='papers'
    known=gold(a,c,r['links']) if primary else {}
    results=[]
    for k,v in zip(KS,d['trials'],strict=True):
        pairs=match(a,c,k)
        assert (v is None)==(pairs is None)
        stats=Counter(dict(n=1,prior=a.n,current=c.n,available=int(v is not None),
                           found=0,aligned=0,scored=0,moved=0,tables=0,regions=0))
        for key in (*STATES,*WHY):stats[key]=0
        for key in WHY[7:]:stats['moved_'+key]=0
        changed=set()
        if v is not None:
            stats.update(found=int(bool(pairs)),aligned=len(pairs),tables=1,regions=len(v['spans']))
            q=0
            for lo,hi,old,status,reason in v['spans']:
                assert lo==q and lo<hi
                q=hi
                stats[STATES[status]]+=hi-lo
                stats[WHY[reason]]+=hi-lo
                if status in (1,2):
                    assert reason>=7
                    stats['moved_'+WHY[reason]]+=hi-lo
                    changed.update(range(lo,hi))
                for j in range(lo,hi):
                    if old==-1:
                        assert j not in pairs and not status and reason<4
                    else:
                        i=old+j-lo
                        assert pairs[j]==i
                        assert (status,reason)==state(a.score[i],c.score[j])
            assert q==c.n
            assert [stats[key] for key in STATES]==v['counts']
            assert [stats[key] for key in WHY]==v['totals']
        else:
            pairs={}
        stats['moved']=len(changed)
        stats['scored']=len(pairs)-stats['incomparable']
        if primary:
            details,errors=sentences(a,c,r['links'],pairs,known,changed)
        else:details,errors=labels(a,c,pairs,r['labels']),[]
        stats.update(details)
        results.append(dict(k=k,counts=stats,errors=errors,csv=v['csv'] if v else None))
    return dict(part=r['part'],paper=r['paper'],version=r['version'],inputs=[sha(t.encode()) for t in r['texts']],
                digest=sha(enc(d)),trials=results)

def validate(rows):
    assert Counter(r['part'] for r in rows)==Counter(papers=208,edits=200)
    assert len({(r['part'],r['paper'],r['version']) for r in rows})==408
    for part,n in zip(PARTS,[150,69],strict=True):
        assert len({r['paper'] for r in rows if r['part']==part})==n
    links=Counter()
    for r in rows:
        assert all(len(d)==64 for d in r['inputs']+[r['digest']])
        assert [v['k'] for v in r['trials']]==list(KS)
        first=r['trials'][0]['counts']
        for v in r['trials']:
            c=v['counts']
            assert all(type(n) is int and n>=0 for n in c.values())
            assert c['n']==1 and c['available'] in (0,1) and c['found']==int(c['aligned']>0)
            assert c['tables']==c['available']==int(v['csv'] is not None)
            assert c['aligned']<=min(c['prior'],c['current'])
            assert c['prior']==first['prior'] and c['current']==first['current']
            assert c['current']*c['available']==sum(c[t] for t in STATES)==sum(c[t] for t in WHY)
            assert c['aligned']==sum(c[t] for t in STATES[1:])==sum(c[t] for t in WHY[4:])
            assert c['scored']==sum(c[t] for t in STATES[1:5])==sum(c[t] for t in WHY[7:])
            assert c['moved']==c['entered']+c['left']==sum(c['moved_'+t] for t in WHY[7:])
            assert c['moved_fixed']==c['batch']==0
            if r['part']=='papers':
                assert c['aligned']==sum(c['words_'+t] for t in TYPES)+c['unlisted']
                assert c['unlisted']==c['otherLinks']+c['missingLinks']
                assert c['known']==first['known']==c['right']+c['wrong']+c['lost']
                assert c['wrong']==len(v['errors']) and c['right']+c['wrong']<=c['aligned']
                assert c['movedKnown']<=c['right'] and c['movedManual']<=c['movedLinked']<=c['moved']
                for t in TYPES:
                    assert first['links_'+t]==c['links_'+t]>=c['touch_'+t]
                    assert c['touch_'+t]<=c['words_'+t]
                    if v['k']==10:links[t]+=c['links_'+t]
            else:
                assert not v['errors'] and c['differentSurface']<=c['aligned']
                for name in ('before','after'):
                    v2={k[len(name)+1:]:u for k,u in c.items() if k.startswith(name+'_')}
                    assert v2['total']==first[name+'_total']==v2['target']+v2['clear']
                    assert v2['target']==first[name+'_target']>=v2['overlap']==v2['equal']+v2['different']
                    assert v2['clear']>=v2['clean']
                    assert v2['total']>=v2['visible']>=v2['kept']==v2['clean']+v2['overlap']
                    assert v2['covered']<=v2['kept']<=c['aligned']
    assert links==Counter(identical=26410,other=3503,manual=1803)
    return rows

def rows(cache=None,record=False):
    if cache:
        items=list(material(cache))
        data=validate([collect(r,d) for r,d in zip(items,run(items),strict=True)])
        if record:
            raw=enc(version())+b''.join(map(enc,data))
            with STORE.open('xb') as f:f.write(gzip.compress(raw,compresslevel=6,mtime=0))
        assert read()==data
    return validate(read())

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__ or a.record and (not a.cache or STORE.exists()):
        p.error('Enable assertions. Record to a fresh path only and supply the original cache.')
    data=rows(a.cache,a.record)
    print(len(data),'version and edit pairs checked',sha(STORE.read_bytes()))
    for part in PARTS:
        for i,k in enumerate(KS):
            totals=Counter()
            for r in data:
                if r['part']==part:totals.update(r['trials'][i]['counts'])
            print(part,k,{t:totals[t] for t in ['available','found','aligned','moved','wrong','lost','differentSurface']})
