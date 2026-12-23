"""Reproduce Paper Lens from public RAID files. Requires NumPy and Node.js."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DIGESTS = {
    "predictions.json": "0f91d6415562b48faf6ecb96da978793b0848d333c316c895194a213fe2af0a6",
    "test_none.csv": "90f135c593158d3eb33ee7b5ba7867209ef29a5d9fc9646856aea069aa486b04",
    "raid_grammarly.json": "c89ee2e73aca1e8b89d3820419960b1b89399ccecf1a25e633d8ddbeb7927289",
}
LO, HI = 90, 250
RIDGE = 0.02


def load(folder, summary, passages=False):
    for name, digest in DIGESTS.items():
        path = summary if name == "raid_grammarly.json" else folder / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected file hash for " + name)
    report = json.loads(summary.read_text(encoding="utf-8"))
    threshold = report["thresholds"]["0.01"]["abstracts"]
    assert report["date_released"] == "2026-02-09"
    scores = {r["id"]: r["score"] for r in json.loads((folder/"predictions.json").read_text(encoding="utf-8"))}
    assert len(scores) == 672000
    with (folder/"test_none.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(itertools.islice(csv.DictReader(stream), 7000))
    y = np.array([scores[row["id"]] >= threshold for row in rows])
    assert len(set(row["id"] for row in rows)) == 7000 and y.sum() == 6801
    features = subprocess.run(["node", str(ROOT/"research/extract.js")]+(["--passages"] if passages else []),
                              input="".join(json.dumps(row["generation"])+"\n" for row in rows),
                              capture_output=True, text=True, check=True)
    parsed = [json.loads(line) for line in features.stdout.splitlines()]
    assert len(parsed) == 7000
    names = list(parsed[0][2])
    lengths = np.array([row[0] for row in parsed])
    keys = np.array([row[1] for row in parsed])
    x = np.array([[row[2][k] for k in names] for row in parsed])
    assert np.isfinite(x).all()
    # RAID's public split does not publish prompt labels. Use the observed ordering
    # (one block of 200 then 17 blocks of 200 pairs) as a topic grouping heuristic.
    i = np.arange(7000)
    groups = np.where(i < 200, i, ((i-200) % 400)//2)
    assert np.all(np.bincount(groups) == 35)
    # Exclude duplicate normalized texts before splitting. Avoid fitting on length
    # or on the tails where there is essentially no below-cutoff support.
    _, inverse, counts = np.unique(keys, return_inverse=True, return_counts=True)
    ok = (lengths >= LO) & (lengths <= HI) & (counts[inverse] == 1)
    if passages:
        parts = [(j, key, f) for j in np.flatnonzero(ok) for key, f in parsed[j][3]]
        names = list(parts[0][2])
        ids = np.array([j for j, _, _ in parts])
        _, inverse, counts = np.unique([k for _, k, _ in parts], return_counts=True, return_inverse=True)
        keep = counts[inverse] == 1
        x = np.array([[f[k] for k in names] for _, _, f in parts])
        assert np.isfinite(x).all()
        return x[keep], y[ids[keep]], groups[ids[keep]], names, threshold
    return x[ok], y[ok], groups[ok], names, threshold


def fit(x, y):
    mu, sd = x.mean(0), x.std(0)
    sd[sd < 1e-10] = 1
    a = np.column_stack([np.ones(len(x)), np.clip((x-mu)/sd, -4, 4)])
    weights = np.where(y, 0.5/y.sum(), 0.5/(~y).sum())
    reg = np.diag([0] + [RIDGE]*x.shape[1])
    b = np.zeros(a.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-np.clip(a @ b, -40, 40)))
        grad = a.T @ (weights*(p-y)) + reg @ b
        if max(abs(grad)) < 1e-10:
            break
        hess = (a.T * (weights*p*(1-p))) @ a + reg
        b -= np.linalg.solve(hess, grad)
    else:
        raise ValueError("Fit failed to converge")
    # A rank on an equal mixture, rather than a probability from artificial priors.
    z = a @ b
    grid = np.linspace(0, 1, 201)
    cdfs = [np.quantile(z[y == side], grid) for side in (False, True)]
    return dict(mu=mu, sd=sd, b=b, low=cdfs[0], high=cdfs[1])


def predict(model, x):
    b = model["b"]
    z = b[0] + np.clip((x-model["mu"])/model["sd"], -4, 4) @ b[1:]
    return np.mean([np.interp(z, model[k], np.linspace(0, 100, len(model[k])))
                    for k in ("low", "high")], axis=0)


def evaluate(r, y):
    low, high = np.sort(r[~y]), r[y]
    auc = np.mean(np.searchsorted(low, high, "left")+np.searchsorted(low, high, "right"))/(2*len(low))
    return dict(below=len(low), above=len(high), auc=round(float(auc),5),
                balanced_accuracy_at_50=round(float(((low < 50).mean()+(high >= 50).mean())/2),5),
                below_scoring_50_or_more=int((low >= 50).sum()),
                above_scoring_under_50=int((high < 50).sum()),
                below_median=round(float(np.median(low)), 2), above_median=round(float(np.median(high)), 2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("summary", type=Path, help="Path to audit's raid_grammarly.json")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--passages", action="store_true", help="Train the short-passage proxy with inherited labels")
    args = parser.parse_args()
    if not args.out:
        args.out = ROOT/"lib"/("passage-model.json" if args.passages else "model.json")
    x, y, groups, names, threshold = load(args.data, args.summary, args.passages)
    fold_ids = np.random.default_rng(20261223).permutation(200)[groups] % 5
    held = np.empty(len(x))
    stats = []
    for j in range(5):
        test = fold_ids == j
        assert not set(groups[test]) & set(groups[~test])
        held[test] = predict(fit(x[~test],y[~test]), x[test])
        stats.append(evaluate(held[test], y[test]))
    result = evaluate(held, y)
    result["folds"] = stats
    result["bins"] = [np.histogram(held[y == side], bins=np.arange(0,101,10))[0].tolist()
                      for side in (False, True)]
    model = {k:np.round(v,10).tolist() for k,v in fit(x,y).items()}
    model.update(names=names, min=LO, max=HI, cutoff=threshold,
                 date="2026-02-09", validation=result)
    if args.passages:
        levels = np.round(np.quantile(held[~y], [.70,.80,.90]),3)
        model.update(min=30,max=89,levels=levels.tolist())
        for side, name in [(False,"lowBands"), (True,"highBands")]:
            result[name] = np.bincount(np.searchsorted(levels,held[y == side],side="right"),minlength=4).tolist()
    args.out.parent.mkdir(exist_ok=True, parents=True)
    args.out.write_text(json.dumps(model, separators=(",",":"))+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    print("Inputs", x.shape, "across", len(np.unique(groups)), "estimated topic groups")
    print("Largest standardized coefficients", sorted(zip(names,model["b"][1:]),key=lambda x:-abs(x[1]))[:10])


if __name__ == "__main__":
    main()
