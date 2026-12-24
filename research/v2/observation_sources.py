"""Freeze a new CC BY article panel for selected observation matching and transfer checks."""
import argparse,json
from pathlib import Path
from conditions_sources import previous,LIST as PREVIOUS
from measurement_sources import HERE,QUERIES,table,build_index,validate,eligible,collect,digest
DIR=HERE/'observations'
LIST=DIR/'index.csv'
TOPICS={**QUERIES,
        'emission':'(TITLE:"light emitting" OR TITLE:laser* OR TITLE:microcavity OR TITLE:"optical gain")',
        'electronic':'(TITLE:"field effect" OR TITLE:transistor* OR TITLE:"solar cells" OR TITLE:photovoltaic*)'}
PREFIX='observable-and-conditions:'
COUNT=850
def past():
    return previous()+table(PREVIOUS)
def check():
    validate(history=past,queries=TOPICS,extra=DIR)
    data=table(LIST)
    spec=json.loads((DIR/'search.json').read_bytes())
    assert set(spec)==set(TOPICS)=={r['split'] for r in data}
    for key,v in spec.items():
        ids=[r['paper'] for r in data if r['split']==key]
        assert len(ids)==min(COUNT,v['eligible'])
        assert ids==sorted(ids,key=lambda p:digest((PREFIX+p).encode()))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',nargs='?',type=Path)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--select',action='store_true')
    g.add_argument('--cached',action='store_true')
    a=p.parse_args()
    if a.cached:
        if a.cache:p.error('Do not supply path with --cached')
        check()
    elif not a.cache:p.error('Supply a cache path')
    elif a.select:
        if (a.cache/'observations'/'index.json').exists() or LIST.exists() or (DIR/'search.json').exists():
            p.error('Source list already frozen')
        build_index(a.cache,history=past,queries=TOPICS,extra=DIR,folder='observations',seed=PREFIX,limit=COUNT)
    else:
        if not LIST.is_file() and not (a.cache/'observations'/'index.json').exists():p.error('Select a panel first')
        collect(a.cache,'observations',LIST,eligible)
        check()
