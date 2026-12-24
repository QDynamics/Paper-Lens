"""Audit position alignment for measured prefix choices and reconstituted classifier reports."""
import argparse
from collections import Counter,defaultdict
import csv
import io
import json

from edge_location import HERE, QUICK, REPORTS, verify, retained, validated, sha, enc
from edge_metrics import tags, mask

PATH=HERE/'edge-position-summary.json'
SHEET=HERE/'edge-positions.csv'
FIELDS=('attempts','completed','skipped','oldWords','aligned','errors','unaligned','newWrong',
        'compared','uncertain','noMatchedRun','repeated','characters','conflict','trueMoved',
        'alignedMoved','missedMoved','tables','switchTables')

def summarize(records,items,reports):
    totals=verify(records,items,reports)
    by=defaultdict(Counter)
    for row in items:
        i,k=row['idx'],row['center']
        r=records[i]
        scope=r['panels'][str(k)]
        for mode,values in row['results'].items():
            method,budget=mode.split('-')
            for j,(a,c,v) in enumerate(zip(scope[:-1],scope[1:],values,strict=True)):
                n=a['n']
                x,y=(mask(q,method,int(budget=='p01')) for q in (a,c))
                moved=None if x is None or y is None else ((x^y)&((1<<n)-1)).bit_count()
                value=Counter(attempts=1,oldWords=n)
                if v is None:value.update(skipped=1,unaligned=n)
                else:
                    co=v['counts']
                    why=v['totals']
                    g=sum(co[1:])
                    bad_new=sum(int(end>n) for start,end,_ in v['runs'])
                    miss=n-g+bad_new
                    assert 0<=miss<=n
                    value.update(completed=1,aligned=g,errors=v['errors'],newWrong=bad_new,
                         unaligned=miss,compared=sum(co[1:5]),uncertain=co[5],tables=v['groups'],
                         switchTables=int(v['grid'] is not None),noMatchedRun=why[0],repeated=why[1],
                         characters=why[2],conflict=why[3])
                    assert sum(why[:4])==miss+1-bad_new
                    if v['errors']==0:
                        if moved is None:assert co[5]==g
                        else:assert co[5]==0 and co[1]+co[2]<=moved
                    if k==90 and j==1 and moved is not None:
                        # The four recorded combinations are recomputed in edge_replay.
                        truth=a['decision'][method][int(budget=='p01')]['grid']+c['decision'][method][int(budget=='p01')]['grid']
                        assert truth==v['grid']
                if moved is not None:
                    hits=v['counts'][1]+v['counts'][2] if v else 0
                    value.update(trueMoved=moved,alignedMoved=hits,missedMoved=moved-hits)
                for panel in ['total',*tags(r)]:
                    by[(panel,k,j,method,budget)].update(value)
    summary=Counter()
    merged=[]
    for (tag,k,j,m,p),rec in sorted(by.items()):
        assert set(rec)<=set(FIELDS)
        assert rec['oldWords']==rec['aligned']+rec['unaligned']-rec['newWrong']
        assert rec['attempts']==rec['skipped']+rec['completed']
        assert rec['aligned']==rec['compared']+rec['uncertain']
        if tag=='total':summary.update(rec)
        merged.append(dict(group=tag,center=k,start=k-2+j,method=m,budget=p,**{f:rec[f] for f in FIELDS}))
    assert [totals.get(k,0) for k in ('requests','old','matched','errors','altered')]==[
           summary[k] for k in ('attempts','oldWords','aligned','errors','alignedMoved')]
    return {k:summary[k] for k in FIELDS},merged

def main(record):
    rows,_,_=validated()
    quick,q=summarize(rows,retained(False),False)
    external,e=summarize(rows,retained(True),True)
    groups=q+e
    p=io.StringIO(newline='')
    w=csv.DictWriter(p,fieldnames=groups[0].keys(),lineterminator='\n')
    w.writeheader()
    w.writerows(groups)
    data=p.getvalue().encode('utf8')
    summary=dict(schema='paper-lens-positions/1',quick=quick,reports=external,rows=len(groups),
        files={f.name:sha(f.read_bytes()) for f in [QUICK,REPORTS,HERE/'edge_position_tables.py']},csv=sha(data))
    if record:
        with PATH.open('xb') as f:f.write(enc(summary))
        with SHEET.open('xb') as f:f.write(data)
    assert json.loads(PATH.read_bytes())==summary and SHEET.read_bytes()==data
    print('Known coordinates, full application',quick,'saved detector readings',external)
    if any(g[k] for g in [quick,external] for k in ['errors','newWrong']):
        raise SystemExit('Investigate incorrect correspondences. Totals retained.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__ or a.record and (PATH.exists() or SHEET.exists()):
        p.error('Use assertions and record to fresh paths.')
    main(a.record)
