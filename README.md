# Paper Lens 2.1

**2.1 新增**　[引言检测与跨段核查指南](docs/UPGRADE-2.1.md) · [实测报告和失败记录](research/v21/REPORT.md)。检查整段引言请选 Introduction。新版用逐窗百分位的加权平均补充原有窗口覆盖率。两种读数分别报告。下文的 2.0 实验保留原始版本和口径。

**日常写作**　已安装扩展时，按 `Ctrl+Shift+P` 运行 **Paper Lens: AI Detector**。可直接看[中文指南](docs/USAGE.md)。在浏览器里写作，建议解压轻量包 `paper-lens-desktop-2.1.0.zip`，打开顶层 `Start.html`。已在源码目录时可直接[打开中文入口](docs/Start.html)。单文件编辑器、[两稿与三稿对照](docs/Drafts.html)、同稿对照、检测效果、章节对照页和 VS Code 安装包都可单独使用。完整研究复算请使用 `paper-lens-offline-2.1.0.zip`。

Review English research writing in VS Code or in one offline HTML file. Inspect unusual wording in context, follow an abstract claim to the results and check a figure interpretation against its caption or data. The draft stays editable. You decide whether each finding warrants a change.

The full source archive contains the research data, tests and documentation linked from this file. In the installed VSIX start with the commands below. The small desktop kit opens from `Start.html` and includes the same editor, examples and report viewers. Neither installer includes optional classifier weights.

**[Compare 1.1 with 2.0 on the same papers](docs/DetectorVersions.html)** · [两代检测器实测](docs/DetectorVersions.html)　切换实际提示和相同误报率下的排序，查看摘要、引言与混写。两代原稿误报和改写检出都可能下降。

**中文快速入口**　下载 [HTML](dist/Paper%20Lens.html) 后在本地打开，或在 VS Code 安装 [VSIX](dist/paper-lens-2.1.0.vsix)。用 **Paper Lens: AI Detector** 检查整稿或选区，用 **Paper Lens: Check Current Section** 只检查光标所在小节。粘贴无标题的摘要请选择 **Abstract**。先看高亮覆盖的原文，再用 **Science** 核对论证和证据。短文、轻度润色和读图起草容易漏检。[中文操作图解](docs/USAGE.md) · [逐项验收](docs/ACCEPTANCE.md)

**[VS Code extension](dist/paper-lens-2.1.0.vsix) · [Standalone HTML](dist/Paper%20Lens.html) · [中文使用指南](docs/USAGE.md) · [离线交互对照](docs/Benchmarks.html) · [实测与局限](research/v2/REPORT.md) · [Checksums](dist/SHA256SUMS)**

![Paper Lens locates the first introduction passage above the cutoff. The selected 69 words account for 27 percent of the comparable prose.](docs/images/review-passages.png)

**Read the example above.** Load [coincidence.md](examples/coincidence.md), choose **General** and the **5% budget**, then expand **Review 1 flagged passage**. The first window covers 69 of 256 compared words. The resulting 27% measures coverage. The archive rank of 67.4 describes the text relative to a reference. Neither number estimates a fraction of machine authorship. The default Physics setting uses a different reference.

**Why a flag can change after one word.** Open [the 90-word example](examples/selection-c.md) with the default Physics 5% setting. In **Same text, different flag**, Body contrast reads 0.3627 against 0.2848 with the active reference. On the same text the shorter reference gives 0.3140 against 0.7266. Only the active row affects coverage. Use [both drafts](docs/DRAFTS.md) to check which words the two windows share. See [75,272 selections from public papers](research/v2/SELECTIONS.md) for results when a comparison changes or a single window splits.

## Open a manuscript

