"""Build a self-contained HTML file and an installable desktop VSIX (stdlib only)."""
import base64
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"dist"
OUT.mkdir(exist_ok=True)
HTML = OUT/"Paper Lens.html"


def read(name):
    return (ROOT/name).read_text(encoding="utf-8").rstrip()


def engine_modules():
    js = ["'use strict'; function engineBundle(){ const modules = Object.create(null);",
          "const require = key => modules[key];",
          "modules['./model.json'] = "+read('lib/model.json')+";",
          "modules['./passage-model.json'] = "+read('lib/passage-model.json')+";",
          "modules['./body-statistics.json'] = "+read('lib/body-statistics.json')+";",
          "modules['./physics-guard.json'] = "+read('lib/physics-guard.json')+";",
          "modules['./context-thresholds.json'] = "+read('lib/context-thresholds.json')+";",
          "modules['./field-checks.json'] = "+read('lib/field-checks.json')+";",
          "modules['./temporal-reference.json'] = "+read('lib/temporal-reference.json')+";",
          "modules['./figure-reference.json'] = "+read('lib/figure-reference.json')+";",
          "modules['./matched-reference.json'] = "+read('lib/matched-reference.json')+";",
          "modules['./paper-reference.json'] = "+read('lib/paper-reference.json')+";",
          "modules['./mixed-reference.json'] = "+read('lib/mixed-reference.json')+";",
          "modules['./quarter-reference.json'] = "+read('lib/quarter-reference.json')+";",
          "modules['./abstract-language.json'] = "+read('lib/abstract-language.json')+";",
          "modules['./body-language.json'] = "+read('lib/body-language.json')+";",
          "modules['./cross-reference.json'] = "+read('lib/cross-reference.json')+";",
          "modules['./note-reference.json'] = "+read('lib/note-reference.json')+";",
          "modules['./references/subjects.json'] = "+read('lib/references/subjects.json')+";",
          "modules['./references/figure-reading.json'] = "+read('lib/references/figure-reading.json')+";",
          "modules['./references/figure-summary.json'] = "+read('lib/references/figure-summary.json')+";",
          "modules['./references/paragraphs.json'] = "+read('lib/references/paragraphs.json')+";",
          "modules['./reading-reference.json'] = "+read('lib/reading-reference.json')+";",
          "modules['./budgets.json'] = "+read('lib/budgets.json')+";"]
    js.append("modules['./references/intro-mean.json'] = "+read('lib/references/intro-mean.json')+";")
    for key in ["prose","passages","review","detect","report","structure","quantities","legend","datasets","paired","extrema","figures","figure-reading","figure-spans","panel-index","reading-links","reading","claim-context","claims","trace","science","contrast","adapters","phrasing","signals","typesetting","journal","context","omissions","neighborhood","temporal","paragraph-scan","abstract-scan","local-sentences","subject-comparison","revision","revision-focus","revision-scope","claim-strength","claim-match","discourse","role-reference","abstract-roles","quarter-plan","quarters","note-pattern","note-scope","note-comparison","pair-reading","pair-policy","inspection","section-scope","observation","observation-policy","version-words","version-reference","version-transfer","version-comparison","stability","flow","manuscript","aggregate","section-review","locality","project","triple-reference","triple","audit","coverage-note","text-review"]:
        name,filename="./"+key,"lib/"+key+".js"
        js.append("modules['"+name+"'] = (()=>{const module={exports:{}};\n"+read(filename)+"\nreturn module.exports;})();")
        js.append("modules['../lib/"+key+"']=modules['"+name+"'];")
    return js


def web():
    js = engine_modules()
    js[0] = "(()=>{" + js[0]
    js.append("return modules;}\nconst modules=engineBundle(),require=key=>modules[key];")
    js.append("modules['workerSource']='('+engineBundle.toString()+')';")
    js.append("modules['fiction']= "+json.dumps(read("examples/manuscript.md"))+";")
    js.append("modules['figureExample']= "+json.dumps(read("examples/figure.csv"))+";")
    js.append("modules['../lib/body-statistics.json']=modules['./body-statistics.json'];")
    for name in ["detector","compute","plot","reader","sequence","length-guide","flow-panel","workbench","app"]:
        js.append("modules['"+name+"'] = (()=>{const module={exports:{}};\n"+read('ui/'+name+'.js')+"\nreturn module.exports;})();")
    js.append("})();")
    js = "\n".join(js)
    assert "</script" not in js.lower()
    digest = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    page = read("ui/index.html").replace("/*STYLE*/",read("ui/style.css")+"\n"+read("ui/detector.css")+"\n"+read("ui/workbench.css")+"\n"+read("ui/flow-panel.css")).replace("/*APP*/",js).replace("__HASH__",digest)
    HTML.write_bytes(page.encode())
    print(HTML.name, HTML.stat().st_size, "bytes")


