# Build and test Paper Lens 2.1

Use [the 2.1 report](../research/v21/REPORT.md) for the current checks. Run `python test/legacy.py` to restore the frozen 2.0 sources under `test-output/pinned-20`. Execute commands tied to 2.0 study digests and recorded browser receipts there. The current release runs its own browser and packaging checks. The historical procedures follow.

[Product](../README.md) · [Methods](../research/METHOD.md) · [Experimental reproduction](../research/v2/REPRODUCE.md) · [Acceptance](ACCEPTANCE.md) · [Data handling](PRIVACY.md)

## Offline build

Use a checkout or the unpacked 2.1.0 offline source bundle. For byte-for-byte releases and the historical VSIX check, use the same Python 3.12.10 runtime with zlib 1.3.1 for every build and test invocation. Python 3.14.7 with zlib-ng produced different compressed bytes in the initial build. The uncompressed contents of all 330 VSIX entries agreed. The local release may be ahead of the public repository. Work in the directory containing `package.json`. Python 3.11+ and Node.js 22.11+ are recommended. The base build uses the Python standard library, checked-in statistics and the bundled MCP client. There is no dependency installation or network access for these steps.

```powershell
python -B scripts/evidence_page.py --check
python -B scripts/compare_page.py --check
python -B scripts/section_page.py --check
python -B scripts/version_page.py --check
python -B scripts/drafts_page.py --check
python scripts/build.py
node --test --test-isolation=none test/*.test.js
python test/release.py
node test/guide.cjs
node scripts/analyze.cjs --help
python -B test/guide_coordinates.py
```

The build writes `dist/Paper Lens.html`, `dist/paper-lens-2.1.0.vsix` and `dist/SHA256SUMS`. The checksums are relative to `dist`. Compare them with `Get-FileHash -Algorithm SHA256 -LiteralPath 'dist/Paper Lens.html','dist/paper-lens-2.1.0.vsix'` on Windows or run `sha256sum -c SHA256SUMS` inside that folder. Edit source modules and rebuild. Changing the generated JavaScript directly invalidates its inline script integrity check.

```powershell
node scripts/analyze.cjs examples/manuscript.md --data examples/figure.csv --output my-review.json
node scripts/analyze.cjs examples/abstract.txt --profile abstract --abstract combined --contexts
node scripts/analyze.cjs examples/project/main.tex --include examples/project/summary.tex --include examples/project/results.tex --include examples/project/plots.tex --domain physics --budget p01
```

The CLI reads UTF-8 and normalizes line endings. It accepts `--prior OLD_FILE`, `--body edits`, `--engine desklib` or `--engine luca`. Use `--cpu` only with the latter two engines. Without `--output`, the review goes to standard output. JSON is the default. Add `--text-report` for a short, UTF-8 checklist. An explicit output name must be unused and end in `.json` or, with that option, `.txt`. Treat terminal logs and reports as private.

The [coordinate check](../test/guide_coordinates.py) runs these three examples, checks the two conflicting phrases in Markdown and LaTeX, and independently intersects reported intervals with the four source files. A second run uses a temporary folder with spaces and Chinese characters, adds a non-BMP comment to each file and saves it with a UTF-8 BOM and CRLF line endings. The test also checks that the second attempt to save a report to an occupied path fails without changing the original bytes.

The [offline comparison page](Benchmarks.html) is a separate document. Its [generator](../scripts/evidence_page.py) validates the archived counts, dimensions, graph scales and delta estimates in three result files before embedding them. Run `python -B scripts/evidence_page.py` after an intentional change to the sources, then rebuild the VSIX. The release test reassembles the page in memory and checks both embedded asset hashes.

The [same-draft viewer](Compare.html) accepts a Paper Lens JSON report saved from the desktop extension, CLI or standalone editor. `node scripts/pair-example.cjs` regenerates the example in memory and checks it against the saved fixture. `python -B scripts/compare_page.py --check` compares its HTML with the current viewer sources and production reference tables. Omit `--check` to rebuild. `node test/compare.cjs` checks real offline exports using the browser environment below. Add `--local` for the extra Desklib CPU run.

