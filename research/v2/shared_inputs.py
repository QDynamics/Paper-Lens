"""Recover the exact paired evaluation sets and both reference channels of studies 41 and 49."""
from hashlib import sha256
from pathlib import Path
import json
import numpy as np

import cutoff_inputs as ci
import second_read as sr
from measure import ORIG, pairing, reload, select

HERE = ci.HERE
ROOT = sr.ROOT
OUT = ci.OUT
BUDGETS = ci.BUDGETS
METHODS = sr.LOCAL
LABELS = ("reference", "variant")


def signature(paths):
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths}


def sources():
    # The two previous analyses identify their own source files as well.
    first = ci.read(HERE/"cutoff-audit.json")["methods"]
    second = ci.read(HERE/"second-read.json")["sourceHashes"]
    paths = [HERE/x for x in first] + [ROOT/x for x in second]
    before = signature(paths)
    for filename, value in first.items():
        assert before["research/v2/"+filename] == value, filename
    assert all(before[k] == x for k, x in second.items())
    return {**before, **signature([HERE/n for n in (
        "shared-plan.md", "shared_inputs.py", "shared_math.py", "shared_eval.py", "second_read.py",
        "cutoff-audit.json", "cutoff_inputs.py", "cutoff_audit.py", "measure.py", "second-read.json",
        "results/physics-scores.json", "results/physics-overlap.json", "results/scores.csv.gz")])}


def entry(row, key=None):
    return (key if key is not None else row["paper"], row["hash"], [row[m] for m in METHODS])


def control_groups():
    rows = reload(OUT/"scores.csv.gz")
    base = {}
    for panel in ("abstract", "body"):
        cohort = select(rows, set=panel)
        good = pairing(cohort, 2) if panel == "abstract" else select(cohort, complete=True)
        base[panel] = [entry(v, "archive:"+str(v["id"])) for v in good
                       if v["part"] == "cal" and v["origin"] in ORIG]
    physics = ci.read(OUT/"physics-scores.json")
    exclude = ci.read(OUT/"physics-overlap.json")
    eligible = [r for r in physics if r["paper"] not in exclude and r["part"] == "physics1"
                and r["complete"] and (r["origin"] != "abstract" or 80 <= r["n"] <= 360)]
    result = {}
    for role in ("abstract0", "introduction120", "figure120"):
        c = [entry(v) for v in eligible if v["origin"]+str(v["size"]) == role]
        archive = base["abstract" if role == "abstract0" else "body"]
        assert len(archive) == (1862 if role == "abstract0" else 1000)
        assert len(c) == (198 if role == "abstract0" else 160)
        result[role] = [archive, c]
    return result


def paired_codes(h, v, t):
    # Desklib = high bit, Lukkinen = low bit. Both arms keep the original paper order.
    def digits(values):
        return (values > t).astype(np.int64) @ np.array([2, 1])
    return np.bincount(4*digits(h)+digits(v), minlength=16).reshape(4, 4)


def common():
    refs = control_groups()
    lookup = ci.read(HERE/"second-read.json")["experiments"]
    for k, role, offered, pairs, _ in [*sr.archived(), *sr.matched()]:
        old = lookup[k]
        a = [entry(h) for h, v in pairs]
        b = [entry(v) for h, v in pairs]
        assert len(pairs) == old["compared"] and offered == old["available"] and role == old["role"]
        assert old["fingerprints"] == [sr.ident(sorted((r[0], r[1]) for r in group)) for group in (a, b)]
        expected = {}
        for m in METHODS:
            for budget in BUDGETS:
                record = old[budget]
                expected[m, budget] = (record["thresholds"][m],
                    *(record["measurements"][m][side][0] for side in LABELS))
        p = ci.Panel(k, METHODS, refs[role], a, b, True, expected, dict(pairs=offered))
        meta, cal, h, v, bounds = p.confirm()
        for i, budget in enumerate(BUDGETS):
            full = np.array(old[budget]["pairedCodes"])
            assert full.shape == (8, 8)
            # Collapse only the quick-scan bit and check both local methods jointly.
            grid = full.reshape(2, 4, 2, 4).sum((0, 2))
            np.testing.assert_array_equal(grid, paired_codes(h, v, bounds[i]))
            np.testing.assert_array_equal(bounds[i], [old[budget]["thresholds"][m] for m in METHODS])
        yield meta, cal, h, v, bounds


def specialist():
    history = ci.read(HERE/"cutoff-audit.json")["panels"]
    for p in [*ci.abstracts(), *ci.figures()]:
        meta, cal, h, v, bounds = p.confirm()
        assert meta["paired"] and len(cal) == 1
        previous = history[p.name]
        for field in ("calibration", "originals", "variants", "source", "digests"):
            assert previous[field] == meta[field], p.name
        ix = [p.methods.index(m) for m in METHODS]
        for i, budget in enumerate(BUDGETS):
            for j in ix:
                r = previous["budgets"][budget][p.methods[j]]
                assert r["historicalCounts"] == [int((z[:, j] > bounds[i, j]).sum()) for z in (h, v)]
                assert r["cut"][0] == round(float(bounds[i, j]), 9)
        yield meta, [x[:, ix] for x in cal], h[:, ix], v[:, ix], bounds[:, ix]


def panels():
    seen = set()
    for group, data in ((49, common()), (41, specialist())):
        for meta, cal, h, v, bounds in data:
            assert meta["calibrationHashesSharedWithTest"] == 0, meta["name"]
            assert meta["name"] not in seen
            assert meta["paired"] and h.shape == v.shape == (meta["originals"], 2)
            assert all(len(x) > 0 and x.shape[1] == 2 for x in cal)
            seen.add(meta["name"])
            yield dict(meta, study=group), cal, h, v, bounds
    assert len(seen) == 23


if __name__ == "__main__":
    for r, *_ in panels():
        print(r["name"], r["calibration"], r["originals"], r["calibrationHashesSharedWithTest"])
