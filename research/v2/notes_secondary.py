"""Post hoc two-arm analysis. The original, empty three-arm result remains in notes-results."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from notes_transfer import HERE, LEDGER, RESULT, validate, compare, encode

OUT = HERE/'notes-light-only.json'

def summary():
    payload = gzip.decompress(LEDGER.read_bytes())
    main = json.loads(RESULT.read_bytes())
    assert main['panels']['quantum']['n'] == 0
    assert main['ledger'] == hashlib.sha256(payload).hexdigest()
    header,rows,blocked = validate(payload)
    panel = [[rows[k] for k in keys] for keys in header['panels']['quantum']]
    assert not blocked and len(panel) == 60
    sizes = [r[2]['n'] for r in panel]
    assert max(sizes)<120
    # Use only the original 60 rows, with the first two arms in the original order.
    paired = [r[:2] for r in panel]
    return encode(dict(schema='paper-lens-notes-light/1', previous=hashlib.sha256(RESULT.read_bytes()).hexdigest(),
        status='post hoc', rewriteLengths=sizes,
        results=compare('quantum-light-only',paired,['original','light'])))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true')
    a=p.parse_args()
    if not __debug__:p.error('Assertions required.')
    payload=summary()
    if a.record:
        with OUT.open('xb') as f:f.write(payload)
    assert OUT.read_bytes()==payload
    print('Checked light-only follow-up',hashlib.sha256(payload).hexdigest())
