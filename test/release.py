"""Check a source checkout and its packaged downloads. Uses no network."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile
from xml.etree import ElementTree
import base64
import hashlib
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
META = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
VSIX = DIST / f"{META['name']}-{META['version']}.vsix"
HTML = DIST / "Paper Lens.html"


class ReleaseTests(unittest.TestCase):
    def test_download_checksums(self):
        sums = (DIST / "SHA256SUMS").read_text(encoding="utf-8")
        self.assertEqual(sums, "".join(
            f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n"
            for f in (HTML, VSIX)))

    def test_packaged_files(self):
        with ZipFile(VSIX) as package:
            self.assertIsNone(package.testzip())
            entries = package.namelist()
            self.assertEqual(len(set(entries)), len(entries))
            root = ElementTree.fromstring(package.read("extension.vsixmanifest"))
            self.assertEqual(root.find(".//{*}Identity").get("Version"), META["version"])
            self.assertIn("extension/dist/Paper Lens.html", entries)
            self.assertIn("extension/extension.js", entries)
            self.assertIn("extension/README.md", entries)
            self.assertIn("extension/vendor/NOTICES.md", entries)
            for member in entries:
                if member in ("extension.vsixmanifest", "[Content_Types].xml"):
                    continue
                self.assertTrue(member.startswith("extension/"))
                path = Path(member.removeprefix("extension/"))
                self.assertIn(path.parts[0], {"package.json", "extension.js", "README.md",
                    "docs", "dist", "lib", "vendor", "research", "examples", "scripts"})
                self.assertNotIn("..", path.parts)
                self.assertNotIn("node_modules", path.parts)
                self.assertEqual(package.read(member), (ROOT / path).read_bytes(), member)

    def test_html_integrity(self):
        page = HTML.read_bytes()
        scripts = re.findall(rb"<script>(.*?)</script>", page, flags=re.S)
        self.assertEqual(len(scripts), 1)
        digest = base64.b64encode(hashlib.sha256(scripts[0]).digest())
        self.assertIn(b"script-src 'sha256-" + digest + b"'", page)
        for model in ("model.json", "passage-model.json"):
            self.assertIn((ROOT / "lib" / model).read_bytes().strip(), scripts[0])

    def test_document_links(self):
        docs = [ROOT / "README.md", ROOT / "research/METHOD.md", *ROOT.glob("docs/*.md")]
        self.assertIn("dist/" + VSIX.name, docs[0].read_text(encoding="utf-8"))
        for doc in docs:
            body = doc.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)\n]+)\)", body):
                url = urlsplit(link)
                if url.scheme == "https" or link.startswith("#"):
                    continue
                path = (doc.parent / unquote(url.path)).resolve()
                self.assertTrue(path.is_relative_to(ROOT) and path.is_file(), f"{doc.name} -> {link}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
