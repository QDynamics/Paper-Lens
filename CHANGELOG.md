# Changes in Paper Lens

## 2.1.0 · Scientific introductions

- Align punctuation after masked inline math across automatic and LaTeX analysis. Keep source coordinates for formula checks.
- Compare body and introduction thresholds on identical observations. Show the weighted mean percentile for eligible introductions separately from the existing highlights.
- Inspect argument cues and complete sentences across paragraph boundaries. Optional local detectors score the additional text separately.
- Add an offline comparison with pasted Grammarly summaries and a [retrospective evaluation](research/v21/REPORT.md). The [guide](docs/UPGRADE-2.1.md) explains the new readings and their limitations.

## 2.0.0 · Local research release

The default workflow reviews English scientific manuscripts on the device. Existing 1.1.0 drafts and text reports require no migration. The project view is read-only with respect to the underlying files. Keep the previous VSIX if you need the original interface.

The [Chinese start page](docs/Start.html) opens the editor, a workspace for two or three drafts and four offline report tools. The optional desktop kit includes the VSIX, CLI, examples and checksums. Its [extraction test](test/desktop.py) runs in a folder with spaces and Chinese characters.

The [version comparison](docs/DetectorVersions.html) shows which alerts each version gained or lost. A separate view compares rankings at matched empirical false-positive rates. It includes uncertainty intervals, original-only controls and both study tables.

### Detection and comparison

