"""Preserve the former raw-abstract ledger and verify the release input view separately."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
from editing import arxiv, polishing, digest
from editing_eval import choose, limit
from measure import HERE, OUT, ROOT

DEST = HERE / "raw-release.json"
FILES = [HERE / "raw-application.cjs", OUT / "raw-scores.jsonl.gz",
         OUT / "editing-scores.jsonl.gz", OUT / "raw-application.json"]
FILES.extend(ROOT / "lib" / f for f in ("structure.js", "typesetting.js", "journal.js",
             "signals.js", "manuscript.js", "abstract-scan.js", "prose.js"))
TAGS = {"generated": "gen", "structure_and_organization": "gen",
        "grammar_and_mechanics": "gen", "major": "apt", "minor": "apt"}


def read(name):
    with gzip.open(OUT / name, "rb") as f:
        return [json.loads(b) for b in f]


def recompute(cache, archive):
    ids = {r["id"] for r in archive}
    inputs = []
    for records in (arxiv(cache, {}), polishing(cache, {})):
        for r in records:
            key = r["paper"] + "-" + r["origin"] + "-abstract-0"
            if key in ids:
                inputs.append(dict(id=key, text=r["text"]))
    response = subprocess.run(["node", str(FILES[0]), "--compare-release"], check=True,
                              input=b"\n".join(json.dumps(r).encode() for r in inputs), stdout=subprocess.PIPE)
    changes = {}
    for item, base, line in zip(inputs, archive, response.stdout.splitlines(), strict=True):
        row = json.loads(line)
        assert item["id"] == base["id"] and digest(item["text"]) == base["rawHash"]
        assert row["previous"] == base
        latest = row["latest"]
        # Every key except viewHash must be exactly reproducible, including
        # continuous values, raw input hashes and unassessed cases.
        for key in set(latest) | set(base):
            if key != "viewHash":
                assert latest[key] == base[key], (item["id"], key)
        assert row["sameWords"] and set(base) == set(latest)
        if latest != base:
            changes[base["id"]] = dict(release=latest["viewHash"], archived=base["viewHash"],
                                       sameWords=row["sameWords"], whitespaceOnly=row["sameLetters"])
    return changes


def counts(rows, labels, edited, group, clean, changes):
    matches = [(rows[a], rows[b]) for a, b in group if "rank" in rows[a] and "rank" in rows[b]
               and not (clean and (rows[a]["artifact"] or rows[b]["artifact"]))]
    assert len(matches) == labels["n"]
    values = dict(pairs=len(matches), archived=0, release=0)
    for pair in matches:
        for r in pair:
            key = r["id"]
            values["archived"] += int(r["viewHash"] != edited[key]["hash"])
            now = changes[key]["release"] if key in changes else r["viewHash"]
            values["release"] += int(now != edited[key]["hash"])
    assert values["archived"] == labels["changedInputs"]
    for method, metrics in labels["methods"].items():
        for budget in ("p05", "p01"):
            cutoff = limit(method, budget, True, 0)
            for side, measure in enumerate(("fpr", "tpr")):
                alerts = sum(pair[side][method] > cutoff for pair in matches)
                assert metrics[budget][measure][:2] == [alerts, len(matches)]
    return values


def study(cache=None):
    archive = read("raw-scores.jsonl.gz")
    rows = {r["id"]: r for r in archive}
    assert len(rows) == len(archive)
    changes = recompute(cache, archive) if cache else json.loads(DEST.read_bytes())["changes"]
    for key, d in changes.items():
        assert rows[key]["viewHash"] == d["archived"] != d["release"]
        assert len(bytes.fromhex(d["release"])) == 32
        assert d["sameWords"] is True and type(d["whitespaceOnly"]) is bool
    eligible = [r for r in read("editing-scores.jsonl.gz")
                if r["set"] != "mixset" and r["clean"] and r["complete"]]
    papers = {r["paper"]: r["id"] for r in eligible if r["origin"] == "original"}
    edited = {r["id"]: r for r in eligible}
    labels = json.loads(FILES[3].read_bytes())
    panels = {}
    all_ids = set()
    for tag, src in TAGS.items():
        other = choose(r for r in eligible if r["set"] == src and
                       (r["part"] == "generated" if tag == "generated" else r.get("operation") == tag))
        pairs = [(papers[p], other[p]["id"]) for p in sorted(papers.keys() & other.keys())]
        assert len(pairs) == labels[tag]["requested"]
        all_ids.update(k for pair in pairs for k in pair)
        panels[tag] = {key: counts(rows, labels[tag][key], edited, pairs, key == "sensitivity", changes)
                       for key in ("regular", "sensitivity")}
    assert all_ids == rows.keys()
    return dict(total=len(rows), evaluated=sum("rank" in r for r in archive), changedViews=len(changes),
                changedScores=0, whitespaceOnly=sum(d["whitespaceOnly"] for d in changes.values()),
                sameWordSequences=True, panels=panels, changes=changes,
                sha256={p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in FILES})


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="Reparse public sources and compare both paths using JS")
    parser.add_argument("--record", action="store_true", help="Create a new receipt only")
    args = parser.parse_args()
    if args.record and not args.cache:
        parser.error("--record requires --cache")
    result = study(args.cache)
    if args.record:
        with DEST.open("x", encoding="utf8", newline="\n") as f:
            json.dump(result, f, indent=2, allow_nan=False)
            f.write("\n")
    assert result == json.loads(DEST.read_bytes())
    print("Source comparison" if args.cache else "Ledger check", {k: v for k, v in result.items()
          if k not in ("sha256", "changes")})
