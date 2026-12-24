"""§47. No refitting. Compare fixed choices on paired groups, preserving every skipped observation."""
import argparse
import gzip
import json
from pathlib import Path
import numpy as np
from length_inputs import verify,ARMS,HERE,INPUT,DEV,encode,sha
from length_scores import verify_scores,SCORES,RUNTIME,CLASSIFIERS,ARCHIVE,read,staged
from notes_transfer import compare,CHANNELS,BUDGETS
from new_revision_eval import comparison,select,changes

RESULT=HERE/'length-results.json'
REPEAT=HERE/'length-repeat.json'
FINAL=list(ARMS[1:])
PAIR=['original','rewrite']

def repeat(stage):
    data,clock=staged(stage)
    verify_scores(data,clock)
    assert data==gzip.decompress(SCORES.read_bytes())
    return clock

def verify_repeat():
    clock=REPEAT.read_bytes()
    verify_scores(clock=clock)
    assert json.loads(clock)['scores']==read(RUNTIME)['scores']
    return sha(clock)

def readings(rows, label, arms):
    panel=[[r['notes'][k] for k in arms] for r in rows]
    return compare('length-'+label,panel,arms)

def only_ready(rows,arms):
    return [x for x in rows if all(x['notes'][k]['state']=='ready' for k in arms)]

def fields(rows,table,use_app=False):
    result=[]
    for x in rows:
        r=dict(code=x['code'],number=x['number'],fields={})
        for arm,item in x['fields'].items():
            v=r['fields'][arm]={'n':item['n']}
            if 'skip' in item:
                v['skip']=item['skip']
                continue
            w=table[(item.get('release',item) if use_app else item)['id']]
            v['scores']={'combined':w['values']['combined']}
            v['clipped']=any(w[k]['clipped'] for k in CLASSIFIERS)
            for k in CLASSIFIERS:
                if not w[k]['clipped']:v['scores'][k]=w[k]['margin']
            if arm!='initial':
                edits=x['edits'][arm]
                if 'skip' in edits:
                    v['skip']=edits['skip']
                else:
                    v['clues']=edits['hints']
                    v['counts']=edits['alignment']
                    for m in ['amount','half','final']:v['scores'][m]=edits[m]
            if use_app and x['notes'][arm]['state']=='ready':
                for k in CHANNELS:
                    assert x['notes'][arm]['p05'][k]['raw']==w['values'][k]
        result.append(r)
    return result

def six(rows,cuts):
    good,meta=select(rows,FINAL)
    result={'cohort':meta}
    if len(good)>1:
        result.update(changes=changes(good,cuts),
                      comparisons={k:comparison(good,k,cuts) for k in ['light','rewrite']})
    return result

def differences(a,b,cuts):
    # Compare only paired output scores. 'initial' was not an endpoint.
    out={}
    for m in ('combined','desklib','luca'):
        def value(x):return x[m]['margin'] if m in CLASSIFIERS else x['values'][m]
        v=value(a)
        w=value(b)
        out[m]={'difference':w-v, 'flags':{p:[v>cuts[m][p],w>cuts[m][p]] for p in BUDGETS}}
    return out

def repeat_controls(rows,table,cuts):
    previous={r['id']:r for r in map(json.loads,gzip.decompress(ARCHIVE.read_bytes()).splitlines())}
    prior={}
    spaces={}
    for row in rows:
        for arm,v in row['fields'].items():
            if 'skip' in v:continue
            rid=v['id']
            s=table[rid]
            if arm in ('original','initial'):
                old=previous[rid.removeprefix('qt-')]
                assert old['hash']==s['hash'] and old['n']==s['n'] and old['values']==s['values']
                prior[rid]=differences(old,s,cuts)
            if 'release' in v:
                new=table[v['release']['id']]
                spaces[rid]=dict(offsets=v['release']['spaces'],scores=differences(s,new,cuts))
                assert v['hash']!=new['hash'] and s['n']==new['n']
    summary={}
    for m in sorted(CLASSIFIERS):
        summary[m]=dict(changed=sum(x[m]['difference']!=0 for x in prior.values()),
             largest=max(abs(x[m]['difference']) for x in prior.values()),
             flips={b:[k for k,x in prior.items() if len(set(x[m]['flags'][b]))==2] for b in BUDGETS})
    return dict(unchangedInputs=len(prior),differentBatches=summary,detail=prior,punctuation=spaces)

def evaluate():
    rows=verify()
    table=verify_scores()
    timing=verify_repeat()
    cuts=read(DEV)['cuts']
    ids=[x['number'] for x in rows]
    assert ids==list(range(61,116))
    aliases=[x['number'] for x in rows if any(any(v['match'].values()) for v in x['notes'].values())]
    measurements={'all':readings(rows,'all',FINAL),
                  'two':readings(rows,'two',PAIR)}
    close=[x for x in rows if abs(x['fields']['original']['n']-x['fields']['rewrite']['n'])<=10]
    measurements['within10']=readings(close,'within10',PAIR)
    for with_initial in (True,False):
        q=[x for x in rows if (120<=x['fields']['initial']['n']<=260)==with_initial]
        tag='initialIn' if with_initial else 'initialOut'
        measurements[tag]=readings(q,tag,FINAL)
        measurements[tag+'Two']=readings(q,tag+'Two',PAIR)
    if aliases:
        measurements['withoutDuplicates']=readings([x for x in rows if x['number'] not in aliases],
            'no-duplicates',FINAL)
    participants={x['number'] for x in only_ready(rows,FINAL)}
    assert measurements['all']['n']==len(participants)
    stage=fields(rows,table)
    app=fields(rows,table,True)
    associated=[x for x in stage if x['number'] in participants]
    labels={k:[x['number'] for x in only_ready(q,arms)] for k,q,arms in
            (('all',rows,FINAL),('two',rows,PAIR),('within10',close,PAIR))}
    distributions={}
    for k in ARMS:
        lengths=[r['fields'][k]['n'] for r in rows]
        distributions[k]=dict(min=min(lengths),max=max(lengths),median=float(np.median(lengths)),
            q=np.quantile(lengths,[.25,.75]).tolist())
    ret=dict(schema='paper-lens-length-results/1', source=sha(INPUT.read_bytes()),
             scoreRecord=sha(SCORES.read_bytes()), code=sha(Path(__file__).read_bytes()),
             replay=timing, times=sha(RUNTIME.read_bytes()), overlaps=aliases, papers=labels,
             length=distributions, notes=measurements, revision=six(stage,cuts),
             intersection=six(associated,cuts),app=six(app,cuts),
             repeated=repeat_controls(rows,table,cuts))
    return encode(ret)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repeat-stage',type=Path,help='Second independent run on unchanged inputs, in the original order.')
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__:p.error('Assertions required.')
    if a.record and (RESULT.exists() or REPEAT.exists()):raise FileExistsError('Existing follow-up.')
    if a.record and not a.repeat_stage:p.error('Re-run both local classifiers first.')
    if a.repeat_stage:
        clock=repeat(a.repeat_stage)
        if a.record:
            with REPEAT.open('xb') as f:f.write(clock)
    buf=evaluate()
    if a.record:
        with RESULT.open('xb') as f:f.write(buf)
    assert RESULT.read_bytes()==buf
    data=json.loads(buf)
    print('Checked',data['revision']['cohort']['total'],'papers in two passes, digest',sha(buf))

if __name__=='__main__':main()