- The editor explains the start and end of abstract eligibility and the body window splits. At 89 and 90 words, a [same-text check](docs/USAGE.md#为什么加一个词会整段变色) shows both references, leaving active reports unchanged. The [selection study](research/v2/SELECTIONS.md) compares changes in alerts and the positions of highlights on abstracts, introductions and paragraphs discussing a figure.
- Fixed undo after rapid input. A whole draft, a selection replacement and subsequent typing each get their own step. Adjacent keystrokes of one kind can still share a step.

- Added a [comparison between the actual 1.1 and 2.0 inputs](research/v2/VERSION-SECTIONS.md) and a [test of existing cutoffs across sources](research/v2/INTRO-TRANSFER.md). The fixed mean cutoff lost mixed drafts on an additional set. Flagged coverage remains the default section reference.
- In **Compare Two or Three Drafts**, examine a word in two versions. [The two-draft view](docs/DRAFTS.md) shows both contexts, raw readings, reference lines and any change of comparison. It can also read two stored reports with matching settings. The command ID remains `paperLens.drafts`.
- Mark differences in complete words and alternate six-word matches in the two-draft view. [Revision checks](research/v2/AMBIGUITY.md) include the number of correct matches also marked. Discard a report that finishes loading after an edit. Keep both drafts intact when file selection is cancelled.
- Evaluated [one shared false-alert budget](research/v2/SHARED-BUDGET.md) on 23 existing comparisons. No combination met the predeclared requirements. Both classifier readings stay separate.
- Added [three-draft review](docs/DRAFTS.md) to the browser and VS Code. A and B identify matching word sequences. C receives its own score, optionally from a saved report. Matching phrases can include different signs, formulas and citations. Inspect them at their original positions.

- Check how many original and revised versions trigger an alert when reviewing the opening or the [whole section](docs/Sections.html). The comparison covers 8,000 inputs from 3,000 papers. [Overlapping detections](research/v2/SECOND-READ.md) show what happens when authors consult both local classifiers.

- [Compare two reports](docs/Compare.html) from the same draft offline, including the original score, cutoff and location. [Batch sensitivity](research/v2/BATCH.md) is measured separately. The optional `--check-batches` command-line switch repeats main windows one by one with the selected local classifier.

- Added a [self-contained comparison page](docs/Benchmarks.html) covering 16 historical groups and five drafting and editing stress tests. Export the current group with denominators, intervals and observed counts.
- Compared the optional note-drafting check across [two separate sets of quantum revisions](research/v2/NOTES-TRANSFER.md). Preserved zero coverage in the first rewrite set and repeated local inference on 224 inputs, including four spacing differences.

- Reviewed low false-positive performance on the [same eligible research samples](research/v2/CALIBRATION.md). The historical quantum abstract result held up at matched rates. Results for physics introductions and figure interpretation depend on the population and detector.
- Rejoined abbreviated journal titles with volume information within a paragraph. Recorded source offsets and preserved two prior comparison runs. See [the boundary tests](test/journal.test.js).
- Added [a second manuscript and paired checklist](docs/WALKTHROUGH.md) and repeatable [browser timing comparisons](docs/INTERACTION.json). The quick score can increase after a scientific correction.

- Added the flagged-passage list and links between a marked passage and its actual scored window. The offline sentence table recomputes the selected statistic after leaving out one complete sentence at a time. Export the open table or request every window with `--sentence-effects`.
- Added optional **Compare sentence changes** for both installed classifiers, including the offline file route. Original inputs are scored in a separate batch before the omissions. Only complete, untruncated comparisons get a raw difference. See [the validation](research/v2/REPORT.md) and [the recorded replay](research/v2/local-check/report.json).
- Fixed spaces left by masked TeX around punctuation and words split by common formatting commands. Check the original offsets in the [typesetting study](research/v2/TYPESETTING.md).

- Added a separate abstract comparison for quantum physics and other physics, and an optional one-session comparison for drafts from research notes. The report identifies the comparison population.
- Added independent Desklib whole-paragraph readings and a three-paragraph computer science comparison. Unsupported lengths, standalone figure summaries and proof passages have explicit limitations. Multiple classifiers are never silently merged.
- Evaluated brief edits, edits by human participants, two local scores for numbered figure passages and document-level false alarms. These trials include unsuccessful comparisons and names of the source datasets.

- Added distinct research windows for abstracts, introductions, body text and figure interpretation. Scores include raw values, reference ranks, word coverage, skipped text and the available historical false alarms.
- Added optional paired wording statistics with signed contributions, an overlapping context check for abstracts, an experimental paper-level comparison and a Desklib neighborhood analysis for mixed passages.
- Added opt-in **Revision wording** for exact 120-word body passages. The 60-word candidate exceeded its false-alert allowance. Explicit proofs and manual PDF review support withholding prose thresholds.
- Kept 1.1 archive highlights, Model, Style, Review, inline suggestions and imported report previews separate from the research scan.
- Added optional pinned local Desklib and Lukkinen classifiers, a score-file exchange for the HTML app and a command-line tool. Installation requires a separate explicit step. No classifier weights ship in the extension.
- Retained missed short samples, high historical false positives, overlapping public splits, clipping and selection effects in [the evaluation](research/v2/REPORT.md).

### Scientific reading

- Follow an explicit panel range or a later panel letter to the figure number that supplied it. Read adjacent sentences without automatically treating them as supporting evidence. See [the panel evaluation](research/v2/PANEL-INDEX.md).
- Compare identical sentences that cross a window cutoff when only their context changes. The two windows retain independent source locations and the same comparison rules. [Version stability](research/v2/STABILITY.md).
- Kept the existing introduction ranking after a held-out regression. A sliding excerpt experiment also missed its adoption criteria. [Introduction retrieval](research/v2/INTRODUCTIONS.md) and [first-hit localization](research/v2/FIRST-VISIT.md).

- Added an optional abstract sentence map with competing roles, exact clues and a low-margin open state. Documented computer science and quantum transfer separately.

- Added experimental claim-strength review for revisions with links to both drafts. Published negative results on causal language and a targeted audit of 60 original revision pairs.

- Linked figure-reading sentences to a possible figure and caption. Added ranked reading clues, paired number checks and aligned additions and deletions in the two source versions.
- Added an opt-in physics abstract comparison with aligned word links, current-only and two-draft values. A follow-up with 120 new edits failed to reproduce the archived results. The panel and export show that failure. No main scan thresholds changed.
- Kept the original numerical relationship visible when a second check could not establish that two measurements were comparable. Added a fictional laser example and the missed cases from the intervention study.

- Parse structure and source links before masking. Follow sections, paragraphs, clauses, equations, citations, figures, panels and tables. Fixed the multiline display boundary in the historical B5/E5 cases.
- Inspect scope, unit-compatible quantities, ranges, uncertainty, trend direction, comparisons, reference order and causal language separately from writing signals. Import CSV, TSV or JSON and inspect measured points. PNG/JPEG display is manual.
- Added color, marker, line style, left and right axis metadata, local reversals and source links to the sampled points. [Try a dual-axis example](examples/legend.md) with [its measurements](examples/legend.csv).
- Added a reading map, cross-section paragraph links, a manual reader exercise and a version comparison with moves and candidate split/merge links.

### Integration and reliability

- Added **Paper Lens: Check Current Section** for labelled abstracts, introductions, results and discussion. It checks a single local passage and rejects ranges spanning sections. The ordinary selection command keeps its previous scope.
- Added role shortcuts for unlabelled drafts. Replacing the whole built-in example drops its implicit abstract role. The active scan displays word coverage and moves the legacy rank to its own control. Long documents retain each window’s color even when several windows share one keyboard stop.
- Verified the command’s range finder on 3,040 sections with two reference budgets. Recorded unreadable and missing sections separately. Added an exact check that the shipped contrast coefficients and cutoffs match the measured pair.

- Added **Report → Preview text checklist** and **Save text** in both clients. The CLI option `--text-report` produces the [same short review](examples/review-checklist.txt) from the JSON result. The full report remains available separately.

- Skip duplicate input notifications on a single large insertion while preserving undo, score invalidation and source synchronization. Measure real browser input separately from the engine timing.

- Added **Paper Lens: Check Scientific Evidence**, **Paper Lens: Review Open LaTeX Project** and explicit file selection in the browser. Added local JSON review reports with revision fingerprints and source locations.
- Moved long browser work to a worker, guarded stale results, retained undo and checked editor revisions before applying changes.
- Expanded offline, browser, installed-extension and reproducibility tests. See [the acceptance record](docs/ACCEPTANCE.md) for the verified scope.

## 1.1.0 · Historical baseline

Commit `3289a3db270bd496b6116f05d4285ebc140f1939` provides the historical archive scan, Grammarly report import and optional connector, writing review, style comparison and two delivery formats. Replays keep historical code and inputs separate from the current runtime.