| Route | First step |
| --- | --- |
| Browser | Save **Paper Lens.html** locally and open it in a modern desktop browser. Use the filename menu to open a UTF-8 file. Choose **Download a copy** before closing. |
| VS Code desktop 1.100+ | Choose **Extensions → … → Install from VSIX…**. Open a manuscript and run **Paper Lens: AI Detector**. An empty selection loads the file. Otherwise only your selection is reviewed. |
| A section in VS Code | Place the cursor in a labelled abstract, introduction, results or discussion section. Run **Paper Lens: Check Current Section**. It opens just that section body with its role selected. Run the whole file to follow evidence across sections. |
| Compare an earlier draft | In **Paper Lens: Compare Two or Three Drafts**, choose **两稿变化**. Put the earlier draft in A and your current text in C. Inspect two independent window readings for the same words. [Walkthrough and limits](docs/DRAFTS.md) |
| Merge two versions | Run **Paper Lens: Compare Two or Three Drafts** or open [Drafts.html](docs/Drafts.html). Place two reference versions in A and B and the current text in C. Click a word to compare phrases, inspect changed signs and check C against the current AI window. [中文示例](docs/DRAFTS.md) |
| Multi-file LaTeX | Open the main file and the parts in VS Code. Activate the main file and run **Paper Lens: Review Open LaTeX Project**. In the browser choose **Open LaTeX files…** and select all the files together. |
| Command line | With Node 22+ in the source directory, run `node scripts/analyze.cjs examples/manuscript.md --data examples/figure.csv --output example-review.json`. Choose a new output filename each time. |
| Reading checklist | Open **Report → Preview text checklist** to review marked windows, evidence, reading prompts and changes. **Save text** writes a [short private checklist](examples/review-checklist.txt). Use **Save JSON** for complete measurements. The command-line option is `--text-report` with a new `.txt` output path. |

The quick scan, scientific checks and report import work without an account, network, Python, server or additional model download. The installed extension and HTML use the same analysis code. Reports can contain sensitive excerpts and data labels. See [privacy](docs/PRIVACY.md).

**[Compare the experiments offline](docs/Benchmarks.html).** Open the saved page to switch between 16 archival comparisons and five stress tests with newly drafted text. Check the alerts on original manuscripts alongside detections. Select a method to inspect the difference at a common false-positive rate where available. Export the selected group as CSV. No manuscript is needed.

