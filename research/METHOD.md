# What Paper Lens measures

## 2.0 research scan

[Measured performance and limitations](v2/REPORT.md) · [Calibration and low false-positive rates](v2/CALIBRATION.md) · [Tables](v2/TABLES.md) · [Prospective choices](v2/PROTOCOL.md) · [Reproduction](v2/REPRODUCE.md)

Paper Lens reports resemblance to particular comparison sets. Its input is final English prose, except in the explicitly paired Versions tool. There is no general identification rule for a particular writer or generator. A writer can reuse a familiar template, a machine can preserve unusual local details, and a short edit can be invisible at paragraph scale. The panel keeps authorship signals, scientific evidence and editorial suggestions separate.

### Units and source links

The parser first indexes the source, including sections, figures, captions, panel labels, equations, references and citations. Code, comments, common math environments and markup are then masked for prose analysis. Sentence and clause records keep half-open UTF-16 positions in the normalized source. Display and inline math retain separate locations. LaTeX is parsed conservatively without executing macros. Project assembly uses a list of explicitly supplied documents. Each span can be mapped back to one or more source ranges.

A narrow [journal reference rule](../lib/journal.js) rejoins fragments within one paragraph when a chain of familiar journal abbreviations leads into volume and page or year information. `inputs.typesetting.journalStops` lists the zero-based UTF-16 positions of rejoined periods when present. The wording and token locations stay intact. A coincidental match can join separate sentences. An unknown journal or a date can still split a sentence. [Boundary checks](../test/journal.test.js) include both cases.

Within each section, contiguous paragraphs of the same role form a segment. Captions are separate. A segment under 30 prose tokens is skipped. One complete abstract of 80–360 tokens has its own reference. A longer abstract is split without assigning it a body threshold. Other segments use disjoint 120-token blocks with a balanced tail. A 45–89-token body window is compared with a 60-token reference and a 90–149-token window with a 120-token reference. The report marks nonmatching lengths. A minimum ratio of ASCII letters to all letters is a coarse eligibility screen, not a language identification model. Captions can receive descriptive raw scores, with no calibrated alert.

Each eligible primary word contributes at most once. The reported continuous archive rank weights each contributing window rank by its prose count. An alternative score never changes its meaning. Coverage divides the number of words in windows strictly above their operating point by the number in comparable windows. The share assessed uses all recognized prose as its denominator. A skipped comparison has no truth value. A sentence that crosses two windows may be linked to both.

### Section roles and the denominator

A document with no recognized heading starts as body text. An explicit profile sets the initial role. Headings inside the text still take precedence. The VS Code section command isolates one nonempty unit of the parsed document and reparses it before transfer. Paragraph types, sentence boundaries, word offsets and section identity must agree. It retains the editor’s original UTF-16 offsets for applying edits and normalizes line endings for the review panel. The section view has no knowledge of supporting evidence in other sections.

In the research panel, **Analyzed** divides eligible, untruncated words by all prose words. **Flag coverage** divides words in windows strictly above their cutoff by words with a comparison. **Above cutoff** counts windows, regardless of length. A zero numerator is meaningful only when the denominator is positive. The document strip follows source order and shows windows with missing comparisons as stripes. Long drafts group keyboard stops while keeping separate marks for each window. A single alert on one short abstract can produce 100% coverage.

The [input comparison](v2/REPORT.md) in sections 43 and 44 uses the same draft characters with different section contexts. It tests text extraction and reference selection. Earlier experiments using prepared abstract fields answer a different question. Section 45 records the observed precision sensitivity of refitting the body contrast.

### Local signals

