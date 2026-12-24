"""Sensitivity to the shipped length bounds and paper-first control definitions."""
import argparse,gzip,json
import numpy as np
from measure import HERE,ROOT,rate,bootstrap
from instrument_eval import settings,read_scores,control,cohort,enough,read,REPORT,PANEL,BUDGETS
from instrument_select import TOPICS,fingerprint,save
from snap_eval import group,FORMS,TASKS,available,archived,DEST
from note_transfer import RAW,REPORT as TRANSFER
from publish_notes import emit

FOLDER=HERE/'coverage'
OUT=FOLDER/'deployment.json'
def simultaneous(rows,cfg):
    assert set(rows)=={'abstract','introduction'}
    index={k:{v['paper']:v for v in arr} for k,arr in rows.items()}
    assert all(len(index[k])==len(arr) for k,arr in rows.items())
    papers=sorted(set(index['abstract'])&set(index['introduction']))
    result=dict(n=len(papers),ids=fingerprint(papers))
    for b in BUDGETS:
        hits={k:{p for p in papers if ref[p]['values']['note']>cfg[k]['methods']['note']['common'][b]}
             for k,ref in index.items()}
        a,i=hits.values()
        result[b]={k:rate(len(v),len(papers)) for k,v in [('abstract',a),('introduction',i),('both',a&i),('either',a|i)]}
    return result
def material_sensitivity(locked,score,cfg):
    shared=set(locked['shared']['sharedPromptOriginal'])
    assert len(shared)==9 and not locked['shared']['prompt'] and not locked['shared']['target']
    result={}
    for role in ('abstract','introduction','figure'):
        path='app' if role=='abstract' else 'equal'
        group=locked['comparisons'][role][path]
        samples={(x['paper'],x['arm']):x for x in score['records'] if x['role']==role and x['path']==path}
        def stats(exclude):
            pairs=[(samples[x['paper'],'original'],samples[x['paper'],'generated'])
                   for x in group['cases'] if x['paper'] not in exclude]
            return cohort(pairs,role,cfg[role]['methods'])
        check=stats(set())
        assert check['ids']==group['assessed']['ids']
        for method,ref in group['assessed']['methods'].items():
            assert check['methods'][method]['auc'][0]==ref['auc'][0]
        flagged={x['paper'] for x in group['cases'] if x['number'] in locked['suspects']}
        assert len(flagged)==4
        result[role]=dict(noShared=stats(shared),noSharedOrSuspect=stats(shared|flagged))
        assert result[role]['noShared']['n']==51
        print('sensitivity',role,[(n,m['n'],m['methods']['note']['common-p05']['fpr'][0],
                                   m['methods']['note']['common-p05']['tpr'][0]) for n,m in result[role].items()])
    return result

def subset():
    locked=read(REPORT)
    cfg,fixed=settings()
    panel=read(PANEL)
    score,_=read_scores()
    exclude=set(panel['picked'])|{z['paper'] for z in panel['items'] if z['reused']}
    papers={z['paper']:z['part'] for z in panel['items']}
    assert len(papers)==1325
    frames={}
    for role in ('abstract','introduction'):
        vals=[r for r in score['controls'] if r['role']==role and enough(r) and r['paper'] not in exclude and
              (80<=r['n']<=360 if role=='abstract' else r['size']==120)]
        assert control(vals,cfg[role]['methods'])['ids']==locked['extra']['groups'][role]['independent']['ids']
        frames[role]={**fixed[role],'extra':vals}
    out={}
    for phase in ('early','later','extra'):
        a=frames['abstract'][phase]
        selected=[r for r in a if 120<=r['n']<=260]
        scope=dict(all=a,eligible=selected,outside=[r for r in a if not 120<=r['n']<=260])
        if phase=='extra':
            scope.update({k:[r for r in selected if papers[r['paper']]==k] for k in TOPICS})
        stats={k:control(arr,cfg['abstract']['methods']) for k,arr in scope.items()}
        joint=simultaneous(dict(abstract=selected,introduction=frames['introduction'][phase]),cfg)
        out[phase]=dict(abstract=stats,joint=joint)
        print(phase,'abstracts',[(k,v['methods']['note']['common-p05']['fpr'][:2]) for k,v in stats.items()],
              'both roles',joint['n'],[(b,joint[b]['either'][:2]) for b in BUDGETS])
    pairs={}
    for arm in ('original','generated'):
        pairs[arm]=simultaneous({role:[v for v in score['records'] if v['arm']==arm and v['role']==role and
            v['path']==('app' if role=='abstract' else 'equal')] for role in frames},cfg)
        print(arm,pairs[arm]['p05']['either'][:2])
    return dict(groups=out,pairs=pairs,material=material_sensitivity(locked,score,cfg))