## Architecture

| Paths | Responsibility |
| --- | --- |
| `extension.js`, `lib/editor.js`, `lib/project.js` | Source snapshots, atomic range checks, cross-file maps, commands, panel lifecycle, save checks, opt-in external connection |
| `lib/structure.js`, `lib/prose.js` | Manuscript tree and labels before masking, sentence and clause locations, language and markup handling |
| `lib/passages.js`, `lib/detect.js`, `lib/review.js` | Legacy score, passage highlights, editorial checks and legacy abstract model |
| `lib/signals.js`, `lib/contrast.js`, `lib/phrasing.js` | Nonoverlapping research windows, score selection, coefficients and reference populations |
| `lib/abstract-scan.js`, `lib/neighborhood.js`, `lib/context.js` | Optional overlapping abstract contexts, phrase omission tests, historical alert rates |
| `lib/aggregate.js`, `lib/locality.js`, `lib/temporal.js` | Separate comparisons across papers, adjacent paragraphs and time periods |
| `lib/note-comparison.js`, `lib/note-pattern.js`, `lib/subject-comparison.js` | Optional drafting-session reference and secondary abstract reference. Each has a separate eligibility test. |
| `lib/paragraph-scan.js`, `lib/triple.js` | Independent paragraph inputs to Desklib, and a manually selected group with a separate offline score. |
| `lib/observation.js`, `lib/pair-reading.js`, `lib/inspection.js` | Recheck the identity of a measurement, compare paired sentences and map both numbers to their sources. |
| `lib/figure-reading.js`, `lib/reading-links.js`, `lib/revision-focus.js` | Interpretation and reading clues, paired revision ranges and explicit unmapped cases. |
| `lib/quantities.js`, `lib/claims.js`, `lib/figures.js`, `lib/paired.js`, `lib/datasets.js` | Claims, conditions, units, data and figure links |
| `lib/science.js`, `lib/reading.js`, `lib/trace.js`, `lib/revision.js` | Logic, reading roles, paragraph retrieval and revision links |
| `lib/manuscript.js`, `lib/audit.js`, `scripts/analyze.cjs` | Analysis orchestration, current evidence and JSON and checklist exports |
| `lib/adapters.js`, `lib/deep.js`, `scripts/classify.py` | Optional classifier contract, local child process and batch scoring |
| `lib/report.js`, `lib/ocr.js`, `scripts/report-ocr.ps1`, `lib/grammarly.js` | Imported report matching, optional Windows recognition and external connector |
| `ui/`, `scripts/build.py` | Shared offline/webview interface, worker, plots, reader task, HTML integrity and VSIX assembly |
| `research/v2/`, `test/` | Frozen scores, derived statistics, source-specific processing, evaluation and regression fixtures |

The package builder has an explicit module order, JSON registry, UI module registry, media type list and extension file list. Add a new module to all applicable lists. Test Node, the worker and the generated HTML because a Node import can succeed while an embedded module is missing. Source positions are half-open UTF-16 intervals. Evidence series point indices refer to the sorted input. Any asynchronous result must still match the current revision, detector and window sequence.

### Checking a single section

`paperLens.section` passes the current document and UTF-16 cursor range to a short-lived local Node worker in [section-selection.js](../lib/section-selection.js). It uses the same journal parser and inherited heading roles as the manuscript scan. A second parse must reproduce the section body’s token, sentence and paragraph positions. The host checks the document version and selection again before opening a panel. Unsupported ranges never expand into a whole-file review. The host validates a normalized length and role acknowledgement, blocks connector requests and retains the editor range for navigation and a single replacement.

[Parser tests](../test/section-selection.test.js) cover LF, CRLF, LaTeX delimiters, comments, inline headings, non-BMP characters, rejection and scoring. [Browser cases](../test/browser-v2.cjs) use simulated host messages for stale state and replacement. [VS Code checks](../test/host.cjs) run the actual command after installation. The public corpus replay calls the same range function directly. See [sections 43–45 of the reproduction guide](../research/v2/REPRODUCE.md).

