"""Common denominators from the previously frozen calibration and application arms."""
from pathlib import Path
import gzip
import hashlib
import json
from dataclasses import dataclass
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE/'results'
GROUP=HERE/'fields'
BUDGETS=('p05','p01')

def read(file):
    return json.loads(file.read_bytes())

def fingerprint(records):
    return hashlib.sha256(json.dumps(records,separators=(',',':'),sort_keys=True).encode()).hexdigest()

@dataclass
class Panel:
    name:str
    methods:tuple
    controls:list
    human:list
    changed:list
    paired:bool
    expected:dict
    offered:dict
    field:bool=False
    def matrices(self):
        control=[r for block in self.controls for r in block]
        def ids(rows):
            out={r[0] for r in rows}
            assert len(out)==len(rows)>0, self.name
            return out
        def matrix(rows):
            x=np.array([r[2] for r in rows],dtype=np.float64)
            assert x.shape==(len(rows),len(self.methods)) and np.isfinite(x).all()
            return x
        first,last=ids(self.human),ids(self.changed)
        assert ids(control).isdisjoint(first|last)
        if self.paired:
            assert [r[0] for r in self.human]==[r[0] for r in self.changed]
        else:
            assert first.isdisjoint(last)
        cross=set(r[1] for r in control)&set(r[1] for r in self.human+self.changed)
        label=dict(name=self.name,source=self.offered,paired=self.paired,
            calibration=[len(c) for c in self.controls],originals=len(first),variants=len(last),
            calibrationHashesSharedWithTest=len(cross),digests=[fingerprint(x) for x in [*self.controls,self.human,self.changed]])
        return label,[matrix(z) for z in self.controls],matrix(self.human),matrix(self.changed)
    def thresholds(self,n):
        # Indices in descending order, translated to zero-based ascending positions.
        r=[(n+1)//k-1 if self.field else n//k for k in (20,100)]
        assert n>max(r) and min(r)>=0
        return [n-1-i for i in r]
    def confirm(self):
        label,cs,h,a=self.matrices()
        limits=np.maximum.reduce([np.sort(x,axis=0)[self.thresholds(len(x))] for x in cs])
        assert limits.shape==(2,len(self.methods))
        for j,m in enumerate(self.methods):
            for i,b in enumerate(BUDGETS):
                x=self.expected[m,b]
                assert abs(x[0]-limits[i,j])<1e-10,(self.name,m,b,x[0],limits[i,j])
                got=[int((v[:,j]>limits[i,j]).sum()) for v in (h,a)]
                assert got==list(x[1:]),(self.name,m,b,got,x)
        return label,cs,h,a,limits

def abstracts():
    import field_eval as f
    groups=f.index(f.cached())
    cal=read(f.CALIBRATION)['groups']
    original=read(f.RETRIEVAL)['groups']
    methods=('rank','shift','combined','desklib','luca')
    def entry(r):
        return (r['paper'],r['hash'],[r['values'][m] for m in methods])
    for name in ('quantum','physics'):
        cuts=cal[name]['methods']
        controls=[entry(r['original']) for r in groups[name,'cal'] if f.eligible(r['original'])]
        assert len(controls)==cal[name]['n']
        for cohort in ('test','later'):
            raw=groups[name,cohort]
            for task in ('write','complete','polish'):
                old=original[name][cohort]['tasks'][task]['primary']
                pairs=[(x,y) for x,y in f.arms_for(raw,task,'primary') if f.eligible(x) and f.eligible(y)]
                assert len(pairs)==old['n'] and f.fingerprint([y['id'] for x,y in pairs])==old['identity']
                def stats(m,b):
                    x=old['methods'][m][b]['field']
                    return cuts[m]['field'][b],x['original']['rate'][0],x['variant']['rate'][0]
                yield Panel('abstract/'+name+'/'+cohort+'/'+task,methods,[controls],
                    [entry(x) for x,y in pairs],[entry(y) for x,y in pairs],True,
                    {(m,b):stats(m,b) for m in methods for b in BUDGETS},dict(pairs=old['offered'],cal=cal[name]['offered']),True)

def introductions():
    import ledger_eval as l
    methods=('contrast','edits')
    ref=read(OUT/'ledger-reference.json')
    data=read(OUT/'ledger-final.json')['secondary']
    def entry(row,arm):
        item=l.mix(arm,ref['normal'])
        return (row['paper'],arm['hash'],[item[m] for m in methods])
    dev=l.readgz('ledger-develop-scores.jsonl.gz')
    controls=[[entry(r,r) for r in dev if r['part']==key] for key in ('archive','introduction120')]
    assert list(map(len,controls))==[1000,160]
    with gzip.open(OUT/'ledger-prospective-scores.jsonl.gz','rt',encoding='utf8') as f:
        rows=[v for v in map(json.loads,f) if v['part']=='unseen' and not v['seen'] and not v['fitted']]
    for dim in ('unseen','quant-ph'):
        study=data[dim];orig=study['introduction']
        group=[r for r in rows if dim=='unseen' or r['domain']==dim]
        assert len(group)==study['n'] and all(r['origin'] in ('original','generated') for r in group)
        def arm(name):
            return [entry(r,r['sections']['introduction']) for r in group if r['origin']==name and 'values' in r['sections']['introduction']]
        h,a=arm('original'),arm('generated')
        assert len(h)==orig['originals'] and len(a)==orig['altered']
        def stats(m,b):
            x=orig['methods'][m]['physics-'+b]
            return x['cutoff'],x['fp'][0],x['tp'][0]
        yield Panel('introduction/'+dim,methods,controls,h,a,False,
            {(m,b):stats(m,b) for m in methods for b in BUDGETS},
            dict(originals=study['n']-study['allGenerated'],variants=study['allGenerated']))

def figures():
    import figure_eval as f
    index,_=f.ingest(None)
    ref=read(OUT/'fig-study-frozen.json')['120']
    base=read(OUT/'fig-study.json')
    methods=f.NAMES
    for group in ('all','cue'):
        control=f.sample(index,'cal',group)
        test=f.sample(index,'test',group,paired=True)
        def take(data,arm):
            samples=[(k,d[arm][120,'raw']) for k,d in data.items() if arm in d]
            return [(k,r['hash'],[r[m] for m in methods]) for k,r in samples]
        c,h,a=take(control,'original'),take(test,'original'),take(test,'paraphrase')
        old=base['screened'][group+'120-paired']
        assert len(h)==len(a)==old['n']
        def stats(m,b):
            x=old['methods'][m]['raw']['local-'+b]
            assert len(c)==ref[group][m]['raw']['n']
            return x['threshold'],x['fpr'][0],x['tpr'][0]
        yield Panel('figure/'+group,methods,[c],h,a,True,
            {(m,b):stats(m,b) for m in methods for b in BUDGETS},
            dict(beforePairing=base['selection']['test']['clean'],cal=base['selection']['cal']['clean']))

def panels():
    yield from abstracts()
    yield from introductions()
    yield from figures()

if __name__=='__main__':
    for p in panels():
        s,*_=p.confirm()
        print(s['name'],s['calibration'],s['originals'],s['variants'],s['calibrationHashesSharedWithTest'])
