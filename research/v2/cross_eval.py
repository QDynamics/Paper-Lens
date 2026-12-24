"""No retuning. Stress-test the accepted 120-word wording contrast on previously seen panels."""
from pathlib import Path
import argparse, gzip, json, sys
from measure import OUT, ROOT, load, rate
from matched import save, fingerprint
from matched_eval import unpack
from paper_eval import read, readgz
from figure_eval import ingest, sample
from ledger_eval import samples, evaluate, statement, transfers, older, BUDGETS
from mixed import sha
from snap_scores import local, standard

METHODS=('contrast','edits','cross')
EXTRA=OUT/'cross-checks.json.gz'
REPORT=OUT/'cross-results.json'
PACKAGE=ROOT/'lib/cross-reference.json'

def score_inputs(d,check):
    rows={}
    for name in ('figure-study','matched-study'):
        for r in load(d/name/'windows.jsonl'):
            if name=='figure-study' and r['n']!=120:continue
            if name=='matched-study' and not r['id'].endswith(('-introduction-original-equal','-introduction-generated-equal',
                                                            '-figure-original-equal','-figure-generated-equal')):continue
            h=sha(r['text'])
            rows[h]=dict(text=r['text'],hash=h,values={},n=120)
    cells=list(rows.values())
    local(cells)
    assert all('text' not in r for r in cells)
    if EXTRA.exists() or check:
        if cells!=json.loads(gzip.decompress(EXTRA.read_bytes())):raise ValueError('Different source scores')
    else:
        with EXTRA.open('xb') as f:f.write(gzip.compress(json.dumps(cells,separators=(',',':'),allow_nan=False).encode(),mtime=0))
    print('Reviewed',len(cells),'supplementary texts',flush=True)

def generate():
    base=read('snap-reference.json')
    gate=read('snap-results.json')
    assert gate['archive']==fingerprint(base) and {k for k,v in gate['gate'].items() if v['ready']}=={'120'}
    ref=base['120']
    cfg=read('ledger-reference.json')
    for k,w in ref['normal'].items():assert w==cfg['normal']['phrase' if k=='abstract' else k]
    for m in METHODS[:2]:assert cfg['archive'][m]==ref['archive'][m]
    cfg['archive']['cross']=ref['archive']['cross']
    for role in ('introduction','figure'):cfg[role+'120']['cross']=ref['physics'][role]['early']
    values=readgz('ledger-prospective-scores.jsonl.gz')
    screened=[r for r in values if r['part']=='prospective' and not r['seen'] and not r['fitted']]
    samples(screened,cfg)
    article=evaluate(screened,cfg,METHODS,BUDGETS,pure=True)
    assert article['methods']['edits']==read('ledger-final.json')['exact']['methods']['edits']
    external=transfers(values,cfg,METHODS,False)
    historical=older(values,cfg,METHODS)
    print('Earlier panels checked',flush=True)
    by={}
    for v in json.loads(gzip.decompress(EXTRA.read_bytes())):
        assert v['n']==120 and v['hash'] not in by
        by[v['hash']]={**v['values'],'cross':standard(v['lexical'],ref['normal'])}
    def stored(h,raw,old):
        x=by[h]
        assert abs(x['contrast']-raw)<1e-10 and abs(x['edits']-old)<1e-10
        return x
    matched={}
    _,blocks=unpack()
    for role in ('introduction','figure'):
        orig=[];gen=[]
        for r in blocks.values():
            for origin,rows in [('original',orig),('generated',gen)]:
                item=r['cells'][role,'equal',origin]
                assert item['status']=='ok'
                rows.append(stored(item['hash'],item['base'],item['phrase']))
        assert len(orig)==len(gen)==40
        matched[role]=statement(orig,gen,role+'120',cfg,METHODS,paired=True)
    articles,_=ingest(None)
    figures={};views={}
    for group in ('all','cue'):
        selected=sample(articles,'test',group,True,True)
        for form in ('raw','spaced'):
            rows={'original':[],'paraphrase':[]}
            for a in selected.values():
                for arm in rows:
                    v=a[arm][120,form]
                    rows[arm].append(stored(v['hash'],v['contrast'],v['edits']))
            figures[group+'-'+form]=statement(rows['original'],rows['paraphrase'],'figure120',cfg,METHODS,paired=True)
            if group=='all':views[form]=rows
    # Only portable parameters and counts from independent earlier panels.
    package=dict(words=120,normal=ref['normal'],bounds={k:cfg[k]['cross'] for k in ['archive','introduction120','figure120']},
                 matched={},historical={},figure={})
    for role in ('introduction','figure'):
        y=package['historical'][role+'120']={}
        z=package['matched'][role+'120']={}
        for p in BUDGETS:
            hits=matched[role]['methods']['cross']['physics-'+p]
            assert hits['cutoff']==ref['physics'][role]['cross'][p]
            z[p]=dict(threshold=hits['cutoff'],original=hits['fp'],draft=hits['tp'])
            y[p]={domain:historical['strict-'+role]['methods']['cross'][domain+'-'+p]['fp'] for domain in ('physics','general')}
    for p in BUDGETS:
        a,b=[figures['all-'+form]['methods']['cross']['physics-'+p] for form in ['raw','spaced']]
        assert a['fp'][1]==a['tp'][1]==b['fp'][1]==b['tp'][1]==600
        def changes(arm):
            return sum((x['cross']>a['cutoff'])!=(y['cross']>b['cutoff']) for x,y in
                       zip(views['raw'][arm],views['spaced'][arm],strict=True))
        package['figure'][p]=dict(threshold=a['cutoff'],original=a['fp'],revised=a['tp'],
                 normalizedOriginal=b['fp'],normalizedRevised=b['tp'],
                 changedOriginal=changes('original'),changedRevised=changes('paraphrase'))
    return dict(article=article,transfer=external,earlier=historical,notes=matched,figure=figures,reference=fingerprint(package)),package

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path,nargs='?')
    p.add_argument('--cached',action='store_true')
    p.add_argument('--verify-inputs',action='store_true')
    a=p.parse_args()
    if bool(a.directory)==a.cached or a.cached and a.verify_inputs:p.error('Specify a cache path or --cached.')
    if a.directory:score_inputs(a.directory,a.verify_inputs)
    if not a.verify_inputs:
        report,product=generate()
        save(REPORT,report,a.cached)
        save(PACKAGE,product,a.cached)
        print('Frozen application references',report['reference'])
