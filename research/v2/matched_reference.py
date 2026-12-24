"""Publish aggregate, per-setting outcomes for the frozen note-drafting challenge."""
import sys
from matched import save
from strict_eval import read
from measure import ROOT

def extract():
    record=read('matched-evaluation.json')
    data={}
    for role,key,mode in [('abstract','abstract0','app'),('introduction','introduction120','equal'),
                          ('figure','figure120','equal')]:
        q=record['all'][mode]['roles'][role]
        assert q['compared']==40 and q['skipped']==0
        by=data[key]={}
        for m,t in q['methods'].items():
            by[m]={}
            for p in ('p05','p01'):
                s=t[p]
                assert s['cutoff']==record['bounds'][role][m][p] and s['tpr'][1]==s['fpr'][1]==40
                by[m][p]=dict(threshold=s['cutoff'],original=s['fpr'],draft=s['tpr'])
    return data
if __name__=='__main__':
    data=extract()
    save(ROOT/'lib/matched-reference.json',data,'--check' in sys.argv)
    print('Matched controls',len(data),'roles')
