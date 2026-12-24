"""New historic papers for paired inspection and controlled editing. Fetch only published text."""
import argparse
from pathlib import Path
import json
from measurement_sources import (HERE,older,QUERIES,INDEX,table,build_index,validate,
                                 eligible,collect,digest)

DIR=HERE/'conditions'
LIST=DIR/'index.csv'
TOPICS={**QUERIES,'sensing':'(TITLE:photodetector* OR TITLE:magnetoresist* OR TITLE:"piezoelectric sensor" OR TITLE:"resonant sensor" OR TITLE:"resonance sensor" OR TITLE:"displacement sensor" OR TITLE:"magnetic field sensor")'}
PREFIX='bench-check:'
COUNT=800

def previous():
    return older()+table(INDEX)

def check():
    validate(history=previous,queries=TOPICS,extra=DIR)
    rows=table(LIST)
    by=json.loads((DIR/'search.json').read_bytes())
    assert set(TOPICS)==set(by)=={r['split'] for r in rows}
    for key,v in by.items():
        ids=[r['paper'] for r in rows if r['split']==key]
        assert len(ids)==min(COUNT,v['eligible'])
        assert ids==sorted(ids,key=lambda p:digest((PREFIX+p).encode()))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',nargs='?',type=Path)
    p.add_argument('--select',action='store_true')
    p.add_argument('--cached',action='store_true')
    a=p.parse_args()
    if a.cached:
        if a.select or a.directory:p.error('No source path with --cached')
        return check()
    if not a.directory:p.error('Supply a cache folder')
    feed=a.directory/'conditions'/'index.json'
    if a.select:
        if feed.exists() or LIST.exists() or (DIR/'search.json').exists():
            p.error('The published selection is already frozen.')
        build_index(a.directory,history=previous,queries=TOPICS,extra=DIR,
                    folder='conditions',seed=PREFIX,limit=COUNT)
        return
    if not LIST.exists() and not feed.is_file():
        p.error('No source list')
    collect(a.directory,'conditions',LIST,eligible)
    check()

if __name__=='__main__':main()