1. **Archive rank.** The legacy passage model below assigns a rank to each local passage. The continuous statistic is the word-weighted average before converting those passages into alert levels. Coarse coverage creates many ties. For example, if the high quantile of historical coverage is already 100%, a strict comparison can never fire.
2. **Body contrast.** On a separate development pool, form a feature vector for each 60- or 120-token extract. It includes the archived features, function-word rates, word lengths, short recurring patterns and syntactic proxies in `lib/contrast.js`. Give the reference source total weight 0.5 and each generated archive 0.25. Center and scale each column by its weighted mean and standard deviation with a floor of 0.000001. Clip standardized entries to ±4. With rows Z, diagonal weights W and difference d between weighted class means, the fixed vector solves `(ZᵀWZ + 0.35I)w = d`. The raw statistic is the dot product of a standardized row with w. Its signed terms explain which features moved that statistic.
3. **Optional phrasing.** Keep ordinary lowercase words and neighboring pairs, with casing and token filters in `lib/phrasing.js`. A term counts once per window. Sum signed weights, give pairs half weight and divide by the square root of the token count. Abstract weights use paired additions and removals across two archived edit streams with consistent directions. Body weights compare matched original and transformed 120-word windows within other papers, fitted separately for paraphrase and summary. A weighted contrast can also capture topics, formatting or role differences. An individual word is never evidence of a particular author.
4. **Optional combinations.** For abstracts average the standardized rank and standardized paired wording score. For body text combine half the standardized body contrast with one quarter each of the paraphrase and summary statistics. Centering, scaling and thresholds are frozen. Each combination was tested on separate records and remains opt-in. These scores are separate from the external classifiers.
5. **Omission tests.** On a quick-scan window, delete a specified span in a temporary copy and remeasure the statistic where meaningful. A delta is conditional on neighboring words, length and segmentation. It does not imply a causal contribution. Displaying term weights or sentence influence never edits the manuscript.
6. **Revision wording.** For an exact 120-token body window only, `cross` uses half the standardized abstract edit statistic and one quarter each of the standardized body paraphrase and summary statistics. Each input is centered and scaled with a frozen 1,000-original reference. Signed term contributions and a constant from the centering recover the raw score before display rounding. No term weight was learned from SnapJudge. A preregistered test admitted this setting for 120 tokens only. Other lengths retain Body contrast. This option has no calibrated whole-paper threshold. See [the decision criteria](v2/PROTOCOL.md) and [the positive results and regressions](v2/REPORT.md).

The research scan excludes marked proof text from prose threshold comparisons. A user can also request raw scores only for the document, for instance when reviewing text extracted from a PDF. In that mode the scan omits comparisons, target and context alerts, and legacy archive highlights. An explicitly marked proof suppresses the legacy highlighter throughout that document because legacy chunks can cross sections. Review and scientific checks are unchanged. No automatic PDF recognition or OCR is involved.

### Optional score-only software