def transfer():
    extra=read(TRANSFER)
    data=json.loads(gzip.decompress(RAW.read_bytes()))
    earlier=read(DEST)['panels']
    source=[r for r in archived('test') if not r['excluded'] and r['register']=='prose']
    result={}
    for form in FORMS:
        panel=[r for r in source if r['form']==form]
        previous=extra['panels'][form]
        for r in panel:
            v=available(r,120)
            if not v:continue
            v['values'].update(zip(('introduction','figure'),data[v['hash']],strict=True))
        for task in TASKS:
            oldH,oldG,_=group([r for r in panel if available(r,120)],120,task)
            base=previous['tasks'][task]
            assert base['ids']==fingerprint([[v['id'] for v in arm] for arm in (oldH,oldG)])
            h,g,_=group(panel,120,task)
            assert {v['id'] for v in h}<={v['id'] for v in oldH}
            assert [v['id'] for v in g]==[v['id'] for v in oldG]
            removed=len(oldH)-len(h)
            assert task!='generated' or removed==0
            if task=='polished':
                assert not {v['paper'] for v in h}&{v['paper'] for v in panel if v['label']==1}
            methods={}
            for method,t in previous['cuts'].items():
                x,y=[np.array([available(r,120)['values'][method] for r in arr]) for arr in (h,g)]
                stat=methods[method]=dict(auc=bootstrap(x,y,task=='generated',1000))
                if method=='cross':
                    ref=earlier[form+'/prose/120']['screened'][task]['methods'][method]
                    assert abs(stat['auc'][0]-ref['auc'][0])<1e-12
                for b,cut in t.items():
                    stat[b]=dict(fpr=rate(int((x>cut).sum()),len(x)),tpr=rate(int((y>cut).sum()),len(y)))
                    assert stat[b]['tpr']==base['methods'][method]['validation'][b]['tpr']
            k=form+'/'+task
            result[k]=dict(originals=len(h),drafts=len(g),excludedOriginals=removed,
                  ids=fingerprint([[v['id'] for v in arm] for arm in (h,g)]),methods=methods)
            print(k,len(h),len(g),removed,{k:round(v['auc'][0],4) for k,v in methods.items()})
    return result

def publish(z,check):
    # A supplement to the original calibration, never consulted by the scorer.
    groups=z['length']['groups']
    def profile(b):
        return {k:dict(abstract=x['abstract']['eligible']['methods']['note']['common-'+b]['fpr'],
                       either=x['joint'][b]['either'],both=x['joint'][b]['both'])
                for k,x in groups.items()}
    audit=dict(budgets={b:profile(b) for b in BUDGETS},
               transfer={k:{'originals':v['originals'],'drafts':v['drafts'],
                            'auc':v['methods']['introduction']['auc']} for k,v in z['transfer'].items()})
    content="// Generated by research/v2/deployment_scope.py. Historical subsets only.\n'use strict';\n"
    content+='module.exports='+json.dumps(audit,allow_nan=False,separators=(',',':'))+';\n'
    emit(ROOT/'lib/note-scope.js',content,check)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    z=dict(length=subset(),transfer=transfer())
    if not a.check:FOLDER.mkdir(exist_ok=True)
    save(FOLDER/'materials.json',z['length'].pop('material'),a.check)
    save(OUT,z,a.check)
    publish(z,a.check)
