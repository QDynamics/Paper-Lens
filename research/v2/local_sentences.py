"""Replay the two archived score-only components through the shipping local-sentence path.

The scientific measurements remain fixed. Validate exact inputs, alignments and
raw channels in the exported report, without invoking any detector.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import trace_input as t
import trace_scores as sc
import trace_rendered as rendered
import local_probe as probe

def run(d):
    rows,_=sc.cached()
    scores=list(sc.records(sc.SCORES))
    _,changes=rendered.mapped()
    patch={(a['key'],a['at']):a for a in changes if a['sample']=='long'}
    lookup={v['hash']:v for v in t.read(rendered.LEDGER)['scores']}
    joined,cached=probe.cached()
    changed={k:[] for k in sc.CLASSIFIERS}
    used=set()
    expected={'documents':0,'sentences':0,'updated':0}
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out:
        for (sample,s,_),r in zip(t.included(d),rows,strict=True):
            assert sample['hash']==r['hash']==t.sha(s)
            if r['reason']!='ok':continue
            def slot(i,idx):
                data=scores[idx]
                correction=patch.get((r['key'],i))
                if correction:
                    assert data['hash']==correction['before']
                    data=lookup[correction['after']]
                    expected['updated']+=1
                step=joined.get((r['key'],i))
                if step:
                    assert step['before']==data['hash']
                    after=cached[step['after']]
                    used.add((r['key'],i))
                    for name in sc.CLASSIFIERS:
                        changed[name].append(abs(data[name]['margin']-after[name]['margin']))
                    data=after
                return [data['hash'],*(data[k] for k in sc.CLASSIFIERS)]
            one=dict(text=s,base=slot(0,r['base']),lines=[])
            for i,line in enumerate(r['lines']):
                one['lines'].append([line['i'],line['start'],line['end'],line['n'],slot(3*i+3,line['views'][2])])
            expected['documents']+=1
            expected['sentences']+=len(one['lines'])
            inp.write(json.dumps(one,separators=(',',':'),allow_nan=False).encode()+b'\n')
        inp.seek(0)
        subprocess.run(['node',str(t.HERE/'local-sentences.cjs'),*sc.CLASSIFIERS],stdin=inp,stdout=out,check=True)
        out.seek(0)
        check=json.load(out)
    assert expected['documents']==check['documents']==2419
    assert expected['sentences']==check['sentences']==19575
    assert check['rows']==expected['sentences']*len(sc.CLASSIFIERS)
    assert check['outputs']==expected['documents']*len(sc.CLASSIFIERS)
    assert used==set(joined)
    return {**check,'correctedStrings':expected['updated'],'rejoined':len(joined),
            'maximumDifferenceFromEarlierRendering':{k:max(v) for k,v in changed.items()},
            'source':t.dh(sc.SCORES),'patch':t.dh(rendered.LEDGER),'joined':t.dh(probe.SCORES)}

def cached():
    joined,_=probe.cached()
    r=t.read(probe.REPORT)
    assert r['rejoined']==len(joined) and r['joined']==t.dh(probe.SCORES)
    assert r['documents']==2419 and r['sentences']==19575
    assert r['engines']==list(sc.CLASSIFIERS)
    assert r['documents']*2==r['outputs'] and r['sentences']*2==r['rows']
    assert r['source']==t.dh(sc.SCORES) and r['patch']==t.dh(rendered.LEDGER)
    print(json.dumps(r,indent=2))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use ordinary Python with assertions')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path,nargs='?')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.root:t.save(probe.REPORT,run(a.root),a.check)
    cached()
