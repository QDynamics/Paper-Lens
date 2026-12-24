"""Fixed conservative check using the first physics partition. No model fitting."""
from pathlib import Path
import json
import subprocess
import sys
import collections
import duckdb
from validation import join,REF
from measure import HERE,ROOT,OUT,load,reload,dump,thresholds,rate

ROLES={'abstract0':'abstract','introduction60':'short','introduction120':'body','figure60':'short','figure120':'body'}

def verify_overlap(d):
    # Pass only development records actually used. Rebuild the same centered
    # extracts. The 18-token rule is conservative, and cannot detect paraphrase.
    ids=set(json.loads((d/'development.json').read_text(encoding='utf8'))['ids'])
    db=duckdb.connect(config={'threads':3,'memory_limit':'1600MB'})
    db.execute('SET enable_progress_bar=false')
    dev=[]
    for source in ['arxiv','gpt-3.5-turbo','gemini-2.0-flash']:
        query='SELECT sha256(text), text FROM read_parquet(?) WHERE source=? ORDER BY 1 LIMIT 6600 OFFSET 4500'
        for ident,t in db.execute(query,[str(d/'academic_text.parquet'),source]).fetchall():
            if ident[:16] in ids:
                dev.append(dict(set='dev',text=t))
                ids.remove(ident[:16])
    assert not ids
    payload=b'\n'.join((d/x/'windows.jsonl').read_bytes().strip() for x in ['verified','','extra'])
    payload+=b'\n'+b'\n'.join(json.dumps(r).encode() for r in dev)
    run=subprocess.run(['node','--max-old-space-size=4096',str(HERE/'overlap.cjs')],input=payload,stdout=subprocess.PIPE,check=True)
    excluded=json.loads(run.stdout)
    dump(OUT/'physics-overlap.json',excluded)
    print('Excluded groups',len(excluded),collections.Counter(x for a in excluded.values() for x in a))
    return excluded

def point(rows,engine,threshold):
    hits=sum(x[engine]>threshold for x in rows)
    return dict(rate=rate(hits,len(rows)),perK=1000*hits/sum(x['n'] for x in rows) if rows else None)

def compare(rows,excluded,cached=False):
    previous=reload(OUT/'scores.csv.gz')
    positives={
        'abstract':{'quantum':[r for r in previous if r['set']=='abstract' and r['part']=='quantum' and r['origin']=='gpt-3.5-0301' and r['id'] not in {v['id'] for v in previous if v['set']=='abstract' and not v['complete']}]},
        **{panel:{source:[r for r in previous if r['set']==panel and r['part']=='test' and r['origin']==source and r['complete']]
           for source in ['gpt-3.5-turbo','gemini-2.0-flash']} for panel in ['short','body']}}
    challenge=json.loads((OUT/'challenge.json').read_text(encoding='utf8'))['rows']
    refs={}
    report={'overlap':len(excluded),'roles':{}}
    for role,panel in ROLES.items():
        allrows=[x for x in rows if x['origin']+str(x['size'])==role]
        eligible=[x for x in allrows if x['paper'] not in excluded and x['complete'] and (panel!='abstract' or 80<=x['n']<=360)]
        cal=[x for x in eligible if x['part']=='physics1']
        test=[x for x in eligible if x['part']=='physics2']
        assert len({x['paper'] for x in eligible})==len(eligible)
        roleReport=report['roles'][role]=dict(all=len(allrows),eligible=len(eligible),cal=len(cal),test=len(test),results={})
        print(role,'n',len(allrows),len(cal),len(test),flush=True)
        if len(cal)<100:continue
        opts=refs[role]=thresholds(cal,[e for e in REF[panel] if e!='coverage'])
        note=[r for r in challenge if r['ref']==panel and r['part']==('interpretation' if role.startswith('figure') else role.rstrip('0123456789')) and r['complete']]
        for engine,cfg in opts.items():
            res=roleReport['results'][engine]={}
            for budget in ('p05','p01'):
                base=REF[panel][engine][budget]
                bound=max(cfg[budget],base)
                rec=res[budget]=dict(base=base,role=cfg[budget],bound=bound,calibrated=point(cal,engine,bound),
                       unadjusted=point(test,engine,base),guarded=point(test,engine,bound),sensitivity={})
                for name,cs in {**positives[panel],'fiction':note}.items():
                    if cs:
                        rec['sensitivity'][name]=dict(unadjusted=point(cs,engine,base)['rate'],guarded=point(cs,engine,bound)['rate'])
            b=res['p05']
            print(' ',engine,'%.2f -> %.2f'%tuple(100*b[k]['rate'][2] for k in ['unadjusted','guarded']),
                  'sensitivity', {k:round(v['guarded'][2]*100,1) for k,v in b['sensitivity'].items()})
    for path,data in [(OUT/'physics-guard.json',report),(ROOT/'lib/physics-guard.json',refs)]:
        if cached:
            assert json.loads(path.read_text(encoding='utf8'))==data,path
        else:
            dump(path,data)
    print('Verified cached reference check' if cached else 'Saved physics reference check')

if __name__=='__main__':
    if sys.argv[1]=='--cached':
        compare(json.loads((OUT/'physics-scores.json').read_text(encoding='utf8')),json.loads((OUT/'physics-overlap.json').read_text(encoding='utf8')),True)
    else:
        folder=Path(sys.argv[1])
        compare(join(folder/'verified'),verify_overlap(folder))