The [Desklib academic detector](https://huggingface.co/desklib/ai-text-detector-academic-v1.01) and the [Lukkinen detector](https://huggingface.co/Lukkinen/ai-text-detector) are independent, optional text classifiers. The pinned revisions, downloaded file sizes and hashes are in `scripts/classifiers.json`. Neither acts as an agent. Loading is local, with explicit DeBERTa architecture, strict tensor keys, safe tensor files and no remote code execution. Each member computes a masked mean of the final hidden states and a linear scalar logit. The Desklib channel uses its logit. For Lukkinen, the score is the largest member logit minus that member's listed operating point. Three member values are retained. Neither signal is averaged with the portable statistic.

The local worker sorts lengths inside a batch, checks for clipping beyond 512 tokenizer entries and uses float32 accumulation after the encoder. GPU encoder evaluation uses half precision, CPU evaluation uses single precision. Tiny score differences can flip decisions near a boundary. Truncated entries are not assigned a calibrated alert. Input hashes, channel identities, revision, array lengths and the reconstructed maximum are checked before use. Imported score files are unverified with respect to their creator. No detector is silently substituted for an unavailable engine.

The additional [ConPara comparison](v2/REPORT.md) runs only in the separate research scripts. It checks the pinned archive and disassembles a known tensor manifest as data. It copies dimension-checked float blocks into an explicit DeBERTa encoder and a two-layer classification head. It uses the initial hidden position and subtracts the human-class logit from the generation-class logit. A separate run preserves characters apart from whitespace. The public normalization includes Greek letters. No normalized text passes to the quantities or evidence checks. The tokenizer and operating point matter even for the same classifier. See [the original component](https://github.com/SES-Lab-OTH/deberta-conpara/tree/b6388ca8b95b75c057f5e6dfa3ee5b7c3f92eced) and [tokenization QA](v2/results/conpara-tokens.json).

### Statistical references

For a budget a, sort the calibration originals in descending score order. Compare strictly above the value at zero-based index floor(a × n). Ties reduce the achieved calibration rate. A percentile is an approximate empirical position on a 100-step grid. Physics uses the higher of the base cutoff and a supported role-specific cutoff. If the position in the paper or the genre changes, the empirical operating point can drift. One-percent comparisons based on a small reference can be unstable.

**2022 check.** This comparison appears only for a primary Physics alert of the measured role and reference length. Let k be the largest nonnegative integer with `Pr[Binomial(n,a) ≤ k] ≤ 0.05`. The additional cutoff is the higher of the primary cutoff and descending score k from a separate early reference. This is a one-sided nonparametric tolerance construction under exchangeability of independent draws from an unchanged negative population. For continuous scores the calibration coverage follows from counting draws above the population quantile. Strict thresholds are conservative with ties. The calculation is per setting, with no simultaneous guarantee. Newer papers are a transfer test. Separate counts show how many known edited examples drop out. Neither the primary alert nor the document totals change. See the [nonparametric tolerance interval method](https://support.minitab.com/en-us/minitab/help-and-how-to/quality-and-process-improvement/quality-tools/how-to/tolerance-intervals-nonnormal-distribution/methods-and-formulas/tolerance-intervals/).

**Drafts from research notes.** A separate study froze 120 new drafts before comparison with the target passages in 40 [public papers](v2/MATCHED-SOURCES.md). The interface reports raw counts under the active Physics cutoff for a complete eligible abstract or an exact 120-word introduction opening or numbered figure passage. Shared methods can miss the very same new drafts. The study is small, has a single drafting source, and uses publication dates for the original controls. It does not set any detection threshold. See the [detailed study](v2/TABLES.md) for excluded pairs and confidence intervals.

**Three different uses of context.** For eligible abstracts, the optional context analysis advances a 60-token window by 20 and also takes the last full window. The maximum over the abstract has its own threshold. A target word belongs to the nearest window center, ties to the left. Overlap never increases the primary denominator. The separate Desklib body analysis requires five valid 90–149-token windows and averages each focal logit with immediately adjacent ones of the same role and section, with relative weights 2 for the center and 1 for each available neighbor. It uses its own mixed-article calibration. A document-level check separately asks how much of the *compared* text is above the primary cutoff. The per-paper statistic is calibrated on whole eligible groups. Inspecting the highest score anywhere in a paper is a different question.

**Optional 30-word positioning.** For `--targets` the portable contrast plus phrasing statistic examines exact 120-word body windows. At least five such windows are required in the article. Contiguous windows of the same section and type permit three more full contexts at each seam, shifted by 30, 60 or 90 words. Within a context, give the four consecutive target intervals weights 1, 3, 3 and 1. Each target receives the weighted mean over available contexts containing it. Divide by their actual weight sum even at an edge. A context may span sentences or paragraphs. Each target contributes exactly 30 words once. The source interval can also include punctuation or hidden math between its first and last tokens.

The optional view uses its own cutoffs on 754 independent DAGPap24 calibration originals. A separate 120-word comparator is measured at the same calibration budget. Both comparisons ignore the primary scan's role setting and selected detector. Target values never enter the main summary. Scores within 0.1 of the threshold have a sensitivity notice. This is a display heuristic. An isolated alert within a long article is common even on historical originals.

In JSON, `research.targets.targets[i].contexts` holds pairs of zero-based indices into `research.targets.contexts` and weights. The arrays contain raw values and original positions, excluding context text. `evaluated` counts computations after cache reuse in this scan. `elapsed` is the elapsed time for this extra pass in milliseconds. `body` counts eligible body words in the comparison length range. `total` counts those covered by the exact 120-word windows. A short document reports no comparison. The pinned settings are in [quarter-reference.json](../lib/quarter-reference.json).

### Evidence, logical flow and revision history

Deterministic rules identify candidate scientific roles, conditions, measurements, units, uncertainty, comparisons and references. They test only locally recoverable relationships. A possible conflict can arise from a mismatched scope, endpoint, unit, population or comparator. Supported means local compatibility on the stated test. Insufficient means that a needed relation or comparison could not be established. Quantitative consistency cannot validate a causal explanation. The app can compare a caption, a simple table or a structured series with nearby prose. An attached image is displayed only for human inspection. External citations are not fact-checked.

For a stated maximum or minimum the comparison uses at least three observations from one series, optionally between two observed endpoints. Every competing value must be strictly separated from the leading value under the reported bounds. The position and height are checked independently. The two links on a misplaced peak lead to the claimed observation and the measured extremum. Ties, overlapping intervals, qualifiers such as a fitted or local peak, and requests for interpolation return an unresolved comparison. The discrete check cannot establish a continuous optimum or statistical significance.

The reading map uses multiple possible rhetorical roles. Related paragraphs are ranked by explicit references and distinctive shared tokens and pairs. A strong lexical match is a retrieval cue. Out-of-context reference removal is evaluated separately. Reader prompts are not an automated comprehension test. Versions links sentences across copies, identifies moves and qualifications and suggests splits or merges. The comparison requires the previous text and cannot determine who made an edit.

### Additional comparisons in 2.0

Each view below has a separate unit of analysis. None changes overall coverage or converts a rank into a probability of authorship.

| Question | Statistic | Validity check |
| --- | --- | --- |
| Which physics reference should I use? | For a single eligible abstract, compare the combined score with two fixed empirical cutoffs. The subject is chosen by the user. | [GPABench2](v2/FIELDS.md) compares first drafts, completions and polishing with separate early and later cohorts. More sensitivity also increased historical alerts. |
| Does this resemble a draft from the same note-writing experiment? | A weighted sum of centered frequencies of function words and adjacent grammatical categories. Terms with unstable effects receive less weight. | [Follow-up](v2/FOLLOWUP.md) used new papers but the same writing session. The figure arm failed its historical alarm limit. |
| Does one short window represent the whole paragraph? | Desklib margin for all eligible prose versus the largest constituent margin. Each has its own paragraph-level cutoff. | [Paragraph study](v2/PARAGRAPHS.md) includes the separate effects of changing the threshold and the input length. Both cutoffs can be exceeded. Neither is a vote for the other. |
| Can a newly drafted paragraph be found between two unchanged paragraphs? | For each distinct retained word or pair, present value equals ten divided by the square root of the larger of 25 and the eligible word count. Absent value is zero. Center, standardize, clip to ±4 and multiply by the paired weight. Sum the terms. | [Three-paragraph study](v2/TRIPLES.md) compares the maximum to 504 original group maxima. The selected method uses zero subtraction of neighbors. It passed the computer science criterion only. |

For three paragraphs, the explanation displays the largest signed changes between activating a term at a fixed length and leaving it absent. It retains both source-word locations when the words are separated by protected markup. A real deletion can change word count, adjacent pairs and normalization. The test data excluded classifier truncations so all methods shared inputs. This optional portable view does not install or run a tokenizer from either classifier.

### Additional evidence checks

An explicit number and a compatible unit are only the beginning of an evidence check. The [observation study](v2/OBSERVATIONS.md) reexamined candidate disagreements after the numerical relation was found. The UI records the original trigger when sample identity, an adjacent measurement, an inequality or a qualifier made the assignment ambiguous. Both source positions remain available. The check can only move a conflict candidate to insufficient information. It cannot turn a mismatch into support. Confirmed natural contradictions were absent from that held-out group, so sensitivity to them could not be estimated.

[Figure interpretation](v2/FIGURE-READING.md) distinguishes a reference to a panel from a nearby sentence about a measurement, direction, fitted quantity or interpretation. It is a reading aid. A caption and a structured data series can support different checks. Neither confirms the pixels of an attached image. Standalone figure summaries have no matched threshold.

For a prior revision, [two-sided word alignment](v2/INTENT.md) records separate old and new ranges. A deletion has no new location. An inserted word has no old location. The proposed revision-importance ordering lost to word count on the held-out set and was not deployed. [Brief edits](v2/LOCAL-EDITS.md) and [participant-edited drafts](v2/PARTICIPANTS.md) also illustrate why a low score after revision cannot identify the editor.

### Matching words from two reference drafts

[Draft comparison](../docs/DRAFTS.md) treats A and B as references and C as the current text. It uses the journal parser's case-sensitive prose tokens. For a fixed length of 6, 10 or 18 words it enumerates runs within each paragraph. A word in C is marked for A if any run covering that word occurs in A. B is checked independently. The two flags produce four exhaustive classes, so repeated matches do not increase the count. A shared word can belong to distinct matching runs on the two sides. A short paragraph without a full run contributes to the unmatched count. On selection the page shows a run centered as closely as possible on the word, all available occurrence locations for that run and differences between the original source gaps. The search skips formulas and punctuation as tokens. A changed sign between identical words can change the claim.

The main AI windows of C are computed independently or read from a matching report and checked against the current layout and cutoffs. Every comparable word can contribute to only one primary window. References are never passed to that scoring function. [The evaluation](v2/MIX-LOCATION.md) quantifies how well C's flagged windows locate runs specific to a supplied rewrite. It does not assign authorship labels to words. The earlier [transfer](v2/INTRO-TRANSFER.md) and [version comparison](v2/VERSION-SECTIONS.md) separately test the cost of using a whole-section threshold before inspecting individual windows.

### How to interpret the first highlight

We tested the ranking of a first overlapping window separately from the decision to flag a passage. In the [JMLR excerpt test](v2/FIRST-VISIT.md), the best candidate at development time found an edited region in 74 of 75 excerpts. The matched detector found 71. The interval for the difference reached zero. Applying a decision line for short excerpts to whole physics articles raised far more alarms. That rule stays out of the product.

[TeX formatting](v2/TYPESETTING.md) can change what reaches a detector. Paper Lens keeps original UTF-16 ranges while it discards supported color names and commands and rejoins punctuation. A new word can shift a window even when a later sentence survives unchanged. With a prior draft, [the stability view](v2/STABILITY.md) aligns exact sentences and shows how many of their comparable words moved across a decision line. It skips comparisons that lack a score on either side.

The [panel index](v2/PANEL-INDEX.md) takes an explicit panel letter or range seriously. If a letter borrows a nearby figure number, the link says so. Extending links to ordinary nearby sentences connected too many unrelated statements in physics. Similarly, a new [Introduction ranking](v2/INTRODUCTIONS.md) for topic and prior work lost on the external test, so the earlier reader order remains. Both tasks use evidence separate from the AI score.

For [mixed abstracts](v2/SENTENCE-LOCATION.md), a high score for the paragraph does not say which sentence changed. The optional quick inspection simulates removing each eligible complete sentence while keeping the rest of the window fixed. It reports the remaining raw score minus the original score. A negative change means the score went down. The contrast includes any effect of shortening, new adjacency and punctuation. This is a sensitivity check. Restricting analysis to known mixed abstracts greatly overstates its usefulness on unscreened manuscripts. Independent detector scores are never inferred from this calculation.

[Complete abstracts with 30–79 words](v2/SHORT-ABSTRACTS.md) have too little validation for a new default. The paired polishing results exclude most originals because the revisions exceeded the length limit. Checking all eligible physics originals also exposed an increase in alarms beyond the planned allowance. This study does not establish a cutoff for short passages, single sentences or captions.

## Retained 1.1 report, connector and archive methods

The remainder documents the pre-existing behavior, datasets and terminology. In 2.0 these results remain separate from the Research scan.

**Web report.** Paper Lens displays the percentage and counts you import. Windows OCR uses the local recognition engine on user-supplied pixels. When it finds the percentage label it reads the panel and the small summary type again at larger scales. It prefers a reading whose counts sum to the total, asks for corrections if the counts conflict and allows review before import. The image cannot supply missing cards. The matcher searches for unique continuous runs of ASCII letters and digits, ignoring punctuation, spaces and case. It also accommodates a common OCR error in TeX exponents. A preview needs 20 characters after normalization, or a unique run of at least 22 for a partial match. Only matched portions are marked. A match cannot verify the revision, formula or meaning. The import never fits a model.

**Optional direct check.** The desktop extension calls the [documented Grammarly MCP tool](https://developer.grammarly.com/grammarly-mcp-server.html) after opt-in. It sends the panel source as shown, with normalized line endings. For multiple parts the combined score is the mean of the returned scores weighted by input UTF-16 length. This arithmetic does not account for lost context across boundaries. The connector uses half-open UTF-16 ranges and rejects overlapping, out-of-bounds or split-surrogate offsets. This interpretation has been tested with simulated responses. The account used for the web test could not authorize MCP, so live connector responses remain unverified.

**Local scan.** The following two statistical models operate entirely on device. They use the same public reference but different units of analysis. Neither uses data from your imported reports or the connector.

## Experimental passage model

For a local full-file scan, [passages.js](../lib/passages.js) uses dynamic programming to partition the unmasked prose tokens. The cost favors sentence boundaries and a length of 56 tokens, with a hard range of 30–89. Each token belongs to exactly one passage when there are at least 30. Line wrapping carries no direct weight. The parser masks common markup and equations first. Some passages can cross paragraphs or sections. The score is 100 times the number of tokens in flagged passages divided by the number of prose tokens. It is a measure of coverage by this model's flags.

Training uses the abstract population described below and removes repeated normalized excerpts. **There are no passage-level target labels.** Each excerpt inherits its parent abstract’s archived cutoff decision. The 54 measures comprise the 48 original features plus introductory phrases, broad claims, result summaries, direct statements, process verbs and repeated sentence starts. Fitting and group allocation follow the same protocol as the abstract model. All excerpts from one parent share a fold.

The pooled five-fold ranking AUC was 0.83139 against the inherited decisions. The cutoffs for weak, moderate and strong were set at the 70th, 80th and 90th percentiles of held-out ranks from the lower parent group, corresponding to 46.876, 56.966 and 66.120. These internal thresholds were chosen using the displayed predictions. The table describes their construction and cannot independently validate them.

| Parent archive score | Clear | Weak | Moderate | Strong | Total |
|---|---:|---:|---:|---:|---:|
| Below cutoff | 374 | 53 | 53 | 54 | 534 |
| At or above cutoff | 2,177 | 899 | 1,152 | 6,314 | 10,542 |

This flags 160 of 534 excerpts from below-cutoff parents. Those parent labels do not establish authorship. The training data have no full-length manuscripts, original web highlights or strength labels. A one-paragraph functional check illustrates the mismatch. The fictional text in `lib/grammarly.js` received 99% and one strong passage on the signed-in web detector on 23 December 2026. The local scan returned 0% flagged. The example was excluded from training and threshold selection. This single test does not estimate general accuracy.

## Abstract model

Paper Lens fits a small model to public **decisions**. The target is whether a score in the [Grammarly submission to RAID](https://github.com/liamdugan/raid/tree/main/leaderboard/submissions/grammarly), released 9 February 2026, reached RAID’s cutoff for abstracts. It uses no individual human or AI authorship labels. The [Grammarly product guide](https://support.grammarly.com/hc/en-us/articles/28936304999949-AI-Detector-user-guide) describes a different quantity, the share of writing flagged in a document. There is no validated conversion between the two.

## Design choices

Spacing and line wrapping can vary across manuscripts and source formats. The archive models focus on prose patterns. Three choices keep their interpretation narrow.

1. Use the archived scores as a fixed training reference. Local calculations use no network requests.
2. Remove layout features and normalize whitespace before scoring prose. Sources with different markup can still yield different extracted prose.
3. Keep editorial suggestions independent. A paper can benefit from an edit even when the index increases. A low index cannot certify writing quality, provenance or originality.

## Abstract training

- **Inputs.** Verify all three file digests in [train.py](train.py). Join RAID's original test passages to the published scores by ID. As in the audit, take the first 7,000 passages as the abstracts block. Confirm that exactly 6,801 reach the published abstract cutoff of 0.09931617913876789. The benchmark calibrated that cutoff at a 1% false-positive target. Paper Lens has no comparable false-positive guarantee.
- **Population.** Exclude every occurrence of a duplicate lowercased, normalized passage and restrict both fitting and inference to 90–250 prose tokens. This exploratory range reflects the length distribution of the smaller group. The resulting 4,316 passages comprise 195 below the cutoff and 4,121 at or above. The tokenizer splits on punctuation, so decimals and hyphenated terms can count as multiple words. Equations, common commands, code and other recognized markup are masked first.
- **Features.** [prose.js](../lib/prose.js) runs in training and at inference. Its 48 features describe sentence lengths, repetition, vocabulary diversity, punctuation, grammatical patterns and words used for claims or conditions. They extend the audit’s feature set. The fit excludes line breaks, indentation, document IDs, prompt order and raw passage length as direct inputs. Some features depend indirectly on token count or collection methods. No extracted terms or benchmark passages are stored with the model.
- **Fitting.** Give each score group half the total weight. Standardize on the training partition, clip to four standard deviations and fit ridge logistic regression with an unpenalized intercept. The loss is weighted mean log loss plus 0.01 times the sum of squared slopes. The code specifies 0.02 as the gradient coefficient.
- **Output.** Convert the fitted margin to a percentile in each training group using a grid of 201 quantiles. Average the two percentiles. This yields a balanced reference rank from 0 to 100. A 70 means the model's margin exceeds approximately 70% of the mass in this equally weighted mixture. The actual benchmark contains far more high-scoring passages. A rank is neither a calibrated probability nor the fraction of your text flagged. The five influences shown are the largest absolute contributions to the linear margin relative to the training mean. They do not identify the commercial detector’s internal features.

## Abstract validation

The protocol uses five disjoint folds of 40 **inferred** topic groups each. Prompt labels are absent from the public test split. The observed ordering suggests an initial block of 200 topics followed by 17 blocks of 400 rows with two adjacent variants per topic. For zero-based index i, assign i for the first 200 rows, then floor(((i − 200) mod 400) / 2). Randomly assign groups with seed 20261223. This is a grouping heuristic. Shared topics or models could still affect the estimates. All transformations, weights and percentile grids are refit without the evaluated fold. The released model is refit on the full retained sample.

| Held-out fold | Below | At or above | Ranking AUC | Balanced accuracy at rank 50 |
|---|---:|---:|---:|---:|
| 1 | 37 | 838 | 0.904 | 0.790 |
| 2 | 38 | 797 | 0.892 | 0.796 |
| 3 | 40 | 824 | 0.907 | 0.812 |
| 4 | 41 | 823 | 0.887 | 0.763 |
| 5 | 39 | 839 | 0.908 | 0.823 |
| All held-out predictions | 195 | 4,121 | 0.900 | 0.797 |

At rank 50, the local model put **49/195** below-cutoff examples on the high side and **640/4,121** high examples on the low side. The median ranks were 29.71 and 74.61. AUC describes how often the model ranks an above-cutoff example higher than a below-cutoff one, counting ties as half. This within-genre, length-restricted result cannot be compared directly to the audit’s leave-one-genre-out results. The same benchmark informed design choices, so the figures are exploratory. No independent validation on current journals, mixed human and AI revisions, private manuscripts or Grammarly’s live service was performed.

## Reproduce locally

Use Python with NumPy and Node.js on PATH. The reference run used NumPy 2.3.5 and Node 24.19.0. Use the original [RAID test subset](https://dataset.raid-bench.xyz/test_none.csv) with the [predictions](https://raw.githubusercontent.com/liamdugan/raid/411875b8b20fc4c52fea964912d5cf295e44ef28/leaderboard/submissions/grammarly/predictions.json) and [results](https://raw.githubusercontent.com/liamdugan/raid/411875b8b20fc4c52fea964912d5cf295e44ef28/leaderboard/submissions/grammarly/results.json) from the same public submission. The URLs below pin the submission to a repository commit. The training script checks all three input digests before fitting. The summary argument may point directly to `results.json`.

Run these PowerShell commands from the repository root in an environment with NumPy installed. Output goes to the ignored `test-output` directory so the checked-in models remain unchanged.

```powershell
$base = 'https://raw.githubusercontent.com/liamdugan/raid/411875b8b20fc4c52fea964912d5cf295e44ef28/leaderboard/submissions/grammarly'
$out = 'test-output/raid-public'
New-Item -ItemType Directory -Path $out -Force | Out-Null
Invoke-WebRequest -Uri "$base/results.json" -OutFile "$out/results.json"
Invoke-WebRequest -Uri "$base/predictions.json" -OutFile "$out/predictions.json"
Invoke-WebRequest -Uri 'https://dataset.raid-bench.xyz/test_none.csv' -OutFile "$out/test_none.csv"
python research/train.py $out "$out/results.json" --out "$out/model.json"
python research/train.py $out "$out/results.json" --passages --out "$out/passage-model.json"
Get-FileHash -LiteralPath "$out/model.json","$out/passage-model.json"
```

Both files include cross-validation counts and normalized feature coefficients. The SHA-256 digests of the released abstract and passage files are `2531deb8c44213300cd2a49b5ba39b02b636e101043b6ab881be3e12384061b1` and `3119fbef20a8a4e4a38cebc94322dbd198e5780aba65d142449abf74405fed38`, respectively. Numerical libraries and newline conventions may differ on another machine.

### Two revisions of a physics abstract

The [historical comparison](v2/TIMELINE.md) learns signed term counts from 292 distinct physics papers. An item enters the list only when quantitative directions agree between the primary quantum collection and other physics. The count for a word or word pair is binary per draft. Sum the signed weights, then divide by the square root of the visible word count. The two-draft statistic subtracts half the earlier value from the current one. The standalone statistic uses only the current value. The editor displays both cutoffs and contributions, separately from all document totals.

The [new quantum physics check](v2/QUANTUM-REVISIONS.md) failed. The historical two-draft statistic exceeded the 5% reference cutoff on 8/58 natural revisions, 3/58 light edits and 3/58 rewrites. The new edits came from the developer session that knew the method. No detector saw those edits before they were locked. A separate transfer to computer science triggered on 137/328 eligible participant edits of published abstracts. These results preclude treating that statistic as a general detection rule. The controls, one-session challenge, their limitations and the matching flags are included in the report and tests.

### Which previously matched words entered a flagged window?

[Two-version review](../docs/DRAFTS.md) requires unique anchors. With A as the earlier version, search for each within-paragraph sequence of 6, 10 or 18 consecutive words of C in A. A sequence must occur only once in each version. The original characters between the start of its first word and the end of its last word must match after handling the leading BOM and line endings. Require consistent mappings in both directions. When two runs meet across a changed sequence of intervening characters, both neighboring words are withheld. Matching does not check the meaning or the text outside a run.

The detector analyzes A and C separately. Reports for optional local classifiers must match both the source hash of their own draft and the comparison settings of the other report. The page shows a pair of binary decisions only when both windows have references for the same section role and engine. An annotation that moves when the window or reference changes applies to the entire window. The exported UTF-16 and word intervals are half-open. The [one-word protocol](v2/edge-plan.md) defines a separate measurement of these changes and the counterfactual comparison of two reference settings.

### Why one more word can move an entire highlight

Consider two nested selections from the same introduction. Keep their start and the first 89 words fixed. The 89-word scan uses the 60-word reference group. The 90-word scan uses the 120-word group. In the [four-cell check](../docs/DRAFTS.md), each selection is compared with each reference. If both lengths get the same decision within each column and the columns differ, switching the reference is enough to explain the change. For the quick scan the comparison statistic changes with the group too. For a local classifier the score for a given text stays fixed in this calculation. Only the threshold changes. This comparison cannot tell who wrote word 90.

A single 149-word input turns into two 75-word windows at 150. At 179 and 180 the layout changes from 90 + 89 to 120 + 60. In these examples the words being scored together change, so the four-cell interpretation no longer applies. For an abstract, a reading that becomes available at 80 words has no earlier decision to reverse. The [selection study](v2/SELECTIONS.md) counts newly flagged and newly unflagged selections separately. It also looks for movement within a text when both versions have at least one flag.

### A matching word may still require a second look

[Real revisions](v2/NATURAL.md) expose a limitation of unique anchors. A writer can repeat a sentence in a similar paragraph and remove the first occurrence. A word can also match only the beginning of a unit such as `sub-microwatt`. The [dotted guide](v2/AMBIGUITY.md) shows a difference in the surrounding non-space characters or another occurrence of a six-word sequence. On 579,201 positions with a unique coordinate in the test comparison, 576,959 were correct, 2,237 were unmatched and five were misplaced. The guide picked up those five and 42,313 correct positions. The same material informed the design. Punctuation alone can prompt a check. Two identical equation placeholders can hide a substantive change. Check the original formulas and the paragraph around the match. The guide has no effect on detector scores or exported word coordinates.
