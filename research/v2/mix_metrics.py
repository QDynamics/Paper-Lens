"""§53. Compare the shipping flags to exact, exclusive phrase matches within triplets."""
import argparse
import json
import math

import numpy as np

from intro_review import ASTRO, SUMMARY, guarded, select
from mix_positions import DATA, LENGTHS, read
from whole_analysis import DRAWS, ident
from whole_fixed import CONFIG
from whole_input import BUDGETS, HERE, load, sha
from whole_replay import ALGORITHMS

TARGET = HERE / "mix-local.json"
SEED = 202612240644
GROUPS = ("all", "aig", "aig-equal", "field/"+ASTRO)
STEPS = ("flag", "coverageThenFlag", "meanThenFlag")
ITEMS = ("none", "a", "b", "shared")
FIELDS = ("a", "b", "ha", "hb", "fullB", "expectedB")
STATS = ("precisionB", "recallB", "f1B", "allRecallB", "randomRecallB", "recallGain")


def projection(text):
    """Counts in a half-open interval. No credit for shared or unresolved tokens."""
    return [text.count(str(x)) for x in range(4)]


def project(doc, mask, budget_index):
    # Retain all four placement classes, even at highlighted positions.
    assert len(mask) == doc["tokens"]
    scores = doc["score"]
    h = {k: scores[k][budget_index] if scores[k] else None for k in ALGORITHMS}
    common = [0]*4
    windows = 0
    flags = {k: [0]*4 for k in ALGORITHMS}
    crossing = {k: [0, 0, 0, 0] for k in ALGORITHMS}
    end = 0
    for b in doc["blocks"]:
        j, lo, n = b["id"], b["first"], b["n"]
        assert end <= lo and lo+n <= len(mask)
        end = lo+n
        marks = {k: r["codes"][j] if r else None for k, r in h.items()}
        if any(v is None for v in marks.values()):
            continue
        windows += 1
        tally = projection(mask[lo:end])
        assert sum(tally) == n
        common = [u+v for u, v in zip(common, tally, strict=True)]
        slot = int(bool(tally[1])) + 2*int(bool(tally[2]))
        for k, ok in marks.items():
            if ok:
                crossing[k][slot] += 1
                for i, v in enumerate(tally):
                    flags[k][i] += v
    cuts = {}
    p = BUDGETS[budget_index]
    for key, summary in h.items():
        higher = summary and summary["intro"]["above"]
        order = doc.get("ordered")
        cuts[key] = [True, higher, None if not order else
                     order[key]["mean"] > CONFIG["estimates"][key+"-physics"][p]["mean"]]
        if order:
            assert sum(common) == summary["checked"] and windows == len(doc["usable"])
            assert sum(flags[key]) == summary["alertWords"] and sum(crossing[key]) == summary["above"]
    return dict(common=common, flags=flags, crossing=crossing, cuts=cuts, windows=windows,
                complete=projection(mask))


def totals(t):
    return [sum(col) for col in zip(*t, strict=True)]


def sample(row, k, step):
    z, a, b, shared = row["common"]
    ha, hb = row["flags"][k][1:3] if row["cuts"][k][step] else (0, 0)
    # Exact mean under a uniform draw of the same number of labelled words
    # in this document. Pool only after conditioning on review effort.
    return (a, b, ha, hb, row["complete"][2], (ha+hb)*b/(a+b) if a+b else 0.0)


def outcomes(t):
    a, b, ha, hb, full, expected = t.T
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.column_stack((hb/(ha+hb), hb/b, 2*hb/(ha+hb+b), hb/full,
                                expected/b, (hb-expected)/b))


def ci(data):
    point = data[0]
    values = data[1:]
    valid = values[np.isfinite(values)]
    low, high = np.quantile(valid, [.025, .975]).tolist() if len(valid) else (None, None)
    return dict(value=float(point) if np.isfinite(point) else None,
                lo=low, hi=high, validDraws=len(valid))


