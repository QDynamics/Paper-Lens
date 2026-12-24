"""Self-contained interactive version comparison from the two fixed section tables."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "DetectorVersions.html"
TABLES = {
    "rates": ("62726b6d2fd610aeb2dfc220e87478eeb4418a128c781a84b531749ef52b4089", 175),
    "order": ("e453a774438b617c35e211bc1e851544976f0f7da533464fd9fef9e035199300", 1965),
}


def records(name):
    digest, n = TABLES[name]
    raw = (ROOT / "research/v2" / ("version-" + name + ".csv")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Recheck section study data and display before changing the source " + name)
    # The reader accepts plain, comma-separated values without quoting. No HTML.
    rows = raw.decode("ascii").splitlines()
    if (len(rows) != n + 1 or any(len(r.split(",")) != len(rows[0].split(",")) for r in rows)
            or re.search(br'[^A-Za-z0-9_,. /+\n-]', raw) or not raw.endswith(b"\n")):
        raise ValueError("Unexpected CSV dialect")
    return raw.decode("ascii")


def digest(source):
    return base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()


def package():
    view = ROOT / "ui"
    text = (view / "version-view.html").read_text("utf8")
    style = (view / "version-view.css").read_text("utf8").strip()
    program = (view / "version-view.js").read_text("utf8").strip()
    blob = json.dumps({k: records(k) for k in TABLES}, separators=(",", ":"))
    if program.count("/*TABLES*/null") != 1 or "</script" in program.lower():
        raise ValueError("Unexpected version data slot")
    program = program.replace("/*TABLES*/null", blob)
    for tag, replacement in [("STYLE",style), ("PROGRAM",program),
                             ("STYLEHASH",digest(style)), ("PROGRAMHASH",digest(program))]:
        token = "@" + tag + "@"
        if text.count(token) != 1:
            raise ValueError("Bad slot " + tag)
        text = text.replace(token, replacement)
    return text.encode("utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    data = package()
    if not p.parse_args().check:
        OUTPUT.write_bytes(data)
    if OUTPUT.read_bytes() != data:
        raise ValueError("Rebuild the version comparison")
    print(OUTPUT.name, len(data), "bytes", hashlib.sha256(data).hexdigest())
