"""Export observable counts only for the reader navigation panel."""
import sys
from reader_study import ROOT,LOCK,REPORT,read,digest,save

def publish(check):
    record=read(REPORT)
    assert record['lock']==digest(LOCK) and record['admitted'] and all(record['criteria'].values())
    def rows(row):
        return {k:[row[k].get('after',0),row[k]['n']] for k in ('first','top3','abstain')}
    h=record['held']
    result=dict(papers=h['papers'],study=digest(REPORT),overall=rows(h['overall']),
           prompts={k:rows(v) for k,v in h['questions'].items()})
    save(ROOT/'lib/reading-reference.json',result,check)
    print(h['papers'],'papers',result['overall'])

if __name__=='__main__':publish('--check' in sys.argv)