def package():
    from packaged_docs import prepare
    info = json.loads(read("package.json"))
    vsix = OUT/(info["name"]+"-"+info["version"]+".vsix")
    manifest = f"""<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011" xmlns:d="http://schemas.microsoft.com/developer/vsx-schema-design/2011">
 <Metadata>
  <Identity Language="en-US" Id="{info['name']}" Version="{info['version']}" Publisher="{info['publisher']}"/>
  <DisplayName>{escape(info['displayName'])}</DisplayName>
  <Description xml:space="preserve">{escape(info['description'])}</Description>
  <Categories>Linters,Other</Categories>
  <Properties>
   <Property Id="Microsoft.VisualStudio.Code.Engine" Value="{info['engines']['vscode']}"/>
   <Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="ui"/>
   <Property Id="Microsoft.VisualStudio.Code.ExecutesCode" Value="true"/>
  </Properties>
 </Metadata>
 <Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>
 <Dependencies/>
 <Assets>
  <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>
  <Asset Type="Microsoft.VisualStudio.Services.Content.Details" Path="extension/README.md" Addressable="true"/>
 </Assets>
</PackageManifest>"""
    parts = {"extension.vsixmanifest":manifest.encode()}
    types = {"vsixmanifest":"text/xml","json":"application/json","js":"application/javascript",
             "png":"image/png","txt":"text/plain","tex":"text/plain","csv":"text/csv",
             "html":"text/html","md":"text/markdown","py":"text/plain","cjs":"application/javascript","ps1":"text/plain"}
    parts["[Content_Types].xml"] = ('<?xml version="1.0" encoding="utf-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+
        ''.join(f'<Default Extension="{ext}" ContentType="{mime}"/>' for ext, mime in types.items())+'</Types>').encode()
    for filename in ["package.json","extension.js","README.md","lib/review.js","lib/prose.js","lib/model.json","dist/Paper Lens.html",
                     "docs/USAGE.md","docs/PRIVACY.md","docs/DEVELOPMENT.md","docs/images/report-demo.png",
                     "docs/WALKTHROUGH.md","docs/PERFORMANCE.json","docs/INTERACTION.json",
                     "docs/LOCAL-RUNTIME.json","docs/LOCAL-RELEASE.json","docs/WEB-EXCHANGE.json",
                     "docs/PRE-SECTION-INTERACTION.json","docs/PRE-SECTION-WEB.json",
                     "docs/PRE-SELECTION-INTERACTION.json","docs/PRE-SELECTION-WEB.json",
                     "docs/images/reference-change.png",
                     "docs/UI-CHECKS.json","docs/Benchmarks.html","docs/REBUILD.json","docs/REBUILD-HISTORY.json",
                     "docs/DESKTOP-CHECKS.json","docs/images/desktop-start.png",
                     "docs/Sections.html","docs/SECTION-CHECKS.json","docs/images/sections.png",
                     "docs/DetectorVersions.html","docs/VERSION-CHECKS.json","docs/images/detector-versions.png",
                     "docs/Drafts.html","docs/DRAFT-CHECKS.json","docs/images/drafts.png",
                     "docs/DRAFTS.md","docs/DRAFT-HOST.json","docs/images/changes.png","docs/images/ambiguity.png",
                     "examples/draft-a.txt","examples/draft-b.txt","examples/draft-c.txt","scripts/draft-panel.cjs",
                     "examples/selection-a.md","examples/selection-c.md","scripts/change-csv.cjs",
                     "research/v2/SECOND-READ.md","research/v2/second-read.csv","research/v2/second-read.json",
                     "research/v2/second-scope.json","research/v2/second_read.py","research/v2/second_scope.py",
                     "research/v2/WHOLE.md","research/v2/WHOLE-ORDER.md","research/v2/WHOLE-FIXED.md",
                     "research/v2/whole-rates.csv","research/v2/whole-movements.csv","research/v2/whole-paths.csv",
                     "research/v2/whole-fixed.csv","research/v2/whole-order.csv","research/v2/whole-replay.json",
                     "research/v2/whole-analysis.json","research/v2/whole-switch.json",
                     "research/v2/whole-order.json","research/v2/whole-fixed.json",
                     "research/v2/raw-release.json","research/v2/INTRO-TRANSFER.md",
                     "research/v2/VERSION-SECTIONS.md","research/v2/version-plan.md",
                     "research/v2/intro-decision.json","research/v2/intro-summary.json",
                     "research/v2/intro-order.json","research/v2/intro-coverage.csv",
                     "research/v2/intro-rates.csv","research/v2/intro-curves.csv",
                     "research/v2/version-order.csv","research/v2/version-rates.csv",
                     "research/v2/version-results.json",
                     "research/v2/MIX-LOCATION.md","research/v2/mix-local.csv","research/v2/mix-local.json",
                     "research/v2/SHARED-BUDGET.md","research/v2/shared-plan.md",
                     "research/v2/baseline/files.json","research/v2/edge-plan.md","research/v2/edge-location-plan.md",
                     "research/v2/SELECTIONS.md","research/v2/edge-guidance.json","research/v2/edge-results.json",
                     "research/v2/edge-changes.csv","research/v2/edge-grid.csv","research/v2/edge-positions.csv",
                     "research/v2/edge-position-summary.json","research/v2/edge-replay.json",
                     "research/v2/NATURAL.md","research/v2/AMBIGUITY.md",
                     "research/v2/natural-plan.md","research/v2/ambiguity-plan.md",
                     "research/v2/natural-results.json","research/v2/ambiguity-results.json",
                     "research/v2/natural-rates.csv","research/v2/natural-counts.csv",
                     "research/v2/ambiguity-rates.csv","research/v2/ambiguity-cases.csv",
                     "research/v2/natural.cjs","research/v2/natural_collect.py","research/v2/natural_input.py",
                     "research/v2/intent_input.py",
                     "research/v2/shared-budget.json","research/v2/shared-order.csv","research/v2/shared-rates.csv",
                     "research/v2/local-check/report.json","research/v2/observations/index.csv","research/v2/fetch_public.py",
                     "docs/Compare.html","docs/COMPARE-CHECKS.json","docs/EXPORT-CHECKS.json","docs/images/same-draft.png",
                     "docs/BATCH-CPU.json","docs/BATCH-CUDA.json","research/v2/BATCH.md",
                     "research/v2/CALIBRATION.md","examples/manuscript-revised.md","examples/revised-checklist.txt",
                     "docs/READERS.md","docs/ACCEPTANCE.md","docs/EXECUTION.md","docs/images/science.png","docs/images/body-phrasing.png",
                     "docs/images/trace.png","docs/images/two-series.png","docs/images/project.png",
                     "docs/images/sampled-maximum.png","examples/sampled-peak.csv","examples/long-form.md",
                     "docs/images/body-targets.png","docs/images/matched.png","research/v2/MATCHED-SOURCES.md",
                     "examples/legend.md","examples/legend.csv","examples/revision-wording.md",
                     "docs/images/legend.png","docs/images/revision-wording.png",
                     "docs/images/reader-clue.png","docs/images/note-drafts.png", "docs/images/local-sentences.png",
                     "docs/images/paired-reading.png","docs/images/revision-context.png",
                     "docs/images/figure-reading.png","docs/images/subject.png","docs/images/review-passages.png","docs/images/same-context.png",
                     "docs/images/entry-hint.png",
                     "docs/images/paragraphs.png","research/v2/DUAL.md",
                     "research/v2/INTENT.md", "docs/images/revision-pair.png",
                     "research/v2/TRIPLES.md", "lib/triple.js", "lib/triple-reference.js", "docs/images/three.png",
                     "research/v2/OBSERVATIONS.md", "lib/observation.js", "lib/observation-policy.js", "lib/version-words.js",
                     "lib/version-comparison.js", "lib/version-reference.js", "research/v2/TIMELINE.md",
                     "lib/version-transfer.js","research/v2/QUANTUM-REVISIONS.md","research/v2/REVISION-NOTES.md",
                     "lib/claim-strength.js","lib/claim-match.js",
                     "lib/discourse.js","lib/role-reference.js","lib/abstract-roles.js",
                     "research/v2/SENTENCE-ROLES.md","docs/images/roles.png",
                     "research/v2/CLAIM-STRENGTH.md","docs/images/claim-strength.png",
                     "examples/strength-before.md","examples/strength-after.md",
                     "examples/physics-initial.md", "examples/physics-revised.md",
                     "docs/images/versions.png",
                     "examples/observation.md", "docs/images/observation.png","examples/panels.md",
                     "docs/images/panel-index.png","docs/images/sentence-effects.png","research/v2/PANEL-INDEX.md","research/v2/INTRODUCTIONS.md",
                     "lib/purpose.js","lib/scan-windows.js","examples/spacing.tex",
                     "examples/coincidence.md","research/v2/conditions/SOURCES.md",
                     "examples/coincidence-before.md","research/v2/FIRST-VISIT.md","research/v2/TYPESETTING.md","research/v2/STABILITY.md",
                     "research/v2/FOLLOWUP.md","research/v2/PARTICIPANTS.md","research/v2/LOCAL-EDITS.md",
                     "research/v2/FIELDS.md","research/v2/PARAGRAPHS.md","research/v2/FIGURE-READING.md",
                     "research/v2/SENTENCE-LOCATION.md","research/v2/SHORT-ABSTRACTS.md",
                     "research/v2/REPORT.md","research/v2/REPRODUCE.md","research/v2/PROTOCOL.md","research/v2/TABLES.md",
                     "CHANGELOG.md","examples/project/main.tex","examples/project/summary.tex",
                     "examples/project/results.tex","examples/project/plots.tex",
                     "examples/abstract.txt","examples/report.txt","examples/manuscript.md","examples/figure.csv","examples/review-checklist.txt",
                     "lib/signals.js","lib/typesetting.js","lib/context.js","lib/omissions.js","lib/revision.js","lib/revision-focus.js","lib/revision-scope.js","lib/contrast.js","lib/structure.js","lib/quantities.js",
                     "lib/manuscript.js","lib/journal.js","lib/figure-spans.js","lib/panel-index.js","lib/stability.js","lib/legend.js","lib/datasets.js","lib/paired.js","lib/extrema.js","lib/figures.js","lib/reading-links.js","lib/reading.js","lib/trace.js","lib/science.js","lib/deep.js",
                     "lib/budgets.json","lib/body-statistics.json","lib/adapters.js","lib/physics-guard.json",
                     "lib/neighborhood.js","lib/abstract-scan.js","lib/local-sentences.js","lib/context-thresholds.json","lib/field-checks.json",
                     "lib/temporal.js","lib/temporal-reference.json","lib/figure-reference.json","lib/matched-reference.json",
                     "lib/abstract-language.json","lib/body-language.json","lib/cross-reference.json","lib/phrasing.js",
                     "lib/note-reference.json","lib/note-pattern.js","lib/note-scope.js","lib/note-comparison.js",
                     "lib/subject-comparison.js","lib/references/subjects.json",
                     "lib/figure-reading.js","lib/references/figure-reading.json",
                     "lib/references/figure-summary.json",
                     "lib/paragraph-scan.js","lib/references/paragraphs.json",
                     "lib/section-scope.js","lib/section-selection.js","examples/paragraphs.md",
                     "lib/reading-reference.json","lib/pair-reading.js","lib/pair-policy.js","lib/inspection.js",
                     "examples/note-drafts.md","research/v2/measurement/SOURCES.md",
                     "research/v2/NOTES-TRANSFER.md","research/v2/length-plan.md",
                     "lib/audit.js","lib/coverage-note.js","lib/text-review.js","lib/editor.js","lib/claim-context.js","lib/claims.js","scripts/analyze.cjs",
                     "scripts/repeatability.cjs","scripts/compare-grammarly.cjs",
                     "lib/flow.js","lib/section-review.js","lib/references/intro-mean.json","docs/UPGRADE-2.1.md",
                     "lib/aggregate.js","lib/paper-reference.json","lib/locality.js","lib/mixed-reference.json","lib/project.js",
                     "lib/quarters.js","lib/quarter-plan.js","lib/quarter-reference.json",
                     "scripts/classify.py","scripts/classifiers.json","scripts/fetch_classifiers.py","scripts/setup_local.py","scripts/score_file.py",
                     "lib/passages.js","lib/passage-model.json","lib/detect.js","lib/grammarly.js",
                     "lib/report.js","lib/ocr.js","scripts/report-ocr.ps1",
                     "vendor/grammarly-sdk.cjs","vendor/NOTICES.md","vendor/STUDIES.md",
                     "research/METHOD.md","research/train.py","research/extract.js"]:
        parts["extension/"+filename] = (ROOT/filename).read_bytes()
    prepare(parts, "extension/")
    with ZipFile(vsix,"w",ZIP_DEFLATED) as z:
        for name,data in parts.items():
            z.writestr(ZipInfo(name,(2026,12,23,0,0,0)),data,compress_type=ZIP_DEFLATED)
    print(vsix.name,vsix.stat().st_size,"bytes")
    hashes = "".join(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
                     for path in (HTML, vsix))
    (OUT/"SHA256SUMS").write_bytes(hashes.encode("utf-8"))


if __name__ == "__main__":
    web()
    if (ROOT/"package.json").exists():
        package()
