"""Check a source checkout and its packaged downloads. Uses no network."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile
from xml.etree import ElementTree
import base64
import hashlib
import json
import re
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from package_links import restored, source_set
import unittest

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
META = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
VSIX = DIST / f"{META['name']}-{META['version']}.vsix"
HTML = DIST / "Paper Lens.html"


class ReleaseTests(unittest.TestCase):
    def test_frozen_20_release_and_receipts(self):
        # Replay *all* 18 original checks against byte-identical 2.0 inputs.
        # A receipt tied to a historical build must never certify a new one.
        import legacy, subprocess
        subprocess.run([sys.executable, '-B', 'test/release.py'], cwd=legacy.install(), check=True)

    def test_21_delivery(self):
        self.assertEqual(META['version'], '2.1.0')
        with ZipFile(VSIX) as z:
            for item in ('docs/UPGRADE-2.1.md','scripts/compare-grammarly.cjs','lib/section-review.js','lib/flow.js'):
                self.assertIn('extension/'+item,z.namelist())
        for module in ('flow-panel.js','section-review.js','flow.js','references/intro-mean.json'):
            folder='ui' if module=='flow-panel.js' else 'lib'
            self.assertIn((ROOT/folder/module).read_bytes().rstrip(),HTML.read_bytes())
        self.assertIn(b'paper-lens-2.1.0.vsix',(ROOT/'docs/Start.html').read_bytes())
        self.assertIn(b'2.1.0',(ROOT/'docs/Compare.html').read_bytes())
        cfg=json.loads((ROOT/'lib/references/intro-mean.json').read_bytes())
        perf=json.loads((ROOT/'research/v21/section.json').read_bytes())
        self.assertEqual(sum(g['n'] for g in perf['papers'].values()),2550)
        self.assertEqual(cfg['calibration'],perf['papers']['calibration']['n'])
        for k,lines in cfg['methods'].items():
            self.assertLess(lines['p05'],lines['p01'])
            for b in lines:
                for arm in ['original','rewrite']:
                    self.assertEqual(cfg['quantum'][k][b][arm],perf['methods'][k][b]['quantum'][arm]['mean']['hits'])
        self.assertEqual((ROOT/'docs/Compare.html').read_bytes(),runpy.run_path(str(ROOT/'scripts/compare_page.py'))['package']())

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
            self.assertIn("extension/vendor/STUDIES.md", entries)
            self.assertIn(b"(STUDIES.md)", package.read("extension/vendor/NOTICES.md"))
            for file in [*ROOT.glob("lib/**/*.js"),*ROOT.glob("lib/**/*.json"),*ROOT.glob("docs/images/*.png")]:
                self.assertIn("extension/"+file.relative_to(ROOT).as_posix(),entries)
            members = {key.removeprefix("extension/") for key in entries if key.startswith("extension/")}
            source = source_set(META["version"])
            self.assertTrue(members <= source)
            for member in entries:
                if member in ("extension.vsixmanifest", "[Content_Types].xml"):
                    continue
                self.assertTrue(member.startswith("extension/"))
                path = Path(member.removeprefix("extension/"))
                self.assertIn(path.parts[0], {"package.json", "extension.js", "README.md",
                    "docs", "dist", "lib", "vendor", "research", "examples", "scripts", "CHANGELOG.md"})
                self.assertNotIn("..", path.parts)
                self.assertNotIn("node_modules", path.parts)
                # Includes raw equality of all code, coefficients, images and report data.
                # Markdown must also reconstruct byte-for-byte and resolve every installed link.
                decoded = restored(path.as_posix(), package.read(member), members, source)
                self.assertEqual(decoded, (ROOT / path).read_bytes(), member)

    def test_html_integrity(self):
        page = HTML.read_bytes()
        scripts = re.findall(rb"<script>(.*?)</script>", page, flags=re.S)
        self.assertEqual(len(scripts), 1)
        digest = base64.b64encode(hashlib.sha256(scripts[0]).digest())
        self.assertIn(b"script-src 'sha256-" + digest + b"'", page)
        for model in ("model.json", "passage-model.json", "abstract-language.json",
                      "body-language.json", "paper-reference.json", "mixed-reference.json",
                      "context-thresholds.json", "field-checks.json", "budgets.json", "physics-guard.json",
                      "temporal-reference.json", "figure-reference.json", "matched-reference.json", "quarter-reference.json",
                      "cross-reference.json", "note-reference.json", "reading-reference.json", "references/subjects.json",
                      "references/figure-reading.json", "references/figure-summary.json", "references/paragraphs.json", "body-statistics.json",
                      "triple-reference.js", "observation-policy.js", "version-reference.js", "version-transfer.js"):
            # The HTML builder and browser normalize source line endings.
            # The VSIX file check above independently compares the original bytes.
            raw = (ROOT / "lib" / model).read_bytes().rstrip().replace(b"\r\n",b"\n")
            self.assertTrue(raw in scripts[0], f"Content difference in embedded {model}")

    def test_benchmark_page(self):
        script = runpy.run_path(str(ROOT / "scripts" / "evidence_page.py"))
        view = (ROOT / "docs" / "Benchmarks.html").read_bytes()
        self.assertEqual(view, script["assemble"]())
        for tag in (b"script", b"style"):
            blocks = re.findall(b"<" + tag + rb">(.*?)</" + tag + b">", view, flags=re.S)
            self.assertEqual(len(blocks), 1)
            digest = base64.b64encode(hashlib.sha256(blocks[0]).digest())
            self.assertIn(tag + b"-src 'sha256-" + digest + b"'", view)
        self.assertIn(b"connect-src 'none'", view)
        with ZipFile(VSIX) as package:
            self.assertEqual(view, package.read("extension/docs/Benchmarks.html"))

    def test_scope_page(self):
        script = runpy.run_path(str(ROOT / "scripts" / "section_page.py"))
        view = (ROOT / "docs" / "Sections.html").read_bytes()
        self.assertEqual(view, script["assemble"]())
        self.assertIn(b"connect-src 'none'", view)
        for name in (b"style", b"script"):
            body, = re.findall(b"<" + name + rb">(.*?)</" + name + b">", view, flags=re.S)
            digest = base64.b64encode(hashlib.sha256(body).digest())
            self.assertIn(name + b"-src 'sha256-" + digest + b"'", view)
        check = ROOT / "docs" / "SECTION-CHECKS.json"
        record = json.loads(check.read_bytes())
        self.assertEqual(record["errors"] + record["external"], [])
        self.assertEqual([record[k] for k in ("views", "charts", "jointCounts", "stressCounts")],
                         [60, 240, 480, 360])
        self.assertEqual(record["widths"], [1360, 1024, 768, 600, 390, 320])
        self.assertEqual(set(record["files"]), {"docs/Sections.html", "ui/scope.js", "ui/scope.css",
             "ui/scope.html", "scripts/section_page.py", "test/section-page.cjs",
             "research/v2/whole-analysis.json", "research/v2/second-read.json"})
        for file, value in record["files"].items():
            self.assertEqual(hashlib.sha256((ROOT / file).read_bytes()).hexdigest(), value, file)
        with ZipFile(VSIX) as package:
            self.assertEqual(package.read("extension/docs/Sections.html"), view)
            self.assertEqual(package.read("extension/docs/SECTION-CHECKS.json"), check.read_bytes())

    def test_natural_revisions(self):
        import csv
        from collections import Counter

        base = ROOT / "research/v2"
        def table(name, n):
            with (base / name).open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), n)
            return rows

        def interval(row, metric, keys):
            for name, key in zip(keys, ("a", "b", "rate", "lo", "hi", "defined"), strict=True):
                value = float(row[name]) if row[name] else None
                self.assertEqual(value, metric[key])
            self.assertEqual(metric["rate"], metric["a"] / metric["b"] if metric["b"] else None)

        x = json.loads((base / "natural-results.json").read_bytes())
        y = json.loads((base / "ambiguity-results.json").read_bytes())
        for doc in (x, y):
            self.assertEqual((doc["seed"], doc["draws"]), (202612240839, 5000))
        hashes = dict(x["files"], **{"ambiguity.jsonl.gz": y["data"], "ambiguity_tables.py": y["method"]})
        for file, value in hashes.items():
            self.assertEqual(hashlib.sha256((base / file).read_bytes()).hexdigest(), value)
        first, second = x["results"], y["results"]
        p = first["papers"]["10"]["counts"]
        self.assertEqual([p[k] for k in ("n", "current", "aligned", "scored", "entered", "left",
                                         "known", "right", "wrong", "lost", "otherLinks", "missingLinks")],
                         [208, 859410, 693653, 668762, 1122, 974, 579201, 576959, 5, 2237, 80, 24788])
        self.assertEqual(second["test"]["papers"]["10"]["counts"]["correctFlag"], 42313)
        self.assertEqual(second["test"]["papers"]["10"]["counts"]["alignedFlag"], 55036)
        for split, expected in (("test", (6, 6, 0)), ("dev", (6, 5, 2))):
            c = second[split]["edits"]["10"]["counts"]
            self.assertEqual((c["annotated"], c["annotatedFlag"], c["missingLabel"]), expected)
        for part, group in first.items():
            for k, v in group.items():
                for field in ("aligned", "moved", "available"):
                    self.assertEqual(v["counts"][field], second["test"][part][k]["counts"][field])
        count_rows = table("natural-counts.csv", 507)
        by_key = {(r["part"], r["k"], r["count"]): int(r["n"]) for r in count_rows}
        self.assertEqual(len(by_key), len(count_rows))
        self.assertEqual(by_key, {(part, k, name): n for part, group in first.items()
                                 for k, view in group.items() for name, n in view["counts"].items()})
        seen = set()
        for r in table("natural-rates.csv", 171):
            part, k, a, b = (r[key] for key in ("part", "k", "numerator", "denominator"))
            v = first[part][k]
            rate = v["rates"][a + "/" + b]
            self.assertEqual((v["counts"][a], v["counts"][b]), (rate["a"], rate["b"]))
            interval(r, rate, ("a", "b", "rate", "low", "high", "validReplicates"))
            seen.add((part, k, a, b))
        self.assertEqual(len(seen), 171)
        seen = set()
        for r in table("ambiguity-rates.csv", 72):
            split, part, k, g = (r[key] for key in ("split", "sample", "k", "group"))
            v = second[split][part][k]
            rate = v["rates"][g]
            interval(r, rate, ("either", "all", "share", "lo", "hi", "definedDraws"))
            self.assertEqual([int(r[key]) for key in ("surface", "alternative", "either", "all")],
                             [v["counts"][g + t] for t in ("Form", "Alternative", "Flag", "")])
            self.assertEqual((int(r["articlesInGroup"]), int(r["articlesWithNote"])),
                             (rate["articles"], rate["alerts"]))
            seen.add((split, part, k, g))
        self.assertEqual(len(seen), 72)
        offsets = Counter()
        for r in table("ambiguity-cases.csv", 22):
            self.assertNotEqual(r["expectedOldWord"], r["observedOldWord"])
            self.assertIn(r["noteCode"], ("0", "1", "2", "3"))
            offsets[r["split"], r["k"]] += 1
            offsets[r["split"], r["k"], "flagged"] += int(r["noteCode"] != "0")
        for split, groups in second.items():
            for k, summary in groups["papers"].items():
                self.assertEqual(offsets[split, k], summary["counts"]["wrong"])
                self.assertEqual(offsets[split, k, "flagged"], summary["counts"]["wrongFlag"])
        with ZipFile(VSIX) as package:
            for name in ("natural-rates.csv", "natural-counts.csv", "ambiguity-rates.csv", "ambiguity-cases.csv",
                         "natural-results.json", "ambiguity-results.json", "NATURAL.md", "AMBIGUITY.md",
                         "natural-plan.md", "ambiguity-plan.md"):
                self.assertEqual(package.read("extension/research/v2/" + name), (base / name).read_bytes())
            self.assertEqual(package.read("extension/docs/images/ambiguity.png"), (ROOT / "docs/images/ambiguity.png").read_bytes())

    def test_installed_link_policy(self):
        render = runpy.run_path(str(ROOT / "scripts/packaged_docs.py"))["distribute"]
        complete = {"README.md", "docs/USAGE.md", "docs/DEVELOPMENT.md"}
        small = {"docs/USAGE.md", "README.md"}
        raw = ("# 指南\r\n\r\n[完整](DEVELOPMENT.md) · [索引](../README.md)\r\n"
               "[文档](https://example.org/guide) [标题](#title)\n").encode()
        out = render(raw, "docs/USAGE.md", small, complete)
        self.assertNotEqual(out, raw)
        self.assertIn("源码包 `docs/DEVELOPMENT.md`".encode(), out)
        self.assertEqual(restored("docs/USAGE.md", out, small, complete), raw)
        self.assertEqual(render(raw, "docs/USAGE.md", complete, complete), raw)
        for broken in (b"[x](../gone.md)", b"[x](https:/)", b"![x](DEVELOPMENT.md)",
                       b"[x](DEVELOPMENT.md#frag)", b"[x](../../README.md)", b"[x](file:///C:/temp)"):
            with self.assertRaises(ValueError):
                render(broken, "docs/USAGE.md", small, complete)
        with self.assertRaises(AssertionError):
            restored("docs/USAGE.md", raw, small, complete)
        with self.assertRaises(AssertionError):
            restored("docs/USAGE.md", out, complete, complete)


    def test_rebuild_record(self):
        # Extract literal phase names and command strings without importing the
        # optional research dependencies or running a command from the plan.
        import ast
        import math
        script = ROOT / "research" / "v2" / "rebuild.py"
        code = ast.parse(script.read_bytes())
        phases, = (ast.literal_eval(s.value) for s in code.body if isinstance(s, ast.Assign)
                   and getattr(s.targets[0], "id", "") == "PHASES")
        spec, = (s.body[0].value for s in code.body if isinstance(s, ast.FunctionDef) and s.name == "commands")
        self.assertIsInstance(spec, ast.Subscript)
        self.assertEqual(spec.slice.id, "stage")
        commands = ast.literal_eval(spec.value)
        self.assertEqual(list(commands), phases)
        plan = [(phase, step) for phase in phases for step in commands[phase]]
        self.assertEqual((len(phases), len(plan)), (31, 272))
        digest = hashlib.sha256(json.dumps(plan, separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(digest, "91611773aa5e688b5c32b4c34e9c65b0ba9f3adfebe09e0b7c3da0a7c15da636")
        path = ROOT / "docs" / "REBUILD.json"
        v = json.loads(path.read_bytes())
        self.assertEqual(v["version"], 1)
        self.assertEqual(v["commandListSHA256"], digest)
        self.assertEqual((v["sourceMode"], v["scoreMode"]),
                         ("local source cache", "reuse and verify each input hash"))
        self.assertEqual([v["steps"], v["compared"], v["changed"]], [len(plan), 434, 0])
        self.assertEqual([(r["phase"], r["steps"]) for r in v["phases"]],
                         [(key, len(commands[key])) for key in phases])
        self.assertTrue(all(math.isfinite(t["seconds"]) and t["seconds"] >= 0 for t in v["phases"]))
        self.assertEqual(v["seconds"], round(math.fsum(t["seconds"] for t in v["phases"]), 3))
        self.assertGreater(v["seconds"], 0)
        self.assertEqual(v["scoreRows"], {"desklib": 1320802, "luca": 962932, "conpara": 11513})
        self.assertEqual({k: sum(rows.values()) for k, rows in v["ledgers"].items()}, v["scoreRows"])
        groups = {row.split()[1] for _, row in plan if row.startswith("@score ")}
        special = {"conpara-test", "conpara-cal"}
        self.assertEqual(set(v["ledgers"]["conpara"]), special)
        self.assertEqual(set(v["ledgers"]["desklib"]), groups - special)
        self.assertEqual(set(v["ledgers"]["luca"]), groups - special - {"quarters"})
        self.assertEqual(sum(map(len, v["ledgers"].values())), 75)
        self.assertTrue(all(type(n) is int and n > 0 for group in v["ledgers"].values() for n in group.values()))
        with ZipFile(VSIX) as package:
            self.assertEqual(package.read("extension/docs/REBUILD.json"), path.read_bytes())
            history = (ROOT / "docs/REBUILD-HISTORY.json").read_bytes()
            self.assertEqual(package.read("extension/docs/REBUILD-HISTORY.json"), history)
        runs = json.loads(history)
        self.assertEqual(runs["schema"], "paper-lens-prior-runs/1")
        self.assertEqual([r["steps"] for r in runs["runs"] if r["status"]=="partial"], [67,158])
        self.assertEqual([r["lastLog"] for r in runs["runs"] if r["status"]=="failed"], [46,197,213,232,19])
        self.assertEqual([(r["steps"],r["compared"]) for r in runs["runs"] if r["status"]=="matched"],
                         [(101,177),(118,226),(130,248),(183,320),(226,376),(272,434)])
        prior, last = runs["runs"][-2:]
        self.assertEqual((prior["steps"],prior["status"],prior["compared"],len(prior["different"])),
                         (272,"different",434,2))
        self.assertEqual((last["commands"],last["different"]),(digest,[]))
        self.assertEqual([(x["passed"],x["checked"],x["changed"]) for x in runs["sources"]],
                         [(117,119,0),(124,126,1),(126,126,0)])
        self.assertEqual(runs["trials"][0]["failed"],["runtime-stress.cjs"])
        self.assertEqual([x["rebuilt"] for x in runs["trials"]],[None,1100,1156,1168,1219])
        for group in ("runs","sources","trials"):
            for item in runs[group]:
                for key in (("terminalLog","record","commands") if group=="runs" else ("log",)):
                    self.assertRegex(item[key],r"^[0-9a-f]{64}$")

    def test_document_links(self):
        docs = [ROOT / "README.md", ROOT / "CHANGELOG.md", ROOT / "research/METHOD.md",
                *ROOT.glob("docs/*.md"), *ROOT.glob("research/v2/*.md"), *ROOT.glob("research/v21/*.md"), *ROOT.glob("vendor/*.md")]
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
