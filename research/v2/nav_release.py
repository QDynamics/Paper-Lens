"""Measure links actually offered by the shipping panel index, with and without a worker."""
import argparse,json,subprocess,tempfile
from pathlib import Path
import numpy as np
from nav_panel import raw,location,BASE,HERE,ROOT,read,save,dh,metrics,scores
from nav_physics import materials,SELECT,label
OUT=BASE/'recheck.json'
def launch(tasks):
    with tempfile.TemporaryFile() as f,tempfile.TemporaryFile() as out:
        for k,t in tasks:f.write(json.dumps(dict(source=t,format=k)).encode()+b'\n')
        f.seek(0)
        subprocess.run(['node',str(HERE/'nav-product.cjs')],stdin=f,stdout=out,check=True)
        out.seek(0)
        return list(map(json.loads,out))
def parse(d):
    r=read(location('test'))
    docs=list(raw(d,'test'));picks=list(materials(d))
    groups=launch([('plain',v['text']) for v in docs]+[('auto',t) for i,p,t in picks])
    assert len(groups)==len(docs)+len(picks)
    named=sum(g['named'] for g in groups)
    counts=[]
    for row,prod in zip(r['rows'],groups[:len(docs)],strict=True):
        assert len(prod['rows'])==row['windows']
        for v in row['spans']:
            keys=sorted(set(prod['rows'][v['sentence']]['tags'])) if v['sentence'] is not None else []
            v['methods']=[keys]
        counts.append(dict(name=row['paper'],stats={k:scores(row,0,k) for k in ['full','named','figures']}))
    alignment=[]
    for (i,pick,t),g,y in zip(picks,groups[len(docs):],label(),strict=True):
        j=pick['sentence']
        assert g['rows'][j]['start']==pick['claim']['start'] and g['rows'][j+1]['end']==pick['next']['end']
        name=pick['number']+pick['panel']
        alignment.append([i,y,name in g['rows'][j]['tags'],name in g['rows'][j+1]['tags']])
    return dict(named=named,papers=counts,physics=alignment)
def report(ledger,check):
    full={k:metrics(np.array([x['stats'][k] for x in ledger['papers']])) for k in ['full','named','figures']}
    counts=dict(explicit=sum(x[2] for x in ledger['physics']),next=sum(x[3] for x in ledger['physics']))
    assert len(ledger['physics'])==64 and len(ledger['papers'])==6
    out=dict(rule=dh(ROOT/'lib/panel-index.js'),test=dh(location('test')),sample=dh(SELECT),
             verification=dh(HERE/'nav-product.cjs'),ledger=ledger,counts=counts,performance=full)
    save(OUT,out,check)
    print('Panel index',full['full'],counts,'named references',ledger['named'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path,nargs='?')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    report(parse(a.cache) if a.cache else read(OUT)['ledger'],a.check)
