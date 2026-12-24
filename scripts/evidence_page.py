"""Assemble a network-free view of frozen paper-level comparisons. Standard library only."""
import argparse
import base64
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research" / "v2"
OUT = ROOT / "docs" / "Benchmarks.html"
BUDGETS = ("p05", "p01")
METHODS = {
    "abstract": ["rank", "shift", "combined", "desklib", "luca"],
    "introduction": ["contrast", "edits"],
    "figure": ["contrast", "edits", "desklib", "luca"],
}


def require(condition, label):
    if not condition:
        raise ValueError("Unexpected benchmark value in " + label)


def interval(vector, label, bounded=True):
    require(len(vector) == 3 and all(math.isfinite(x) for x in vector)
            and vector[1] <= vector[2], label)
    if bounded:
        require(all(-1 <= x <= 1 for x in vector), label)


def check_count(n, total, rate, label):
    require(isinstance(n, int) and 0 <= n <= total and total > 0, label)
    require(abs(n / total - rate) < 1e-9, label)


def archive(p):
    """Retain each original cut and both resampling designs. Do not derive a new cut."""
    groups = p["panels"]
    expected = {f"abstract/{field}/{period}/{task}" for field in ("physics", "quantum")
                for period in ("test", "later") for task in ("complete", "write", "polish")}
    expected.update(("introduction/unseen", "introduction/quant-ph", "figure/all", "figure/cue"))
    require(p["schema"] == "paper-lens-calibration-audit/1" and p["replicates"] == 2000
            and set(groups) == expected, "source")
    result = {}
    for name, group in groups.items():
        role = name.split("/")[0]
        require(group["name"] == name and group["calibrationHashesSharedWithTest"] == 0
                and group["first"] == METHODS[role][0], name)
        require(group["paired"] == (role != "introduction") and
                (not group["paired"] or group["originals"] == group["variants"]), name)
        result[name] = {k: group[k] for k in
                        ("source", "calibration", "first", "originals", "variants", "paired")}
        for b in BUDGETS:
            rows = group["budgets"][b]
            require(set(rows) == set(METHODS[role]), name)
            result[name][b] = {}
            for method in METHODS[role]:
                row = rows[method]
                pos = f"{name}/{b}/{method}"
                require(set(row["joint"]) == {"fpr", "tpr", "rocAt", "meanLowRoc"}, pos)
                require(("delta" in row) == (method != group["first"]), pos)
                interval(row["cut"], pos, bounded=False)
                for key, scores in row["joint"].items():
                    interval(scores, pos)
                    require(min(scores) >= 0, pos)
                    if key == "fpr":
                        require(max(scores) <= .12, "archival graph range " + pos)
                    if "delta" in row:
                        delta = row["delta"][key]
                        interval(delta, pos)
                        base = rows[group["first"]]["joint"][key][0]
                        require(abs(delta[0] - scores[0] + base) < 2e-9, pos)
                for i, key in enumerate(("fpr", "tpr")):
                    size = group[("originals", "variants")[i]]
                    check_count(row["historicalCounts"][i], size, row["joint"][key][0], pos)
                    require(0 <= row["thresholdSensitive"][i] <= size, pos)
                result[name][b][method] = {k: row[k] for k in
                    ("historicalCounts", "thresholdSensitive", "joint", "delta", "cut") if k in row}
    return result


def rates(name, size, fpr, tpr, auc):
    for arr in (fpr, tpr):
        check_count(arr[0], size, arr[2], name)
        require(arr[1] == size, name)
        interval(arr[2:], name)
    interval(auc, name)
    require(min(fpr[2:] + tpr[2:] + auc) >= 0 and max(fpr[2:]) <= .30, "stress-test graph range " + name)
    return {"historicalCounts": [fpr[0], tpr[0]], "joint": {"fpr": fpr[2:], "tpr": tpr[2:]}, "auc": auc}


def challenge(drafted, edited):
    """Directly carry over the two independent stress-test protocols. No pooling."""
    output = {}
    group = drafted["all"]
    for role in ("abstract", "introduction", "figure"):
        name = "draft/" + role
        raw = group["app" if role == "abstract" else "equal"]["roles"][role]
        n = raw["compared"]
        require(group["n"] == n == 40 and raw["skipped"] == 0, name)
        methods = ["rank", "combined"] if role == "abstract" else ["contrast", "edits"]
        methods += ["desklib", "luca"]
        require(set(methods) == set(raw["methods"]), name)
        result = {"originals": n, "variants": n, "paired": True, "miss": {}, "anyFP": {}}
        for b in BUDGETS:
            result[b] = {}
            for k in methods:
                data = raw["methods"][k]
                result[b][k] = rates(name, n, data[b]["fpr"], data[b]["tpr"], data["auc"])
            for field, key in (("allMiss", "miss"), ("anyFP", "anyFP")):
                arr = raw["errors"][b][field]
                check_count(arr[0], n, arr[2], name)
                require(arr[1] == n, name)
                interval(arr[2:], name)
                result[key][b] = arr
        output[name] = result
    for task in ("light", "rewrite"):
        name = "revision/" + task
        data = edited["edits"][task]["main"]
        n = data["n"]
        require(n == edited["summary"]["available"] == 58 and edited["summary"]["total"] == 60, name)
        result = {"originals": n, "variants": n, "paired": True, "initial": edited["summary"]["total"]}
        methods = ["half", "final", "combined", "desklib", "luca", "amount"]
        require(set(data["methods"]) == set(methods), name)
        for b in BUDGETS:
            result[b] = {}
            for k in methods:
                v = data["methods"][k]
                result[b][k] = rates(name, n, v[b]["old"]["rate"], v[b]["detected"]["rate"],
                                     [v["auc"], *v["interval"]])
        output[name] = result
    return output


def hash64(s):
    return base64.b64encode(hashlib.sha256(s.encode()).digest()).decode("ascii")


def assemble():
    files = {}
    def read_json(path):
        data = (SOURCE / path).read_bytes()
        files[path] = hashlib.sha256(data).hexdigest()
        return json.loads(data)
    audit = read_json("cutoff-audit.json")
    panel = archive(audit)
    panel.update(challenge(read_json("results/matched-evaluation.json"),
                           read_json("quantum-revisions/evaluation.json")))
    data = json.dumps({"files": files, "draws": audit["replicates"], "panels": panel},
                      ensure_ascii=True, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    def ui(ext):
        return (ROOT / "ui" / ("evidence." + ext)).read_text("utf8").rstrip()
    html, js, css = ui("html"), ui("js"), ui("css")
    require(js.count("/*EVIDENCE*/") == 1, "data placeholder")
    js = js.replace("/*EVIDENCE*/", data)
    require("</script" not in js.lower() and "</style" not in css.lower(), "inline assets")
    for token, value in (("SCRIPT_DIGEST", hash64(js)), ("STYLE_DIGEST", hash64(css)),
                         ("/*STYLESHEET*/", css), ("/*APPLICATION*/", js)):
        require(html.count(token) == 1, token)
        html = html.replace(token, value)
    return (html + "\n").encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Only compare bytes with the saved HTML.")
    args = parser.parse_args()
    payload = assemble()
    if args.check:
        if not OUT.is_file() or OUT.read_bytes() != payload:
            raise SystemExit("Benchmark HTML missing or changed. Run python scripts/evidence_page.py")
    else:
        OUT.write_bytes(payload)
    print(OUT.name, len(payload), "bytes", hashlib.sha256(payload).hexdigest())
