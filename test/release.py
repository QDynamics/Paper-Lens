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

    def test_offline_exchange_records(self):
        # Cross-check archived evidence without importing private texts or running a model.
        def record(name):
            return json.loads((ROOT / "docs" / name).read_bytes())
        web = record("WEB-EXCHANGE.json")
        local = record("LOCAL-RUNTIME.json")["ledger"]
        interaction = record("INTERACTION.json")
        self.assertEqual(web["app"], hashlib.sha256(HTML.read_bytes()).hexdigest())
        self.assertEqual(web["app"], interaction["versions"]["release"])
        self.assertEqual((web["errors"], web["requests"]), (0, 0))
        self.assertGreaterEqual(web["workers"], 2)
        self.assertEqual([e["name"] for e in web["engines"]], ["desklib", "luca"])
        for e in web["engines"]:
            paper = local[e["name"] + "-cuda"]["articles"][0]
            self.assertEqual((web["words"], web["windows"], web["draft"]),
                             (paper["words"], paper["windows"], paper["hash"]))
            self.assertEqual(e["device"], "cuda")
            self.assertEqual(e["revision"], paper["first"]["revision"])
            self.assertEqual(e["matchingPrimary"], len(paper["cli"]["rows"]))
            self.assertEqual(e["above"], sum(r[2] == "above" for r in paper["cli"]["rows"]))
            for k in ("fingerprint", "omissions"):
                self.assertEqual(e[k], paper["omit"][k])
            self.assertEqual(e["inputs"], paper["omit"]["count"])
            self.assertTrue(e["rejectAfterEdit"] and e["restoreAfterUndo"])
        with ZipFile(VSIX) as package:
            for name in ("WEB-EXCHANGE.json", "LOCAL-RUNTIME.json", "LOCAL-RELEASE.json", "INTERACTION.json",
                         "WALKTHROUGH.md", "EXECUTION.md", "ACCEPTANCE.md", "UI-CHECKS.json"):
                self.assertIn("extension/docs/" + name, package.namelist())

    def test_reference_and_section_contracts(self):
        # A locally re-fit contrast can have different last bits. Ship the
        # measured coefficients with their own cutoffs as one exact pair.
        evidence = ROOT / "research" / "v2"
        pair = json.loads((evidence / "refit-review.json").read_bytes())["profiles"]
        for key, name in [("base", "body-statistics.json"), ("cuts", "budgets.json")]:
            self.assertEqual(hashlib.sha256((ROOT / "lib" / name).read_bytes()).hexdigest(), pair[key])
        trial = json.loads((evidence / "section-review.json").read_bytes())
        for name, digest in trial["sources"].items():
            source = (ROOT / name).read_text("utf8").encode("utf8")
            self.assertEqual(hashlib.sha256(source).hexdigest(), digest, name)
        self.assertEqual(trial["papers"], 905)
        for role, group in trial["groups"].items():
            self.assertEqual(group["outside"] + group["differentType"] + group["differentTokens"], 0, role)
            for target in ("p05", "p01"):
                self.assertEqual(group[target]["anyDifference"], 0, (role, target))
        self.assertIn("paperLens.section", [entry["command"] for entry in META["contributes"]["commands"]])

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

    def test_offline_report_viewer(self):
        script = runpy.run_path(str(ROOT / "scripts" / "compare_page.py"))
        page = (ROOT / "docs" / "Compare.html").read_bytes()
        self.assertEqual(page, script["package"]())
        for key in (b"script", b"style"):
            blocks = re.findall(b"<" + key + rb">(.*?)</" + key + b">", page, flags=re.S)
            self.assertEqual(len(blocks), 1)
            digest = base64.b64encode(hashlib.sha256(blocks[0]).digest())
            self.assertIn(key + b"-src 'sha256-" + digest + b"'", page)
        self.assertIn(b"connect-src 'none'", page)
        receipt = json.loads((ROOT / "docs" / "COMPARE-CHECKS.json").read_bytes())
        self.assertEqual(receipt["html"], hashlib.sha256(page).hexdigest())
        self.assertEqual(receipt["script"], hashlib.sha256((ROOT / "test" / "compare.cjs").read_bytes()).hexdigest())
        self.assertEqual(receipt["app"], hashlib.sha256(HTML.read_bytes()).hexdigest())
        self.assertEqual(receipt["errors"] + receipt["external"], [])
        self.assertGreaterEqual(len(receipt["checks"]), 7)
        with ZipFile(VSIX) as package:
            self.assertEqual(page, package.read("extension/docs/Compare.html"))
            for name in ("BATCH-CPU.json", "BATCH-CUDA.json", "COMPARE-CHECKS.json"):
                self.assertEqual((ROOT / "docs" / name).read_bytes(), package.read("extension/docs/" + name))
            self.assertIn("extension/scripts/repeatability.cjs", package.namelist())

    def test_installed_export_receipt(self):
        document = ROOT / "docs" / "EXPORT-CHECKS.json"
        data = json.loads(document.read_bytes())
        self.assertEqual(data["extension"], META["version"])
        self.assertTrue(data["fileUnchanged"] and data["editorUnchanged"])
        self.assertEqual(data["errors"] + data["requests"], [])
        self.assertSetEqual(set(data["methods"]), {
            "extension.js", "lib/editor.js", "dist/Paper Lens.html", "docs/Compare.html",
            "ui/pair-core.js", "test/export-host.cjs", "test/export-ui.cjs", "test/export-qa.ps1"})
        for name, value in data["methods"].items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), value)
        original = (ROOT / "examples" / "coincidence.md").read_text("utf8")
        draft = original.replace("# Timing", "# 🧪 Timing", 1)
        self.assertEqual(data["draft"], hashlib.sha256(draft.encode()).hexdigest())
        example = json.loads((ROOT / "examples" / "compare-demo.json").read_bytes())
        summary = example["a"]["research"]["summary"]
        flagged = [x for x in example["a"]["research"]["windows"] if x["state"] == "above"]
        self.assertEqual(len(flagged), 1)
        s, e = data["utf16"]
        self.assertEqual(draft.encode("utf-16-le")[2*s:2*e].decode("utf-16-le"),
                         original[flagged[0]["start"]:flagged[0]["end"]])
        self.assertEqual([data["line"], data["words"], data["windows"], data["generalOnly"], data["physicsOnly"]],
                         [flagged[0]["line"], summary["checked"], summary["compared"], summary["alertWords"], 0])
        with ZipFile(VSIX) as package:
            self.assertEqual(document.read_bytes(), package.read("extension/docs/EXPORT-CHECKS.json"))

    def test_desktop_page(self):
        script = runpy.run_path(str(ROOT / "scripts" / "desktop.py"))
        page = script["page"]
        self.assertEqual(page(), (ROOT / "docs" / "Start.html").read_bytes())
        document = ROOT / "docs" / "DESKTOP-CHECKS.json"
        data = json.loads(document.read_bytes())
        self.assertEqual(data["version"], META["version"])
        self.assertEqual(data["errors"] + data["hosts"], [])
        self.assertEqual(data["widths"], [1360, 1000, 768, 500, 390, 320])
        self.assertGreaterEqual(len(data["results"]), 9)
        self.assertSetEqual(set(data["methods"]),
                            {"test/desktop.py", "test/desktop.cjs", "scripts/desktop.py",
                             "scripts/packaged_docs.py", "test/package_links.py"})
        self.assertSetEqual(set(data["fingerprints"]),
                            {"Start.html", "dist/Paper Lens.html", "docs/Compare.html", "docs/Drafts.html", "docs/Benchmarks.html", "docs/Sections.html",
                             "docs/DetectorVersions.html"})
        for key, value in {**data["methods"], **data["fingerprints"]}.items():
            content = page(True) if key == "Start.html" else (ROOT / key).read_bytes()
            self.assertEqual(hashlib.sha256(content).hexdigest(), value, key)
        with ZipFile(VSIX) as package:
            self.assertEqual(package.read("extension/docs/DESKTOP-CHECKS.json"), document.read_bytes())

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

    def test_frozen_comparisons(self):
        folder = ROOT / "research/v2"

        def get(name):
            return json.loads((folder / name).read_bytes())

        def hash_file(path):
            return hashlib.sha256(path.read_bytes()).hexdigest()

        delivery = ("INTRO-TRANSFER.md", "VERSION-SECTIONS.md", "version-plan.md", "raw-release.json",
                    "intro-decision.json", "intro-summary.json", "intro-order.json", "intro-coverage.csv",
                    "intro-rates.csv", "intro-curves.csv", "version-order.csv", "version-rates.csv",
                    "version-results.json")
        with ZipFile(VSIX) as package:
            for name in delivery:
                self.assertEqual(package.read("extension/research/v2/" + name), (folder / name).read_bytes())

        raw = get("raw-release.json")
        self.assertEqual([raw[k] for k in ("total", "evaluated", "changedViews", "changedScores",
                                           "whitespaceOnly", "sameWordSequences")], [2537, 2508, 169, 0, 168, True])
        self.assertEqual(len(raw["changes"]), raw["changedViews"])
        for file, check in raw["sha256"].items():
            self.assertEqual(hash_file(ROOT / file), check, file)

        intro, decision, versions = map(get, ("intro-summary.json", "intro-decision.json", "version-results.json"))
        self.assertEqual(intro["schema"], "paper-lens-intro-review/1")
        self.assertEqual(sum(v["offered"] for v in intro["flow"].values()), 14200)
        self.assertEqual(sum(v["windows"] for v in intro["flow"].values()), 31855)
        self.assertEqual(sum(v["comparable"] for v in intro["flow"].values()), intro["common"])
        for group in intro["flow"].values():
            self.assertEqual(sum(group["reasons"].values()), group["offered"])
            self.assertLessEqual(group["usable"], group["comparable"])
            self.assertEqual(group["clipped"], {"desklib": 0, "luca": 0})
        self.assertEqual(set(decision["originalChecks"]), {"aig", "idm", "pmc-early", "pmc-later"})
        self.assertEqual(set(decision["variantGains"]), {"reworded", "mixed"})
        self.assertTrue(decision["heldThresholds"])
        self.assertFalse(decision["changeDefault"])
        gates = []
        for key, v in decision["originalChecks"].items():
            ref = intro["panels"][key]["arms"]["original"]["methods"]["desklib"]["p05"]
            a, n = ref["mean"]["above"][:2]
            self.assertEqual((v["original"], v["denominator"]), (a, n))
            gates.append(a <= n // 20)
            self.assertIs(v["atMostFivePercent"], gates[-1])
        for arm, result in decision["variantGains"].items():
            comp = intro["panels"]["aig"]["arms"][arm]["methods"]["desklib"]["p05"]
            delta, low, high = comp["mean"]["vsCoverage"]["difference"]
            self.assertEqual([result[k] for k in ("point", "low", "high")], [delta, low, high])
            self.assertAlmostEqual(delta, comp["mean"]["above"][2] - comp["fraction"]["above"][2])
            gates.append(low > 0)
            self.assertIs(result["positiveLowerBound"], gates[-1])
        self.assertIs(decision["conditionsMet"], all(gates))
        self.assertEqual(versions["schema"], "paper-lens-section-versions/1")
        self.assertEqual(versions["replicates"], 3000)
        self.assertEqual(sum(v["offered"] for v in versions["flow"].values()), 22200)
        self.assertEqual(sum(v["oldMeasured"] for v in versions["flow"].values()), 22200 - 329)
        for file, check in versions["inputs"].items():
            self.assertEqual(hash_file(folder / file), check, file)
        for name, panel in versions["panels"].items():
            for arm, result in panel["arms"].items():
                n = result["n"]
                self.assertLessEqual(n, result["offered"])
                self.assertEqual(n, result["old"][1])
                if panel["paired"]:
                    self.assertEqual(result["paperIDs"], panel["arms"]["original"]["paperIDs"])
                if name in intro["panels"]:
                    self.assertEqual(result["offered"], intro["panels"][name]["arms"][arm]["n"])
                for options in result["checks"].values():
                    for item in options.values():
                        self.assertEqual(item["rate"][1], n)
                        self.assertEqual(item["rate"][0] - result["old"][0],
                                         item["change"]["added"] - item["change"]["lost"])

    def test_three_drafts(self):
        page = ROOT / "docs" / "Drafts.html"
        builder = runpy.run_path(str(ROOT / "scripts" / "drafts_page.py"))
        self.assertEqual(page.read_bytes(), builder["package"]())
        for tag in ("style", "script"):
            code = re.findall(f"<{tag}>(.*?)</{tag}>", page.read_text("utf8"), flags=re.S)
            self.assertEqual(len(code), 1)
            value = base64.b64encode(hashlib.sha256(code[0].encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{value}'", page.read_text("utf8"))
        self.assertIn(b"worker-src blob:; connect-src 'none'", page.read_bytes())
        self.assertEqual([e["title"] for e in META["contributes"]["commands"] if e["command"]=="paperLens.drafts"],
                         ["Compare Two or Three Drafts"])
        web = json.loads((ROOT/"docs/DRAFT-CHECKS.json").read_bytes())
        host = json.loads((ROOT/"docs/DRAFT-HOST.json").read_bytes())
        self.assertEqual(web["version"], META["version"])
        self.assertEqual((web["errors"], web["requests"]), ([], []))
        self.assertEqual(len(web["checked"]), 16)
        self.assertIn("Held file read blocks early checks and editing C discards the pending report",web["checked"])
        self.assertIn("Both compound forms, alternate six-word contexts, seven widths, keyboard cycling, CSV and edit reset", web["checked"])
        self.assertGreaterEqual(web["workers"], 30)
        self.assertEqual(web["widths"], [1440, 1120, 900, 768, 500, 390, 320])
        self.assertEqual(web["long"]["words"], 8820)
        self.assertEqual([r["engine"] for r in web["real"]], ["desklib", "luca"])
        for r in web["real"]:
            self.assertEqual((r["assessed"],r["compared"],r["device"],r["precision"]),(256,4,"cpu","fp32"))
            self.assertEqual(r["coverage"], r["alertWords"]/256*100)
            self.assertRegex(r["revision"], "^[a-f0-9]{40}$")
        self.assertEqual(host["extension"], META["version"])
        self.assertEqual(len(host["actions"]), 14)
        self.assertIn("picker blocks early runs and cancellation keeps both reports",host["actions"])
        self.assertEqual(host["twoDraftJump"], [41,43])
        self.assertEqual([r["engine"] for r in web["compared"]], ["desklib","luca"])
        base=json.loads((ROOT/"lib/budgets.json").read_bytes())
        roles=json.loads((ROOT/"lib/physics-guard.json").read_bytes())
        for r in web["compared"]:
            self.assertEqual((r["sizes"],r["matched"],r["device"],r["precision"]),([89,90],88,"cpu","fp32"))
            self.assertEqual(r["counts"],[2,0,0,88,0,0])
            self.assertEqual(len(r["grid"]),2)
            for row in r["grid"]:
                self.assertEqual(row[0]["raw"],row[1]["raw"])
                for cell,k,role in zip(row,["short","body"],["introduction60","introduction120"],strict=True):
                    key=r["engine"]
                    self.assertEqual(cell["cutoff"],max(base[k][key]["p05"],roles[role][key]["p05"]))
                    self.assertTrue(cell["above"] and cell["raw"]>cell["cutoff"])
        self.assertTrue(all(host[k] is True for k in ("exact","readonly","externalEditUndone","fileUnchanged")))
        self.assertEqual(host["clipboard"],"untouched")
        self.assertEqual(host["eol"], "CRLF")
        self.assertEqual(host["dialog"], "VS Code simple file dialog")
        self.assertEqual([j-i for i,j in host["ranges"]], [3,10])
        self.assertEqual(host["ranges"][1][0]-host["ranges"][0][1], 1)
        self.assertGreater(host["ranges"][0][0], host["selectionStart"])
        self.assertEqual(host["methods"]["docs/Drafts.html"], web["files"]["docs/Drafts.html"])
        self.assertEqual(set(web["files"]), {"docs/Drafts.html","test/drafts.cjs","ui/pair-core.js",
            "ui/overlap-core.js","ui/draft-review.js","ui/draft-worker.js","ui/drafts.js","ui/drafts.html",
            "ui/drafts.css","scripts/drafts_page.py","test/drafts.test.js", "examples/draft-a.txt",
            "examples/draft-b.txt","examples/draft-c.txt","test/change-review.test.js","ui/draft-detail.js",
            "test/ambiguity.test.js","ui/ambiguity.js",
            "ui/draft-changes.js","scripts/change-csv.cjs","examples/selection-a.md","examples/selection-c.md"})
        self.assertEqual(set(host["methods"]), {"extension.js","package.json","lib/editor.js",
            "scripts/draft-panel.cjs","docs/Drafts.html","test/draft-host.cjs","test/draft-ui.cjs",
            "test/draft-qa.ps1","examples/draft-a.txt","examples/draft-b.txt","examples/draft-c.txt",
            "examples/compare-demo.json","scripts/change-csv.cjs"})
        for files in (web["files"],host["methods"]):
            for name, expected in files.items():
                self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(), expected, name)
        with ZipFile(VSIX) as package:
            for name in ("docs/Drafts.html","docs/DRAFTS.md","docs/DRAFT-CHECKS.json","docs/DRAFT-HOST.json",
                         "scripts/draft-panel.cjs","examples/draft-a.txt","examples/draft-b.txt","examples/draft-c.txt",
                         "scripts/change-csv.cjs","examples/selection-a.md","examples/selection-c.md"):
                self.assertIn("extension/"+name,package.namelist())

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

    def test_version_page(self):
        html = ROOT / "docs/DetectorVersions.html"
        builder = runpy.run_path(str(ROOT / "scripts/version_page.py"))
        self.assertEqual(html.read_bytes(), builder["package"]())
        page = html.read_text("utf8")
        for tag in ("style", "script"):
            code, = re.findall(f"<{tag}>(.*?)</{tag}>", page, flags=re.S)
            fingerprint = base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{fingerprint}'", page)
        self.assertIn("connect-src 'none'", page)
        self.assertNotRegex(page, r'<(?:link|img|iframe)\b|<script\s+src=')
        path = ROOT / "docs/VERSION-CHECKS.json"
        doc = json.loads(path.read_bytes())
        self.assertEqual(doc["version"], META["version"])
        self.assertEqual(doc["requests"] + doc["errors"], [])
        self.assertEqual(doc["widths"], [1440,1100,980,960,768,720,600,500,390,320])
        # 15 choices x 2 budgets x 3 methods. Two original-only groups.
        # 11 introduction groups x 3 summaries, plus two single-window abstract sets.
        fixed = 15*2*3
        ranked = (11*3+2)*2*5
        self.assertEqual(doc["settings"], fixed + ranked)
        self.assertEqual(doc["matrices"], (13*2+2)*2*3)
        self.assertEqual(doc["actualRates"], doc["matrices"]*4)
        self.assertEqual(doc["rankings"], ranked*4)
        self.assertEqual(doc["contrasts"], ranked*3)
        self.assertEqual(doc["downloads"], 2)
        self.assertEqual(set(doc["files"]), {"docs/DetectorVersions.html","test/version-page.cjs",
            "scripts/version_page.py","ui/version-view.js","ui/version-view.html","ui/version-view.css",
            "research/v2/version-results.json","research/v2/version-rates.csv","research/v2/version-order.csv"})
        for name, sha in doc["files"].items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), sha)
        with ZipFile(VSIX) as package:
            for f in (html,path,ROOT / "docs/images/detector-versions.png"):
                self.assertEqual(package.read("extension/"+f.relative_to(ROOT).as_posix()), f.read_bytes())

    def test_selection_study(self):
        import csv
        from collections import Counter

        base = ROOT / "research/v2"
        def load(name):
            return json.loads((base / name).read_bytes())

        def rows(name, n):
            with (base / name).open(encoding="utf8", newline="") as stream:
                result = list(csv.DictReader(stream))
            self.assertEqual(len(result), n)
            self.assertTrue(all(None not in r and None not in r.values() for r in result))
            return result

        data, ground = load("edge-results.json"), load("edge-position-summary.json")
        replay, guide = load("edge-replay.json"), load("edge-guidance.json")
        for folder, group in [(base,data["receipts"]), (base,ground["files"]),
                              (ROOT,replay["files"]), (ROOT,guide["files"])]:
            for path, recorded in group.items():
                self.assertEqual(hashlib.sha256((folder/path).read_bytes()).hexdigest(), recorded, path)
        self.assertEqual((data["seed"], data["draws"]), (202612240738, 5000))
        self.assertEqual(data["inputs"], replay["counts"])
        counts = data["inputs"]
        self.assertEqual([counts["selections"], counts["windows"]], [75272,104360])
        self.assertEqual(guide["selections"], counts["selections"])
        self.assertEqual(guide["checks"], 6*counts["selections"])
        self.assertEqual(set(data["runtime"]), {"desklib","luca"})
        for method, record in data["runtime"].items():
            info = record["info"]
            self.assertEqual([info["component"],info["device"],info["precision"]], [method,"cuda","fp16"])
            self.assertTrue(0 < record["scoreSeconds"] <= record["loopSeconds"])
        for m in ("quick","desklib","luca"):
            for p in ("p01","p05"):
                check = guide["counts"][m][p]
                self.assertEqual(check["above"], counts[f"above.{m}.{p}"])
                self.assertEqual(check["unassessed"] + counts[f"compared.{m}.{p}"], counts["windows"])
                self.assertEqual(check["reference"], counts[f"grid.{m}.{p}"])
                self.assertLessEqual(check["changed"],check["reference"])
        def setting(r):
            panel = data["panels"][r["section"]][r["center"]]
            self.assertEqual((panel["n"], panel["initial"]), (int(r["n"]), int(r["initial"])))
            self.assertEqual(sum(panel["ledger"].values()), panel["initial"])
            self.assertEqual(panel["ledger"]["yes"], panel["n"])
            return panel["results"][r["budget"]][r["engine"]][int(r["arm"]!="original")]
        seen = set()
        def distinct(r):
            key = tuple(r[k] for k in ("section","center","budget","engine","arm")) + (r.get("words_before"),)
            self.assertNotIn(key,seen)
            seen.add(key)
        skipped = 0
        for r in rows("edge-changes.csv", 360):
            distinct(r)
            v = setting(r)
            i = int(r["words_before"]) - int(r["center"]) + 2
            self.assertIn(i, range(3))
            self.assertEqual(int(r["words_after"]), int(r["words_before"])+1)
            self.assertEqual([r["old_alerts"],r["new_alerts"]],
                [str(x) if x is not None else "" for x in v["alerts"][i:i+2]])
            item = v["steps"][i]
            if item is None:
                self.assertTrue(r["center"]=="80" and i<2)
                self.assertFalse(any(list(r.values())[11:]))
                skipped += 1
                continue
            self.assertEqual(int(r["changed"]), int(r["appear"])+int(r["vanish"]))
            self.assertEqual(int(r["new_alerts"])-int(r["old_alerts"]), int(r["appear"])-int(r["vanish"]))
            self.assertEqual(int(r["same_words"]), int(r["n"])*int(r["words_before"]))
            for field,key in [("appear","appear"),("vanish","vanish"),("entered","add"),("left","remove"),
                              ("both_alerted_but_moved","bothAlertedButRelocated"),("same_words","same")]:
                self.assertEqual(int(r[field]),item[key])
            self.assertEqual(list(map(float,list(r.values())[13:18])),item["change"])
            self.assertEqual(list(map(float,list(r.values())[22:27])),item["touched"])
            tail = list(r.values())[-3:]
            self.assertEqual(list(map(float,tail)) if any(tail) else None, v["delta"] if i==1 else None)
        self.assertEqual(skipped,48)
        for r in rows("edge-grid.csv", 48):
            distinct(r)
            v = setting(r)
            self.assertEqual(r["center"],"90")
            cells = {k:int(r["pattern_"+k]) for k in v["grid"]}
            self.assertEqual(cells,v["grid"])
            self.assertEqual(sum(cells.values()),int(r["n"]))
            self.assertEqual(sum(n for k,n in cells.items() if k[0]!=k[-1]), v["steps"][1]["change"][0])
            self.assertEqual({k:int(r[k]) for k in v["reasons"]},v["reasons"])
            # Bits are ordered by text first, reference second. Derive every
            # category independently of the metric code, including no change.
            def tally(predicate):
                return sum(n for key, n in cells.items() if predicate(*key))
            self.assertEqual(tally(lambda a,b,c,d: a=="1"), v["alerts"][1])
            self.assertEqual(tally(lambda a,b,c,d: d=="1"), v["alerts"][2])
            self.assertEqual(v["reasons"], {
                "constant": tally(lambda a,b,c,d: a==b==c==d),
                "silent": tally(lambda a,b,c,d: a==d and b!=c),
                "cancel": tally(lambda a,b,c,d: a==d!=b==c),
                "rule": tally(lambda a,b,c,d: a==c!=d==b),
                "text": tally(lambda a,b,c,d: a==b!=d==c),
                "joint": tally(lambda a,b,c,d: a==b==c!=d),
                "either": tally(lambda a,b,c,d: a!=b==c==d),
            })
        self.assertEqual(ground["rows"],210)
        totals = {"quick": Counter(), "reports": Counter()}
        for r in rows("edge-positions.csv",210):
            if r["group"]=="total":
                item = "quick" if r["method"]=="quick" else "reports"
                totals[item].update({key:int(r[key]) for key in ground[item]})
        for name, attempts in [("quick",56454),("reports",7200)]:
            c = ground[name]
            self.assertEqual(dict(totals[name]),c)
            self.assertEqual((c["attempts"],c["errors"],c["newWrong"]), (attempts,0,0))
            self.assertEqual(c["aligned"]+c["unaligned"],c["oldWords"])
            self.assertEqual(c["alignedMoved"]+c["missedMoved"],c["trueMoved"])
        self.assertEqual(ground["quick"]["aligned"],7163871)
        self.assertEqual(ground["quick"]["oldWords"],7166106)
        self.assertEqual(hashlib.sha256((base/"edge-positions.csv").read_bytes()).hexdigest(),ground["csv"])
        with ZipFile(VSIX) as package:
            for name in ("edge-plan.md","edge-location-plan.md","SELECTIONS.md","edge-guidance.json",
                         "edge-changes.csv","edge-grid.csv","edge-positions.csv","edge-results.json",
                         "edge-position-summary.json","edge-replay.json"):
                self.assertEqual(package.read("extension/research/v2/"+name),(base/name).read_bytes())

    def test_document_links(self):
        docs = [ROOT / "README.md", ROOT / "CHANGELOG.md", ROOT / "research/METHOD.md",
                *ROOT.glob("docs/*.md"), *ROOT.glob("research/v2/*.md"), *ROOT.glob("vendor/*.md")]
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
