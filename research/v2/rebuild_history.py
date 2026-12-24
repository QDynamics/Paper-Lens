"""Summarize the retained build attempts. Raw machine-specific logs never enter the package."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs/REBUILD-HISTORY.json"
# Directory suffixes identify observed runs. Do not infer durations from them.
IDS = ["20261223-" + k for k in "1320 1527 1539 1708 1810 2006 2111 2315".split()]
IDS += ["20261224-" + k for k in "0135 0220 0301 0322 0329 0635".split()]
SOURCES = ("0103", "0215", "0322")
KITS = ("0249", "0347", "0505", "0520", "0617")
DIFFERENT = {"research/v2/results/raw-application.json", "research/v2/results/raw-scores.jsonl.gz"}


def sha(data):
    return sha256(data).hexdigest()


def attempt(folder, key):
    state = (folder / "rebuild.json").read_bytes()
    raw = json.loads(state)
    done = raw["done"]
    plan = [(item["phase"], item["command"]) for item in done]
    logs = {int(f.name.split("-")[0]): f for f in folder.glob("[0-9]*-*.log")}
    last = max(logs)
    log = logs[last].read_bytes()
    comp = raw.get("comparison")
    changed = comp["changed"] if comp else []
    if not set(changed) <= DIFFERENT:
        raise ValueError("Inspect unexpected paths before exporting")
    if comp:
        status = "different" if changed else "matched"
    elif last == len(done):
        status = "partial"
    elif last == len(done) + 1 and b"Error" in log:
        status = "failed"
    else:
        raise ValueError("Unclassified run " + key)
    return dict(id=key, status=status, steps=len(plan), lastLog=last,
                compared=comp["files"] if comp else None, different=changed,
                commands=sha(json.dumps(plan, separators=(",", ":")).encode()),
                record=sha(state), terminalLog=sha(log))


def verification(log, key):
    b = log.read_bytes()
    text = b.decode("utf8")
    (passed, total, elapsed, inputs, changes), = re.findall(
        r"(?m)^(\d+) of (\d+) checks passed in ([\d.]+)s\. (?:Source cache mode\. )?(\d+) stored inputs checked\. (\d+) changed\.", text)
    failed = re.findall(r"(?m)^\d+/\d+ FAIL\s+[\d.]+s ([a-zA-Z0-9._-]+)", text)
    if len(failed) + int(passed) != int(total):
        raise ValueError("Read the full log for " + key)
    matched = re.findall(r"Verified (\d+) files and identical offline archive", text)
    return dict(id=key, checked=int(total), passed=int(passed), seconds=float(elapsed),
                inputs=int(inputs), changed=int(changes), failed=failed,
                rebuilt=int(matched[0]) if matched else None, log=sha(b))


def collect(parent, logs):
    return dict(schema="paper-lens-prior-runs/1",
                runs=[attempt(parent / ("replay-" + k), k) for k in IDS],
                sources=[verification(logs / f"verify-source-git-20261224-{k}.log", k) for k in SOURCES],
                trials=[verification(logs / f"bundle-pre{k}.log", k) for k in KITS])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("parent", type=Path, help="Parent of the original isolated rebuild directories")
    p.add_argument("--logs", type=Path, default=ROOT / "test-output")
    p.add_argument("--export", action="store_true", help="Create only a new path-free history file")
    args = p.parse_args()
    data = collect(args.parent, args.logs)
    encoded = (json.dumps(data, indent=2, ensure_ascii=True) + "\n").encode()
    if args.export:
        with OUTPUT.open("xb") as stream:
            stream.write(encoded)
    if OUTPUT.read_bytes() != encoded:
        raise SystemExit("Different historical records")
    for item in data["runs"]:
        print(item["id"], item["steps"], item["status"], item["compared"])
    print("Confirmed prior runs and logs", sha(encoded))
