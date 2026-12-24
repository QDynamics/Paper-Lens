"""§53. Rebuild mixed-text overlap masks, using only the three public versions."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryFile

from intro_inputs import saved, FILE, ARMS
from whole_input import HERE, ROOT, enc, sha, OUT, load

SOURCE = ROOT / "ui" / "overlap-core.js"
JS = HERE / "mix-positions.cjs"
DATA = HERE / "mix-positions.jsonl.gz"
LENGTHS = (6, 10, 18)


def meta():
    files = (FILE, JS, SOURCE, HERE / "mix_positions.py", HERE / "transfer.py")
    return dict(schema="paper-lens-overlap/1", lengths=list(LENGTHS),
                files={f.relative_to(ROOT).as_posix(): sha(f.read_bytes()) for f in files})


def indices():
    data = [r for r in saved() if r["dataset"] == "aig"]
    assert len(data) == 10821
    return list(zip(data[::3], data[1::3], data[2::3], strict=True))


def aligned(cache, triples):
    from transfer import aig
    log = {}
    raw = iter(aig(cache, log))
    for group in triples:
        items = []
        for d, side in zip(group, ARMS, strict=True):
            rec = next(raw)
            assert (rec["origin"], rec["paper"], rec["domain"]) == (side, d["paper"], d["domain"])
            t = rec["text"].removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
            assert sha(t.encode()) == d["digest"]
            items.append(dict(text=t, tokens=d["tokens"], digest=d["digest"]))
        yield dict(paper=group[-1]["paper"], items=items)
    assert next(raw, None) is None and log["aig"] == load(OUT / "transfer-input.json")["aig"]


def words(item, locations):
    src = item["text"].encode("utf-16-le")
    assert len(locations) == item["tokens"]
    out = []
    last, paragraph = 0, -1
    for i, j, p in locations:
        assert last <= i < j <= len(src)//2 and p >= paragraph and p >= 0
        word = src[2*i:2*j].decode("utf-16-le")
        assert word and not any(c.isspace() for c in word)
        out.append((p, word))
        last, paragraph = j, p
    return out


def runs(parsed, k):
    # Exhaust all k-tuples of literal words. A tuple cannot cross a paragraph.
    for start in range(len(parsed)-k+1):
        if parsed[start][0] == parsed[start+k-1][0]:
            yield start, tuple(t[1] for t in parsed[start:start+k])


def brute(docs, k):
    left, right, query = [list(runs(t, k)) for t in docs]
    ref1, ref2 = ({s for i, s in side} for side in (left, right))
    n = len(docs[2])
    a, b, ok = set(), set(), set()
    for i, part in query:
        positions = range(i, i+k)
        ok.update(positions)
        if part in ref1:
            a.update(positions)
        if part in ref2:
            b.update(positions)
    mask = "".join(str((j in a) + 2*(j in b)) for j in range(n))
    return dict(masks=mask, valid=list(map(bool, (left, right, query))),
                witnesses=len(a)+len(b), isolated=n-len(ok))


def compare(cache, triples):
    with TemporaryFile() as source, TemporaryFile() as results:
        requests = list(aligned(cache, triples))
        for request in requests:
            # ASCII JSON keeps Unicode separators inside one input record.
            source.write((json.dumps(request, ensure_ascii=True) + "\n").encode("ascii"))
        source.seek(0)
        subprocess.run(["node", str(JS)], cwd=ROOT, stdin=source, stdout=results, check=True)
        results.seek(0)
        for req, raw in zip(requests, results, strict=True):
            record = json.loads(raw)
            assert req["paper"] == record["paper"]
            docs = [words(t, loc) for t, loc in zip(req["items"], record.pop("indices"), strict=True)]
            for k in LENGTHS:
                proof = brute(docs, k)
                assert all(record["checks"][str(k)][j] == x for j, x in proof.items()), (req["paper"], k)
            yield record


def confirm(records, triples):
    assert len(records) == len(triples) == 3607
    for row, (_, _, d) in zip(records, triples, strict=True):
        assert set(row) == {"paper", "checks"} and row["paper"] == d["paper"]
        assert set(row["checks"]) == set(map(str, LENGTHS))
        shorter = None
        for length in LENGTHS:
            check = row["checks"][str(length)]
            mask = check["masks"]
            assert set(check) == {"masks", "counts", "valid", "isolated", "witnesses", "repeated", "otherGaps"}
            assert len(mask) == d["tokens"] and set(mask) <= set("0123")
            assert check["counts"] == [mask.count(str(j)) for j in range(4)]
            z, a, b, both = check["counts"]
            assert 0 <= check["isolated"] <= z
            assert len(check["valid"]) == 3 and all(type(x) is bool for x in check["valid"])
            assert check["valid"][2] == (check["isolated"] < len(mask))
            if not check["valid"][0]:
                assert not a+both
            if not check["valid"][1]:
                assert not b+both
            assert check["witnesses"] == a+b+2*both
            for key in ("repeated", "otherGaps"):
                assert 0 <= check[key] <= check["witnesses"]
            if shorter is not None:
                assert all((int(y) & int(x)) == int(y) for x, y in zip(shorter, mask, strict=True))
            shorter = mask
    return records


def read():
    head, *rows = map(json.loads, gzip.decompress(DATA.read_bytes()).splitlines())
    assert head == meta()
    return confirm(rows, indices())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path)
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    if not __debug__ or args.record and (DATA.exists() or not args.cache):
        p.error("Use assertions. Recording requires source materials and a new output path.")
    if args.cache:
        groups = indices()
        checked = confirm(list(compare(args.cache, groups)), groups)
        if args.record:
            blob = gzip.compress(enc(meta()) + b"".join(map(enc, checked)), mtime=0)
            with DATA.open("xb") as f:
                f.write(blob)
        assert checked == read()
    entries = read()
    print("Verified", len(entries), "triples", sum(len(r["checks"]["10"]["masks"]) for r in entries),
          "target words", sha(DATA.read_bytes()))
