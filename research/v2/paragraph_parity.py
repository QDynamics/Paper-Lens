"""Replay the shipped UI and CLI paragraph module on public, single-paragraph inputs."""
import argparse,json,subprocess,tempfile
from pathlib import Path
from paragraph_source import BASE,HERE,save,sha,selected,db_for,dh
from paragraph_score import cached,SCORES
from paragraph_reference import CLIENT

def check_parity(d,check):
    panel,scores=cached()
    db=db_for(d)
    n=slots=clipped=0
    with tempfile.TemporaryFile() as f:
        for v,q in zip(selected(db,d),panel,strict=True):
            assert v['id']==q['id'] and sha(v['text'])==q['digest']
            if q.get('skip'):continue
            parts=[]
            for k in q['slots']:
                r=scores[k['index']]
                parts.append(dict(hash=r['hash'],signal=r['desklib']))
            n+=1;slots+=len(parts)
            clipped+=any(z['signal']['clipped'] for z in parts)
            f.write(json.dumps(dict(id=q['id'],text=v['text'],parts=parts),separators=(',',':')).encode()+b'\n')
        db.close()
        f.seek(0)
        r=subprocess.run(['node',str(HERE/'paragraph-parity.cjs')],stdin=f,check=True,stdout=subprocess.PIPE)
    obj=json.loads(r.stdout)
    assert obj==dict(n=n,slots=slots,tests=4*n,clipped=clipped)
    save(BASE/'parity.json',dict(reference=dh(CLIENT),scores=dh(SCORES),**obj),check)
    print('Paragraph parity',obj,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    check_parity(a.cache,a.check)