def compare(panel, seed, draws=DRAWS):
    # Use common paper indices for all methods and scope decisions in a group.
    n = len(panel)
    scenarios = [(k, j) for k in ALGORITHMS for j in range(len(STEPS))]
    values = np.array([[sample(row, k, j) for k, j in scenarios] for row in panel], dtype=float)
    rng = np.random.default_rng(seed)
    x = values.reshape(n, -1)
    accumulator = [x.sum(axis=0, keepdims=True)]
    for i in range(0, draws, 80):
        m = min(80, draws-i)
        idx = rng.integers(0, n, size=(m, n)) + np.arange(m)[:, None]*n
        weights = np.bincount(idx.ravel(), minlength=m*n).reshape(m, n).astype(float)
        # Only the nine conditional expectations are non-integer. Sum in
        # explicit document order, independent of the BLAS thread setting.
        matrix = weights @ x
        matrix[:, 5::6] = np.einsum("ij,jk->ik", weights, x[:, 5::6], optimize=False)
        accumulator.append(matrix)
    sampled = np.vstack(accumulator).reshape(draws+1, len(scenarios), len(FIELDS))
    result = {}
    for col, (k, j) in enumerate(scenarios):
        controls = [r["cuts"][k][j] for r in panel]
        keep = [r for r, use in zip(panel, controls, strict=True) if use]
        flags = totals([r["flags"][k] for r in keep]) if keep else [0]*4
        crossing = totals([r["crossing"][k] for r in keep]) if keep else [0]*4
        flagged = [r for r in keep if sum(r["flags"][k])]
        events = sampled[:, col]
        exp = math.fsum(v[col][5] for v in values)
        events[0, 5] = exp
        sums = dict(zip(FIELDS, [*map(int, events[0, :5]), float(events[0, 5])], strict=True))
        assert (sums["ha"], sums["hb"]) == tuple(flags[1:3])
        table = outcomes(events)
        stats = {name: ci(table[:, i]) for i, name in enumerate(STATS)}
        if sums["b"]:
            assert math.isclose(stats["recallGain"]["value"], stats["recallB"]["value"]-stats["randomRecallB"]["value"], abs_tol=1e-12)
        result.setdefault(k, {})[STEPS[j]] = dict(
            groupEligible=sum(v is not None for v in controls) if j else sum(sum(v["common"]) > 0 for v in panel),
            aboveGroup=len(keep) if j else None, withFlag=len(flagged),
            anyB=sum(bool(v["flags"][k][2]) for v in flagged), flagged=flags,
            flagWindows=crossing, counts=sums, statistics=stats)
    return result


def rollup(docs, items, seed):
    known = totals([v["complete"] for v in docs])
    checked = totals([v["common"] for v in docs])
    assert all(a >= b for a, b in zip(known, checked, strict=True))
    assert known == totals([r["counts"] for r in items])
    return dict(complete=known, common=checked,
                comparable=sum(sum(r["common"]) > 0 for r in docs),
                usableBoth=sum(all(r["common"][1:3]) for r in docs),
                bothSources=sum(all(r["complete"][1:3]) for r in docs),
                validTriples=sum(all(r["valid"]) for r in items),
                isolated=sum(r["isolated"] for r in items),
                witnesses=sum(r["witnesses"] for r in items),
                repeated=sum(r["repeated"] for r in items),
                otherGaps=sum(r["otherGaps"] for r in items), seed=seed,
                windows=sum(r["windows"] for r in docs), results=compare(docs, seed))


def crosscheck(aggregate, ref, p):
    for key, results in aggregate["results"].items():
        published = ref["methods"][key][p]
        assert sum(aggregate["common"]) == ref["checked"]
        assert aggregate["windows"] == ref["windows"]
        assert results["flag"]["withFlag"] == published["any"]["above"][0]
        assert sum(results["flag"]["flagWindows"]) == published["any"]["alerts"]
        assert results["coverageThenFlag"]["aboveGroup"] == published["fraction"]["above"][0]
        assert results["meanThenFlag"]["aboveGroup"] == published["mean"]["above"][0]


def compute():
    records = {v["paper"]: v["checks"] for v in read()}
    h, summary = guarded()
    selected = select(h)
    groups = {"all": [r for r in h if r["dataset"] == "aig" and r["arm"] == "mixed"]}
    assert list(records) == [r["paper"] for r in groups["all"]]
    for key in GROUPS[1:]:
        groups[key] = selected[key]["items"]["mixed"]
    meta = dict(schema="paper-lens-overlap-performance/1", papers=len(records), draws=DRAWS,
                columns=ITEMS, methods=ALGORITHMS, lengths=LENGTHS,
                files={p.name: sha(p.read_bytes()) for p in
                       (SUMMARY, DATA, HERE/"mix_metrics.py", HERE/"intro_review.py", HERE/"whole_fixed.py")},
                panels={})
    for name, docs in groups.items():
        ids = ident([d["paper"] for d in docs])
        assert len(docs) == len(set(v["paper"] for v in docs))
        block = meta["panels"][name] = dict(n=len(docs), paperIDs=ids, checks={})
        if name != "all":
            ref = summary["panels"][name]["arms"]["mixed"]
            assert ref["paperIDs"] == ids and ref["n"] == len(docs)
        for length in LENGTHS:
            items = [records[d["paper"]][str(length)] for d in docs]
            # Preserve the same resampled papers across widths and budgets.
            seed = SEED + int(ids[:12], 16)
            c = block["checks"][str(length)] = {}
            for j, p in enumerate(BUDGETS):
                rows = [project(d, i["masks"], j) for d, i in zip(docs, items, strict=True)]
                a = c[p] = rollup(rows, items, seed)
                if name != "all":
                    crosscheck(a, ref, p)
                if j:
                    assert {k:v for k,v in a.items() if k!="results"} == {
                        k:v for k,v in c[BUDGETS[0]].items() if k!="results"}
            print("Verified", name, len(docs), length, "words.", flush=True)
    return json.loads(json.dumps(meta, allow_nan=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    if not __debug__ or args.record and TARGET.exists():
        p.error("Keep assertions enabled and preserve recorded files.")
    data = compute()
    if args.record:
        with TARGET.open("x", encoding="utf8", newline="\n") as f:
            json.dump(data, f, indent=2, allow_nan=False)
            f.write("\n")
    assert data == load(TARGET)
    print("Verified overlap comparisons", sha(TARGET.read_bytes()))
