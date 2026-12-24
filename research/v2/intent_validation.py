"""Post-test audit of alternative span labels and recognition attrition. No raw text export."""
from collections import Counter
import argparse
from pathlib import Path
from intent_input import BASE,SETS,file,origin,check,PUBLIC,annotations,save,read,sha
from intent_eval import location
PATH=BASE/'sensitivity.json'
def audit(directory,k):
    p=directory/origin(k)
    check(p,PUBLIC[origin(k)][1])
    raw=read(p)
    inputs=read(file(k))['rows']
    counts=Counter()
    primaries=[];alternatives=[];fallback=[]
    agree=[0,0,0]
    for z,r in zip(raw.values(),inputs,strict=True):
        assert sha(z['arxiv-id'].encode())==r['paper']
        annot=annotations(z)
        assert annot==r['annotation']
        if 'skip' in annot:counts['omitted']+=1
        else:
            assert None not in annot['kinds'] and any(annot['labels'])
            counts['oneKind']+=int(len(annot['kinds'])==1)
            counts['contentPlus']+=int(len(annot['kinds'])>1 and annot['content'])
            counts['repeated']+=int(r.get('ambiguous',False))
            counts['unmatchedContent']+=int(annot['content'] and not r['ok'])
            counts['unmatched']+=int(not r['ok'])
            # Conservative end-to-end sensitivity. No precise word highlights
            # are credited in either version unless one complete pair survived.
            fallback.append(r if r['ok'] else {**r,'marks':{m:[[],[]] for m in r['marks']},'spans':0})
        for n in (1,2):
            key='edits-combination-'+str(n)
            if not z.get(key):continue
            alt=annotations({**z,'edits-combination-0':z[key]})
            counts['alternatives']+=1
            counts['someMissingIntents']+=int(None in alt.get('kinds',{}))
            if 'skip' in annot or 'skip' in alt:continue
            primaries.append(r)
            alternatives.append({**r,'annotation':alt})
            for x,y in zip(annot['labels'],alt['labels'],strict=True):
                agree[0]+=len(set(x)&set(y))
                agree[1]+=len(x);agree[2]+=len(y)
    return dict(counts=counts,primaryRepeated=location(primaries),alternatives=location(alternatives),
          agreement=agree,conservative=location(fallback))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    results={k:audit(a.cache,k) for k in SETS}
    save(PATH,results,a.check)
    print(results['test']['counts'])
