"""Keep Markdown links usable in a subset of the full, offline source tree."""
from pathlib import Path
import json
import posixpath
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"(!?)\[([^\[\]\r\n]+)\]\(([^)\r\n]+)\)")
TARGET = re.compile(r"^[A-Za-z0-9._ /-]+$")


def distribute(data, name, included, source):
    """Only transform ordinary links to known, source-only files. Preserve line endings."""
    text = data.decode("utf8")
    prefix = posixpath.dirname(name)
    lang = "source ZIP" if name.startswith("vendor/") or name in ("CHANGELOG.md","docs/DEVELOPMENT.md") else "源码包"

    def render(match):
        image, label, link = match.groups()
        u = urlsplit(link)
        if (u.scheme == "https" and u.netloc) or link.startswith("#"):
            return match[0]
        if u.scheme or u.netloc or u.query or not u.path or u.path.startswith("/"):
            raise ValueError(f"Unsupported local link in {name}: {link}")
        path = posixpath.normpath(posixpath.join(prefix, unquote(u.path)))
        if path not in source:
            raise ValueError(f"Not in offline source archive: {name} -> {path}")
        if path in included:
            return match[0]
        # Explicitly disallow unknown targets, lost fragments and missing images.
        # Only plain relative references can be reconstructed without information loss.
        if (image or u.fragment or not TARGET.fullmatch(path) or path.startswith("../")
                or posixpath.relpath(path, prefix or ".") != link
                or "〔" in label or "〕" in label):
            raise ValueError(f"Include or fix this target in {name}: {link}")
        return f"〔{label} · {lang} `{path}`〕"

    return LINK.sub(render, text).encode("utf8")


def prepare(payload, base=""):
    """Modify only the installed copy of each document, never source files."""
    keys = {key[len(base):] for key in payload if key.startswith(base)}
    version = json.loads((ROOT / "package.json").read_bytes())["version"]
    files = set((ROOT / "scripts/offline-files.txt").read_text("utf8").splitlines())
    files.update(["dist/Paper Lens.html", f"dist/paper-lens-{version}.vsix", "dist/SHA256SUMS"])
    for name in sorted(keys):
        if name.endswith(".md"):
            payload[base + name] = distribute(payload[base + name], name, keys, files)
