"""Independent checks of every link and reversible source-only path in a package."""
from pathlib import Path
import os
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
MARKER = re.compile(r"〔([^〔〕\r\n]+?) · (source ZIP|源码包) \x60([^\x60\r\n]+)\x60〕")
LINKS = re.compile(r"\]\(([^)\r\n]+)\)")


def restored(file, content, members, source):
    """Reconstruct the exact bytes of the source and check actual link destinations."""
    if not file.endswith(".md"):
        return content
    page = content.decode("utf8")
    for url in LINKS.findall(page):
        target = urlsplit(url)
        if target.scheme == "https" or url.startswith("#"):
            continue
        assert not target.netloc and not target.scheme and target.path and not target.query, (file, url)
        p = os.path.normpath(os.path.join(os.path.dirname(file), unquote(target.path)))
        assert Path(p).as_posix() in members, (file, url)

    def undo(item):
        label, lang, target = item.groups()
        assert target in source and target not in members, (file, target)
        assert (ROOT / target).is_file()
        english = file in {"CHANGELOG.md", "docs/DEVELOPMENT.md"} or file.startswith("vendor/")
        assert lang == ("source ZIP" if english else "源码包")
        path = os.path.relpath(target, os.path.dirname(file) or ".")
        return "[" + label + "](" + Path(path).as_posix() + ")"

    return MARKER.sub(undo, page).encode("utf8")


def source_set(version):
    items = set((ROOT / "scripts/offline-files.txt").read_text("utf8").splitlines())
    return items | {"dist/SHA256SUMS", "dist/Paper Lens.html", f"dist/paper-lens-{version}.vsix"}