**[Compare two reports on your own draft](docs/Compare.html).** Keep the original text, section and format unchanged. Choose **Report → Save JSON** once per setting. Open the two reports side by side to see each cutoff, source location and decision. The example uses a 69-word introduction passage with the same score under two different references. For an installed local classifier, the optional CLI flag `--check-batches` adds a separate single-window run while keeping the original report. [中文步骤](docs/USAGE.md#same-draft) · [Observed changes in identical text](research/v2/BATCH.md).

**[Why did unchanged wording get highlighted?](docs/Drafts.html)** Select **两稿变化**. In the fictional introduction, adding *background* before *noise* takes the text from 89 to 90 words. The quick scan switches comparison groups. Holding the reference fixed gives the same decision for both versions. [See all four readings](docs/DRAFTS.md). A changed highlighter cannot tell you which word came from AI.

**Can the same words point to a different experiment?** A dotted underline asks you to check the full word or another occurrence of a six-word phrase. For example, `sub-milliwatt` and `sub-microwatt` start alike. In [208 real draft pairs](research/v2/NATURAL.md), five words matched the wrong passage among positions with a known counterpart. The [additional cues](research/v2/AMBIGUITY.md) covered all five and many correct matches. The highlights and scores stay unchanged.

**[Check a merged paragraph](docs/Drafts.html).** In the example the words match, but `< 0.50` has become `> 0.50`. The color behind the text records a match with an earlier version. A separate underline marks the current draft's scoring window. C can use a saved report from either local classifier. The two reference versions never enter its score. [Test with 3,607 sets of drafts](research/v2/MIX-LOCATION.md).

**[Review the opening or the whole section?](docs/Sections.html)** For 146 paired quantum introductions, Desklib in Physics mode flagged 3 originals and 96 revised versions at the first window. Checking every window gave 8 and 117. The original introductions tended to be longer. In a separate trial using fresh drafts from research notes, both local classifiers missed 38 of 40 introductions. [Compare joint decisions](research/v2/SECOND-READ.md) and the [app measurements](research/v2/REPORT.md).

**Two 5% checks can flag more originals than expected.** On those same 146 quantum introductions, either local classifier at 5% flagged 13 originals and 106 rewrites. [Sharing one budget](research/v2/SHARED-BUDGET.md) reduced those counts to 7 and 82. The comparison page keeps the two reports separate.

For an eligible introduction expand **How many alerts are unusual?**. The mean window percentile weights each window by its comparable words. [Existing cutoffs](research/v2/WHOLE-FIXED.md) and [comparisons at a common false-positive rate](research/v2/WHOLE-ORDER.md) show why a high relative rank alone does not establish the origin of the writing.

**[Same inputs in 1.1 and 2.0](research/v2/VERSION-SECTIONS.md).** Across 2,550 introduction pairs, the quick continuous score identified 38.9% of rewrites against 21.1% for the older continuous index at the same observed 5% original alert rate. Both figures come from retrospective interpolation. Among the 723 pairs with the same number of windows in both versions the difference was inconclusive. On a [separate mixed-writing task](research/v2/INTRO-TRANSFER.md), replacing flagged coverage with a fixed mean cutoff raised original alerts and missed more mixed drafts. The mean remains descriptive.

## Try a paper in two minutes

1. In the browser, choose **Try a paper with a figure** from the filename menu. In VS Code, open [the example](examples/manuscript.md) and run **Paper Lens: Check Scientific Evidence**. All measurements are fictional.
2. In **Science → Evidence**, find the claim that all four errors are below 3%. Follow the link to the reported values. The fourth is 3.6%. Check the denominator and the scope before revising.
3. Follow “rises” to panel 2(a). The caption goes from 0.81 to 0.43. Use **Figure data → Example → Check data** to inspect the [three points](examples/figure.csv) and errors. Change the wording and use Undo. An image attachment is for your own visual check.
4. In **Logic**, check which ambiguity the introduction promises to resolve. In **Outline**, follow a paragraph to other sections or try **Reader check**. Use **Versions** with an earlier draft to find changes in numbers, qualifications and sentence structure.
5. Open **AI Detector → Inspect windows → Sentence & wording**. Each row gives the raw score with one sentence left out. Select a row to jump to its words. Expand a sentence to inspect a clause or word. Selecting the first question in the example moves the raw rank from 26.398 to 12.747. A score shift can result from the shorter input. Keep the question if it helps your reader.

[View the sentence comparison](docs/images/sentence-effects.png) · [Follow the figure evidence](docs/images/science.png) · [Save a private review](docs/PRIVACY.md)

To measure the same effect using Desklib or Lukkinen, choose **Local detector → Compare sentence changes** before the next run. This optional check re-scores shortened windows on your device. The original inputs are processed as their own batch. [Setup and an actual result](docs/USAGE.md#local-sentences) · [Mixed abstracts](research/v2/SENTENCE-LOCATION.md) · [Short abstracts](research/v2/SHORT-ABSTRACTS.md).

[Compare the revised paper](examples/manuscript-revised.md) with the original using the same three points. Both drafts have zero highlighted words. Only the first contradicts the measured direction and the count. The revision still lacks a series for panel 2(b). The [walkthrough](docs/WALKTHROUGH.md) and [second checklist](examples/revised-checklist.txt) show where to look.

## Choose a comparison

| Writing task | What to open | Main limitation |
| --- | --- | --- |
| Quantum physics abstract | Select **Physics** and **Abstract field comparison → Quantum physics**, or run `--subject quantum`. [Field test](research/v2/FIELDS.md) | An additional comparison of wording and archive rank for one 80–360 word abstract. More output can include more false alerts. |
| Abstract or opening written from notes | Use **Compare with drafts from notes** on [the example](examples/note-drafts.md). | [Same-session stress test](research/v2/NOTES-TRANSFER.md) for 120–260 word abstracts. It flagged 23/34 rewrites, 2/34 light edits and 3/34 natural revisions. No figure threshold. |
| Whole paragraph | In **Local detector**, select Desklib and **Compare whole paragraphs**. [Paragraph test](research/v2/PARAGRAPHS.md) | Compares 90–360 word paragraphs with their highest window. Much of the gain came from changing the cutoff. |
| One paragraph drafted inside a longer paper | **Compare three paragraphs · CS papers** or `--three 2` on [long-form.md](examples/long-form.md). [Three-paragraph test](research/v2/TRIPLES.md) | The benchmark is computer science. It missed 211 of 348 inserted drafts. A single group is the unit of comparison. |
| What does the figure support? | **Science → Evidence → Read figure interpretations**. Jump to the claim, the stated panel, a caption, or supplied points. [Figure reading](research/v2/FIGURE-READING.md) | Only text and explicit data are checked. For an image description alone select **Standalone figure summary** for raw scores. |
| What changed in a rewrite? | **Science → Versions** with the prior text. Expand **both drafts**. [Alignment test](research/v2/INTENT.md) | Word changes have two source locations. Alignment can fail. Revision history alone cannot identify the editor. |
| What job does each abstract sentence do? | **Science → Outline → Abstract → Sentence roles**. Select a sentence and inspect the alternative. | [Measured transfer](research/v2/SENTENCE-ROLES.md) to physics was limited. Check methods and findings together. |
| Did the claim get stronger? | Open [the later draft](examples/strength-after.md), load [the earlier version](examples/strength-before.md), then expand **Check claim strength**. | Just 12 of 46 prompts matched the [developer’s marked issue and location](research/v2/CLAIM-STRENGTH.md). Verify the paired sentences. |
| Two physics abstracts | Open the [revision](examples/physics-revised.md) and load the [earlier draft](examples/physics-initial.md) in **Science → Versions**. **Compare historical wording** links individual words to each version. | [The transfer test failed](research/v2/QUANTUM-REVISIONS.md). |

For numerical mismatches, try [the laser example](examples/observation.md). Follow **Compare context** to “modified”. Verify whether both sentences describe the same device. [The observation check](research/v2/OBSERVATIONS.md) set aside 23 of 39 unconfirmed alerts and lost 4 previously detected single-number changes in a separate simulation.

**A high historical detection rate can be misleading.** The paired vocabulary identified 584 of 598 [archived polishes](research/v2/TIMELINE.md). In [a new quantum physics test](research/v2/QUANTUM-REVISIONS.md), it flagged 8 of 58 natural revisions, 3 of 58 light AI edits and 3 of 58 AI rewrites. All new edits came from the same developer session. This comparison stays off by default.

## Working through a revision

- **What changed around a flag?** Load [the current version](examples/coincidence.md) with General 5%. In **Science → Versions**, compare [the earlier version](examples/coincidence-before.md). The first sentence changed. Three unchanged sentences now share its flagged window. Select **Earlier** and **Now** to check each source. [Stability study](research/v2/STABILITY.md).
- **Which panel is the author describing?** In [the figure example](examples/panels.md), open **Science → Evidence → Find a figure or panel**. Select 2(b), then follow its caption and the sentence that supplied the figure number. Read neighboring sentences before interpreting them. [Panel checks](research/v2/PANEL-INDEX.md).
- **Does markup change the score?** Open [the short LaTeX example](examples/spacing.tex). Check the original citation, emphasis and inline units alongside the scored words. [Typesetting test](research/v2/TYPESETTING.md).

## Interpret the detector

**Choose the section before reading a score.** A pasted abstract without its heading can be split into ordinary body windows. In 994 matched pairs of previously archived abstracts, switching from an unlabelled paste to **Abstract** changed alerts on generated texts from 280 to 509 and alerts on reference texts from 22 to 9. Among 60 new abstracts drafted in the development session, the same switch changed one alert to none. These results depend on the source and task. See [the paired tests](research/v2/REPORT.md) in sections 43 and 44.

**Flag coverage** uses words in windows above the current cutoff divided by all words with a comparison. One window can cover an entire abstract. **Analyzed** also includes scored words without a suitable reference. If no words have a reference, coverage displays a dash. The archive rank near the legacy highlighter is a separate measurement.

A high score warrants reading the passage. A low score can miss an extensive rewrite. No output establishes authorship. **5% budget** is a calibration target on reference originals for an individual comparison. It does not tell you the probability that a particular sentence is AI-written. Repeated checks raise the chance of a false alarm somewhere in a paper.

| View | Question it can help answer |
| --- | --- |
| Research scan | How does this passage compare with similar archived writing? The quick scan uses different statistics for abstracts and body text. **Physics** adds role-specific cutoffs where supported. The optional phrasing settings expose signed word contributions. |
| Local detector | What does a separate, installed score-only text classifier report? [Setup and offline exchange](docs/USAGE.md#local). Desklib and Lukkinen have different strengths and failures. Scores are kept separate. |
| Archive highlights and Model | What would the legacy RAID-based scan flag? The older Model view is restricted to abstracts. |
| Grammarly import | Which visible excerpts in an existing report can be located unambiguously? Try [the abstract](examples/abstract.txt) and [the simulated 34% report](examples/report.txt) via **Import report → Use report**. Expect three matched excerpts. |
| Science, Review and Style | Do the premises, comparisons and evidence hold? Where could a reader get lost? These checks do not change detector scores. |

On 1,200 screened mixed articles from DAGPap24, the experimental **Contrast + phrasing** option improved token F1 from **0.117 to 0.388** on the specified task. It still missed roughly two thirds of edited tokens. On 668 earlier quantum-topic introduction openings the same option increased alerts from **44 to 55**. Keep the default if false alarms are costly. See [measurements, denominators and uncertainty](research/v2/REPORT.md) and [detailed tables](research/v2/TABLES.md).

**Revision wording · 120 words** is a separate experiment for exact-length body windows. Try [this short figure discussion](examples/revision-wording.md) with [the measurements](examples/legend.csv). On held-out LaTeX prose at the same 5% calibration target, revision wording detected 1,813 of 4,215 generated passages, compared with 939 for Contrast + phrasing. Original alerts rose from 160 to 202. On a different set of 281 expert figure interpretations it flagged 57 originals. Other lengths keep Body contrast. For PDF extracts and proofs, select **PDF extract or proof** to withhold prose thresholds while keeping the scientific checks available.

**How much can a scan miss?** In a separate [40-paper study](research/v2/MATCHED-SOURCES.md), the development session drafted new text from notes and figures before seeing the corresponding paragraphs. At the Physics 5% setting all four methods missed the same 38 of 40 introduction openings, 31 of 40 complete abstracts and 28 of 40 figure interpretations. For comparable passages, open **Drafts from research notes** to see both the misses and the historical alerts. A low score cannot establish human authorship.

For a narrower location, enable **Show 30-word targets** or add `--targets` to the CLI. The independent offline view requires five complete 120-word body windows. On a separate set of 812 mixed papers, F1 increased from 0.403 to 0.437, while precision fell from 0.544 to 0.534. In 464 historical quantum-topic controls, 19 had a flag at one sampled location and 254 had at least one across the paper. [Try a synthetic draft](examples/long-form.md) that this view missed completely at the 5% setting.

**Open Grammarly** opens a website without transferring your draft. The optional VS Code connector sends the panel text only after confirmation. No successful live connector validation is claimed. Paper Lens is independent of Grammarly and RAID and does not reproduce Grammarly’s proprietary detector.

## Maintain and verify

[Build and test](docs/DEVELOPMENT.md) · [Acceptance matrix](docs/ACCEPTANCE.md) · [Low false-positive comparisons](research/v2/CALIBRATION.md) · [Methods](research/METHOD.md) · [Reproduce evaluations](research/v2/REPRODUCE.md) · [Reader study](docs/READERS.md) · [Change log](CHANGELOG.md) · [Third-party notices](vendor/NOTICES.md) · [Study attribution](vendor/STUDIES.md)

The offline source bundle `dist/paper-lens-offline-2.1.0.zip` includes tests and derived evaluation records. Verify the archive against its adjacent `.sha256` file before extraction. Third-party classifier weights, original research datasets, private drafts and credentials are excluded. Review each upstream licence before installing or redistributing optional components.

The VSIX contains the software, examples and user documentation. Links to research code and data ledgers in the reports use the directory layout of the complete source bundle. Extract that bundle before running the studies or following their file links. [Development session record](docs/EXECUTION.md).