## Regression and packaging

The [source-cache run](REBUILD.json) contains the ordered command digest, elapsed time by stage and classifier input counts for the historical 272-step build. The [record generator](../research/v2/rebuild_record.py) requires a complete, matching plan and a successful comparison. It uses existing input-matched scores. Follow the [replay instructions](../research/v2/REPRODUCE.md) to repeat the run with your own source cache. Newer supplemental studies are separate checks.

In a Git checkout only, run `python -B test/checkout.py` after building. It compares the prospective Git blob IDs with and without clean filters for each entry in the source archive and also checks ignore rules. It does not stage, commit or publish anything. Three mixed-ending files with recorded byte digests have explicit exceptions in `.gitattributes`. This check covers the local Git configuration. The source ZIP round trip is checked separately and does not require Git.

The core test file imports `panel.cjs`, `detector.cjs` and `connector.cjs`. OAuth tests simulate the remote endpoints with a real loopback callback. The release check validates relative hyperlinks, archive integrity, version, copies of included files, script hash, model inclusion and checksums. To create a local source archive after all checks, run the bundle script from a clean source tree.

```powershell
python -B scripts/desktop.py
python scripts/bundle.py
python test/bundle.py
# Also run the research checks in the extracted tree when the research environment is ready.
& "$env:LOCALAPPDATA\PaperLens\v2\env\Scripts\python.exe" -B test/bundle.py --research
```

The two primary downloads have their own checksums. The source archive and its sidecar are separate to avoid circular digests. Review the sorted paths in `scripts/offline-files.txt` whenever a file is added, removed or renamed. Only listed files and the three primary build outputs can enter the archive. No Git credentials or local model files are needed. The tests unpack into a fresh folder under `test-output` and verify that rebuilding on the same platform reproduces the installed files and source bundle. Use a new folder for a changed measurement series.

The release suite checks the exact shipped pair of contrast coefficients and cutoffs. A refit using a different BLAS configuration can change the last bits of both files. Keep both files from the same measured run. The independent [refit diagnostic](../research/v2/refit-review.json) includes a deliberately mismatched comparison. `test/bundle.py --research` runs the primary offline evaluation and separate checks of the entry mode, section selection, numerical refit, drafts from notes, revision lengths, batch stability, combined alerts, full section inputs and fixed calibration checks. Newer studies extend the acceptance suite without changing the original replay counts.

## Browser and extension integration

Install Playwright only for browser QA. Use an existing Chromium-family executable by setting `EDGE_EXE`, or install Chromium with the Playwright CLI. The default standalone tests block HTTP and HTTPS. The second suite also exercises a simulated webview. The additional `--local` run uses both real optional classifiers on fictional exports and can take a few minutes.

```powershell
npm install --prefix test-output/browser --no-audit --no-fund --save-exact playwright@1.62.1
$env:NODE_PATH = (Resolve-Path 'test-output/browser/node_modules').Path
node test-output/browser/node_modules/playwright/cli.js install chromium
node test/browser.cjs test-output/screens
node test/browser-v2.cjs
node test/browser-v2.cjs --local
node test/evidence.cjs
node test/guide.cjs --local
```

