"""Optional read-only check of Git's clean filters and ignores in the source checkout."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import bundle


def git(*args, data=b"", acceptable=(0,)):
    result = subprocess.run(["git", *args], cwd=ROOT, input=data, capture_output=True)
    if result.returncode not in acceptable:
        raise RuntimeError(result.stderr.decode("utf8", "replace"))
    return result.stdout.decode("utf8").splitlines()


def check():
    if Path(git("rev-parse", "--show-toplevel")[0]).resolve() != ROOT:
        raise ValueError("Use the actual repository checkout, not a nested extracted copy.")
    paths = bundle.names()
    data = "".join(s + "\n" for s in paths).encode("utf8")
    # Without -w, hash-object only computes the would-be blob ID. No staging.
    source = git("hash-object", "--stdin-paths", "--no-filters", data=data)
    clean = git("hash-object", "--stdin-paths", data=data)
    ignored = git("check-ignore", "--no-index", "--stdin", data=data, acceptable=(0,1))
    changed = [s for s, a, b in zip(paths, source, clean, strict=True) if a != b]
    if changed or ignored:
        raise RuntimeError(f"Files changed by clean filters: {changed}\nIgnored paths: {ignored}")
    print("Git preserves the bytes of all", len(paths), "source archive entries. None ignored.")


if __name__ == "__main__":
    check()
