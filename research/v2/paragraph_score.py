"""Recompute all deterministic inputs. Keep raw channels, hashes and no source paragraphs."""
from pathlib import Path
import argparse,gzip,hashlib,json,math,tempfile,subprocess
from paragraph_prepare import BASE,FRAME,validate,ordered,HERE,PART,read,save,dh
from field_run import CLASSIFIERS,OFFSETS
from quarters import install

UNITS=BASE/'units.jsonl.gz'
SCORES=BASE/'scores.jsonl.gz'
TIME=BASE/'timing.json'
def records(path):
    with (gzip.open if path.suffix=='.gz' else open)(path,'rb') as f:
        for line in f:yield json.loads(line)
def request(path,info):
    panel=list(records(path))
    assert len(panel)==info['candidates'] and ordered(panel)==info['sequence']
    return panel
def verify(z,numbers,slot):
    assert z['id']=='p'+str(slot)
    assert 60<=z['n']<=360 and math.isfinite(z['cross']) and math.isfinite(z['contrast'])
    assert 'text' not in z
    for k in CLASSIFIERS:
        r=z[k]
        assert set(r)=={'raw','margin','clipped'} and type(r['clipped']) is bool
        delta=max(y-x for x,y in zip(OFFSETS[k],r['raw'],strict=True))
        assert abs(r['margin']-delta)<1e-8
    numbers.update((z['id']+' '+z['hash']+'\n').encode())
def cached():
    info=validate()
    panel=request(UNITS,info)
    ordered_hash=hashlib.sha256()
    scores=list(records(SCORES))
    for i,s in enumerate(scores):verify(s,ordered_hash,i)
    assert ordered_hash.hexdigest()==info['requests'] and len(scores)==info['rows']
    for z in panel:
        assert 'text' not in z
        if 'skip' in z:continue
        assert z['n']==z['slots'][0]['n']==sum(u['n'] for u in z['slots'][1:])
        for v in z['slots']:assert scores[v['index']]['n']==v['n']
    return panel,scores

def prepare_stats(folder,cached=False):
    validate()
    dest=folder/'fixed.jsonl'
    with tempfile.TemporaryFile() as tmp,(folder/'windows.jsonl').open('rb') as src:
        subprocess.run(['node',str(HERE/'paragraph-stat.cjs')],stdin=src,stdout=tmp,check=True)
        if cached:assert dest.exists()
        install(tmp,dest)
    print('Recomputed local paragraph statistics',dh(dest),flush=True)

def score(folder,checking=False,make_timing=False):
    info=validate()
    if checking:assert UNITS.exists() and SCORES.exists()
    panel=request(folder/'requested.jsonl',info)
    with (folder/'requested.jsonl').open('rb') as f:install(f,UNITS,True)
    raw=[records(folder/(key+'.jsonl')) for key in CLASSIFIERS]
    stats=records(folder/'fixed.jsonl')
    timings={k:dict(ms=[],setup=set(),clipped=0) for k in CLASSIFIERS}
    digest=hashlib.sha256()
    n=0
    with tempfile.TemporaryFile() as out:
        for item,z,*outputs in zip(records(folder/'windows.jsonl'),stats,*raw,strict=True):
            assert item['id']==z['id'] and hashlib.sha256(item['text'].encode()).hexdigest()==z['hash']
            for k,u in zip(CLASSIFIERS,outputs,strict=True):
                assert z['hash']==u['hash'] and z['id']==u['id']
                z[k]={key:u[key] for key in ('margin','raw','clipped')}
                t=timings[k]
                t['ms'].append(u['ms']);t['setup'].add(u['setup']);t['clipped']+=u['clipped']
            verify(z,digest,n);n+=1
            out.write(json.dumps(z,separators=(',',':'),allow_nan=False).encode()+b'\n')
        assert digest.hexdigest()==info['requests'] and n==info['rows']
        install(out,SCORES,True)
    if make_timing:
        entries={}
        for k,v in timings.items():
            meta=read(folder/(k+'-component.json'))
            total=math.fsum(v['ms'])
            entries[k]=dict(**meta,n=n,clipped=v['clipped'],batch=192,seconds=total/1000,
                            perInputMs=total/n,coldStarts=sorted(v['setup']))
        save(TIME,dict(identity=info['requests'],classifiers=entries),checking)
    print('Scored',len(panel),n,dh(SCORES),dh(UNITS),flush=True)
def check_timing(scores):
    data=read(TIME)
    assert data['identity']==read(FRAME)['requests']
    for k in CLASSIFIERS:
        s=data['classifiers'][k]
        assert s['n']==len(scores) and s['component']==k
        assert s['clipped']==sum(v[k]['clipped'] for v in scores)
        assert abs(s['seconds']-s['perInputMs']*len(scores)/1000)<1e-7
        assert s['seconds']>0 and min(s['coldStarts'])>0
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--stats',action='store_true',help='Only compute the offline statistics.')
    p.add_argument('--reuse',action='store_true',help='Use a separately prepared statistics stream.')
    p.add_argument('--record-time',action='store_true',help='Seal the original run timings once.')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.reuse and (a.stats or a.check):p.error('The check must recompute all scores.')
    if not a.reuse:prepare_stats(a.cache/PART)
    if not a.stats:score(a.cache/PART,a.check,a.record_time)