Use [the separate setup steps](USAGE.md#local) before requesting local inference. To install into a fresh, disposable desktop profile and run the extension tests on Windows, use one of the following commands. The second command adds score-only subprocess checks within the installed extension host.

```powershell
.\test\host-qa.ps1
.\test\host-qa.ps1 -CodeCommand 'C:\path\to\VSCode\bin\code.cmd' -LocalDetectors
```

The runner needs permission to launch VS Code and create temporary profile files. The profile is separate from the working VS Code profile. The result is copied to `test-output/host-v2.json`. The host checks activation, source mapping, undo, stale edits, package modules and panel handshakes. Native file dialogs and every possible VS Code interaction are outside those tests. OCR is disabled for this runner.

### End-to-end section edit in a disposable VS Code window

The standard extension-host suite checks VS Code APIs, diagnostics, real classifiers and the panel acknowledgement. For a second integration route, point the following command at an extracted Windows x64 VS Code installation. It needs Playwright for Node. Use its normal local dependency lookup or the `NODE_PATH` used in the browser suite. The test uses the supplied Code.exe binary. It installs the VSIX in a new temporary profile with telemetry, auto-updates, chat and autosave disabled in its settings.

```powershell
& .\test\panel-qa.ps1 -CodeRoot $codeRoot
python -B test/ui_receipt.py
```

The [editor side](../test/panel-host.cjs) opens a copy of the fictional coincidence manuscript with CRLF and an extra non-BMP character. The [Playwright driver](../test/panel-ui.cjs) operates the real extension webview with the keyboard. The test follows the first window to the editor, changes the draft from 69 to 77 words, undoes and redoes that change in the panel, applies it, undoes the editor change and checks the stale guard. The editor verifies the entire file and unchanged disk copy. The first hidden-window pointer test timed out before source navigation. The passing keyboard test is separate from browser mouse coverage.

The second command checks the [recorded verification](UI-CHECKS.json) against installed runtime and test file fingerprints. It does not launch VS Code. To capture a fresh record, run `test/browser-v2.cjs --local` with Node, `host-qa.ps1 -LocalDetectors` and `panel-qa.ps1` on the same build. Then run `python -B test/ui_receipt.py --export test-output/fresh-ui.json` with an unused destination. The test directories contain disposable profiles and local logs. Keep them private.

## Maintenance

To refresh the optional MCP client from the lockfile, use `npm ci --prefix scripts/connector-deps --ignore-scripts --no-audit --no-fund` followed by `node scripts/connector.cjs scripts/connector-deps` and rebuild. Review [third-party notices](../vendor/NOTICES.md). The connector version follows the package version. `test/live.cjs` can open an external authorization flow and send a fictional paragraph. It is excluded from the normal checks.

For a release, update the package version, report schema if needed, download names, documentation and allowlists. Use fictional examples for screenshots. Run all selected checks on the final artifacts. Keep evidence for each branch of the validation protocol and document regressions before changing a default.

### Replaying a user-visible example

```powershell
node scripts/analyze.cjs examples/long-form.md --three 2
node scripts/analyze.cjs examples/physics-revised.md --prior examples/physics-initial.md --version-check
node scripts/analyze.cjs examples/observation.md --raw-only
node scripts/analyze.cjs examples/note-drafts.md --note-drafts
node scripts/analyze.cjs examples/manuscript.md --subject quantum --data examples/figure.csv
# Requires Desklib installed separately
node scripts/analyze.cjs examples/paragraphs.md --engine desklib --paragraphs
```

The first example writes the optional panel to `research.three`. Its paragraph numbers start at 1. The document's internal paragraph IDs start at 0. The second keeps scientific findings available even when no prose cutoff is active. A numerical link can contain `contextReview.before` and paired term positions. A missing reference is a separate outcome.

To inspect a compiler or application change, keep the original experiment scripts intact and rebuild their fixed comparisons first. The production comparison of selected observations runs after the frozen `science` result. Unit tests verify both states. Generated references and study ledgers are checked by `research/v2/verify.py`. Re-deriving a statistic against different data requires a new test split and report.

### Research-only experiments

Use [the replay guide](../research/v2/REPRODUCE.md) for a clean reconstruction. `research/v2/matched_lock.py` checks the 120 separately written drafts and their inputs. `matched_reference.py` regenerates the small counts file used by the UI. Neither of these operations reads pixels at runtime. The optional `conpara_component.py` is a separate two-logit classifier for batch tests only. Its parameter archive and tokenizers require explicit local setup. `snap_sources.py` processes archived text records and stores their hashes and identifiers for holdout checks. This project does not run SnapJudge software. Preserve both the input selection and the frozen validation thresholds when reproducing the measurements.

### Following a score back to the draft

`lib/context.js` provides ranges and a single omission calculation. `lib/omissions.js` applies it in reading order to the chosen quick engine, preserving unavailable states. The browser computes one table on demand. `lib/audit.js` can serialize that window with `sentenceWindow` or every quick window with `sentenceEffects`. Positions are UTF-16 half-open intervals. Never use a quick score to fill in missing local-classifier explanations.

`lib/local-sentences.js` creates a separate list of measurement inputs. When an actual comparison is possible it uses `paper-lens-input/2-omissions` with `primary` equal to the original request length. `scripts/classify.py` computes the prefix as a separate batch before scoring the suffix. It returns the combined input fingerprint, primary count and score rows. The consumer validates the requested component, pinned revision, split, length and channels. It drops all imported annotations and constructs ranges from the current source. Only the original rows reach the threshold calculations. The complete local tables go into the optional report. The unextended file schema and stream remain supported.

Run `python -B test/score_request.py` for the file and stream boundaries. `node test/guide.cjs --local` and `node test/browser-v2.cjs --local` exercise real optional classifiers when installed. [Adapter parity](../research/v2/local-check/report.json) uses saved scores and public abstracts. It checks the combined text request, component channels, subtraction and report positions. Replaying these numbers cannot validate the precision of a new detector.

```powershell
node scripts/analyze.cjs examples/manuscript.md --sentence-effects --data examples/figure.csv
node scripts/analyze.cjs examples/coincidence.md --domain general --prior examples/coincidence-before.md
node scripts/analyze.cjs examples/panels.md
node scripts/analyze.cjs examples/spacing.tex
```

Check `research.windows[].sentenceEffects`, `revisions.sameText` and the figure index in the report. `lib/panel-index.js` groups explicit mentions and keeps the source of a borrowed number. `lib/typesetting.js` repairs the scored view while preserving editor offsets. `lib/stability.js` compares changed threshold decisions around uniquely matched sentences.

### Responsiveness checks

Run `node research/v2/latency.cjs` for engine cost and `node test/interaction.cjs` for an offline Edge or Chromium run with the same Playwright setup used by the browser tests. Both write to `test-output/benchmark`. The latter times a synthetic multiline fill and ten edits per size. Completion uses browser animation frames as a proxy for what a reader sees. Real keyboard input, system clipboard latency, VS Code rendering and screen refresh timing are outside that measurement. Keep historical results separate when the UI or test hardware changes.


For the release comparison, use `python -B test/interaction_pair.py --check docs/INTERACTION.json` to reconstruct the two HTML files and recheck their digests and the eight runs. `--run` instead starts a new offline series under `test-output/benchmark`. Both builds share the worker and scheduler. Only one has the guard against redundant input events. There are four multi-line fills and 40 insertions or deletions per length and build, plus one undo check per fill. The [release measurement](INTERACTION.json) and [the preceding one](PRE-SELECTION-INTERACTION.json) have different HTML digests. The [earliest test](PERFORMANCE.json) has its own controls. In the release series median time to a result after filling 8,409 words fell from 496.75 to 425.85 ms. Single edits at this length took 283.00 and 285.25 ms, respectively. The [report](../research/v2/REPORT.md) includes the other lengths and results that were slower.

### Following an edit through the analysis

Start with [the paired example](WALKTHROUGH.md). `node --test --test-isolation=none test/text-review.test.js test/journal.test.js` checks the two text exports, matched evidence, source positions and reference fragments. `lib/journal.js` repairs only identified period boundaries within a paragraph, after source parsing and before sentence-level work. It rebuilds sentence and clause links and records zero-based period offsets under `inputs.typesetting.journalStops`. Two earlier parser comparisons remain in the [reproduction guide](../research/v2/REPRODUCE.md). A later parser can change a suggested edit even if no detector decision changes.

The classifier checks in `test/host.cjs` run in an isolated VS Code installation. Its webview probes require a reply from both tabs. Browser interactions and controlled message simulations cover additional actions. This separation matters when investigating a broken click or a changed desktop shortcut.


### Local classifiers on long articles

`python -B test/prior_runtime.py` restores the earlier measurement script and CLI in a temporary directory for [the first run](LOCAL-RUNTIME.json). It then checks [the current run](LOCAL-RELEASE.json) with the current code and compares 3,076 recorded window rows across releases. For only the current run, use `node test/long-local.cjs --check docs/LOCAL-RELEASE.json`. Neither check loads a classifier. Timing and hardware details describe the recorded runs.

To repeat the actual measurements, first prepare the [public article cache](../research/v2/REPRODUCE.md), both [local detectors](USAGE.md#local), CUDA and the Playwright environment from above. The first sample is closest to 8,409 words in the approved source list. The other two have its median and maximum article lengths. Nothing is read from a live editor. Use a new scratch directory for each run. Temporary files contain public article excerpts, scored inputs and local reports.

```powershell
$trial = Join-Path 'test-output' ('long-' + [Guid]::NewGuid().ToString('N'))
$py = Join-Path $env:LOCALAPPDATA 'PaperLens\v2\env\Scripts\python.exe'
$bench = Join-Path $env:LOCALAPPDATA 'PaperLens\v2\research-20261223'
& $py -B test/long_local.py $bench $trial
if ($LASTEXITCODE) { throw 'Source extraction failed' }
foreach ($variant in 'quick','desklib-cuda','luca-cuda','desklib-cpu','luca-cpu') {
  node test/long-local.cjs --measure $trial $variant
  if ($LASTEXITCODE) { throw "Failed to run $variant" }
}
node test/long-local.cjs --collect $trial (Join-Path $trial 'measurements.json')
node test/long-browser.cjs $trial (Join-Path $trial 'exchange')
```

The GPU test requests the CUDA configuration and verifies the actual device returned. CPU-only systems can run the quick and CPU commands separately. The combined check requires both devices. The browser test loads the built HTML, checks the full draft, exports 76 ordinary inputs and 337 omission inputs per engine, runs the installed score-file program, then checks words, source locations and imported scores. The file must fail to load on a changed text and work again after undo. Use the same environment for this comparison. A changed arithmetic backend, formula or runtime may produce a different raw score close to the threshold.

### Sensitivity to batch composition

The optional `--check-batches` CLI argument requires an installed local classifier and a JSON report. After the ordinary command finishes, a second process verifies the same revision, device, precision and input fingerprint for each distinct main window. The first result remains in `research.windows`. The extra `research.batchReview` object records both readings, the original location and whether the decision changed. It omits extra neighborhood, paragraph and sentence-deletion queries. Input fingerprints establish correspondence only.

- Run `node test/repeat-run.cjs` offline to verify the stored CPU and CUDA receipts. For a fresh run follow [the separate instructions](../research/v2/REPRODUCE.md).
- The [5,896-input study](../research/v2/BATCH.md) reorders, removes and isolates inputs on the same device. The CLI checks only one of those comparisons. A stable result in that check can still move on a different batch.
- The [saved-report viewer](Compare.html) recomputes the cutoffs from the shipped tables. It checks the declared draft hash, shape, locations and word counts before pairing rows. If the user additionally opens the source, it computes SHA-256 locally and checks line positions. Any report, including one carrying a matching hash, may have been edited. The page does not verify identity, execute user code or pool classifier decisions.

### From the installed extension to a saved comparison

Use the same VS Code root and Playwright environment as for the panel test. Run this in a disposable local profile. The script installs the current package, opens a fictional manuscript with CRLF and a non-BMP character in its title and uses the VS Code simple file dialog to save both reports under a new temporary folder. It also opens the installed `docs/Compare.html` in an offline browser, checks the exact original text and verifies that the editor and the file on disk were unchanged. It does not open the user's VS Code profile. The [test observations](EXPORT-CHECKS.json) record the file digests and offsets. The release suite checks those recorded values without starting VS Code. An initial attempt timed out after entering the second filename. The test now checks the title and waits for a stable directory and exact unused path before pressing Enter. It can refill the field if initialization changes it. It never retries a write. Both reruns used one fill per file. The native OS dialog was outside this test.

```powershell
& .\test\export-qa.ps1 -CodeRoot $codeRoot
```

### Desktop writing kit

Use `docs/Start.html` in the source tree. For an extracted `dist/paper-lens-desktop-2.1.0.zip` open `Start.html` at the top of the extracted folder. The archive contains the editor, the [draft comparison](Drafts.html), four separate report pages, the VSIX, examples, the quick CLI and the scripts to use optional local detectors. References in technical notices and the extension manual may refer to files in the full source bundle. Neither ZIP includes model weights, a Python environment or raw study archives.

The VSIX and desktop ZIP contain a subset of the full tree. [The packaging step](../scripts/packaged_docs.py) keeps links to shipped files and HTTPS links intact. A link to an omitted source artifact is printed with its path from the root of `paper-lens-offline-2.1.0.zip`. Missing images, paths absent from the source archive and lost fragments fail packaging. [A separate check](../test/package_links.py) resolves every remaining link against the actual archive, reconstructs each changed URL and compares the entire Markdown file byte for byte with its original. The source ZIP contains the unchanged documents.

```powershell
python -B scripts/desktop.py --page
python -B scripts/build.py
python -B test/release.py
python -B scripts/desktop.py
python -B scripts/desktop.py --check
python -B test/desktop.py
```

The first step updates the source launch page. The builder renders a separate copy with relative paths for the top of the extracted folder. Its chart uses `examples/figure.csv`. The archive has a SHA-256 sidecar and an internal `CHECKSUMS.sha256` file. The desktop test reconstructs it in memory and extracts it to a temporary path that contains spaces and Chinese characters. Default tests run the two example papers without loading models or launching a GUI. Add `--browser` for offline Edge or Chromium using the Playwright environment above. Add `--local` for the separately installed classifiers. This switch starts actual inference on the fictional text only. The [recorded browser run](DESKTOP-CHECKS.json) applies to its listed versions, tests and pages.

The full archive excludes nested ZIP files. Build the desktop kit first before running `test/bundle.py`. That test rebuilds the small kit from the extracted source as well as checking the editor and VSIX.

### Section comparison

The [section comparison](Sections.html) is an offline HTML file. It reads no manuscript. Rebuild the data display from the recorded experiments. The source package includes the program, data and browser test.

```powershell
python -B scripts/section_page.py --check
node test/section-page.cjs
```

The browser test requires the Playwright and Edge settings above. It compares each of 60 settings with the original measurement tables, checks the uncertainty bars and the counts for the second opinion, and verifies that the introduction aggregate is unavailable for abstracts. An early check using a helper for disabled controls returned false for an option carrying the native disabled attribute. The current test checks that attribute, the DOM property and the CSS disabled state. It also verifies actual keyboard navigation both with and without the disabled option. The [receipt](SECTION-CHECKS.json) identifies the tested files, browser and widths. For numerical unit tests of the supplemental studies, run `python -B test/section-studies.py` with the [research environment](../research/v2/REPRODUCE.md).

### Comparing 1.1 and 2.0 on the same inputs

[DetectorVersions.html](DetectorVersions.html) contains the original 175 operating-point rows and 1,965 ranking rows. Rebuild with `python -B scripts/version_page.py`. Add `--check` to verify its bytes only. The builder verifies both SHA-256 digests and the CSV format. [The browser test](../test/version-page.cjs) reads the underlying JSON separately, verifies the controls, displayed numbers, interval positions, missing states and downloads, and tries four views at ten widths. Run `node test/version-page.cjs` in the Edge test environment. [Results](VERSION-CHECKS.json) cover 440 combinations, with repeated measurements of the same rates in different views. The page has no file input, scoring or network access. Changes to this page also require rebuilding the distribution and retesting the desktop kit.

### Compare two or three drafts

[Drafts.html](Drafts.html) is an independent offline page and the content of the VS Code command `paperLens.drafts`. [The page builder](../scripts/drafts_page.py) uses the same engine modules as the main editor. Its worker uses [the match index](../ui/overlap-core.js), [the report reader](../ui/pair-core.js) and [the link to current windows](../ui/draft-review.js). The two-draft view runs [both checks](../ui/draft-changes.js) separately. It reuses the source and alignment code but adds uniqueness, character and reverse-position checks. The browser and the extension use [one CSV validator](../scripts/change-csv.cjs) for these positions. The [extension bridge](../scripts/draft-panel.cjs) sends the selection after the page is ready. It accepts paths from VS Code's file dialog only. UTF-16 offsets use LF in the page. The bridge maps back across a possible initial BOM, partial first line and CRLF. It can select a position, open a local file or copy a validated table. The underlying manuscript remains read-only in this command.

```powershell
python -B scripts/drafts_page.py --check
node --test --test-isolation=none test/drafts.test.js test/draft-bridge.test.js test/change-review.test.js test/ambiguity.test.js
node test/drafts.cjs
node test/drafts.cjs --local
& .\test\draft-qa.ps1 -CodeRoot $codeRoot
```

Omit `--check` on the first command to regenerate the page after an edit. Then rebuild the VSIX before the installed test. The Node tests cover exact matches, changed symbols, reports, selection offsets, file restrictions and a mock clipboard. The browser tests use the Playwright environment above. The [recorded local run](DRAFT-CHECKS.json) includes both optional classifiers in CPU mode, each producing one original report for the three-draft check and two separate reports for the two-draft check. The page only checks and maps those reports. It never calls a classifier. The [installed test](DRAFT-HOST.json) opens a fictional selection in a fresh profile and uses the built-in simple file dialog to add B and reports. It checks three source jumps across both review modes. The test changes the editor from outside the panel, confirms that jumps are disabled and undoes its own insertion. It leaves the clipboard alone. The installation test accounts for VS Code reformatting the installed manifest and adding installation metadata. The release test compares the original manifest in the VSIX byte for byte.

The current browser and host checks write to `test-output/drafts/local-receipt.json` and `test-output/draft-host/result.json` respectively. The release test compares page and test fingerprints against the archived records. It checks offline results without invoking either UI. For the numerical study run `python -B test/mix-studies.py` in the research environment. Details and separate denominators are in the [three-draft study](../research/v2/MIX-LOCATION.md).

### Joint alert counts and selection boundaries

External readings remain independent. The [shared-budget study](../research/v2/SHARED-BUDGET.md) uses fixed detector outputs and ranks on calibration panels. It does not change the extension or impose a joint cutoff. Run `python -B test/shared-study.py` in the research environment to check the finite-sample arithmetic.

For a one-word change, distinguish the text at the cursor from its scored window. See the [selection protocol](../research/v2/edge-plan.md). For the two-version demo the page can evaluate each 89- and 90-word body window with both the 60-word and 120-word settings. The optional two off-diagonal readings never replace a production decision. The quick contrast must be computed again for the second reference. A local classifier's raw output stays the same within each row. Run `python -B test/edge-study.py` for the numerical examples and the check of the application with constructed scores. The [public selection results](../research/v2/SELECTIONS.md) include all three methods. The [guide check](../research/v2/edge_guide.py) only rebuilds UI decisions from the paper text when `--cache` is supplied. Without the cache it verifies the stored counters and digest from the recorded numerical inputs.

[Real revisions](../research/v2/NATURAL.md) use two sets of annotations, linked sentences and edits to individual words. [Additional cues](../research/v2/AMBIGUITY.md) in [the two-draft module](../ui/ambiguity.js) are checked independently of the alignment itself. The browser covers a late file read, cancelled import, changed compound terms and repeated text. To replay both populations from the supplied records run `python -B test/natural-study.py` and follow the [offline commands](../research/v2/REPRODUCE.md).
