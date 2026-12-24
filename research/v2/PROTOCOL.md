# Paper Lens 2.0 evaluation protocol

The two local classifiers output numbers only. Keep the fixed cohort, report failures and retain unrounded per-row scores without publishing the prose. This protocol records the comparison choices before inspecting test performance. The legacy baseline and its previously published errors are already known.

1. Replay commit `3289a3d` on the 9,986 fixed pairs. Keep 1,909 non-quantum titles for calibration, 368 quantum titles for the primary paired test and the 7,709 remaining titles in the historical comparison. Compare a title only when every required version is available. Retain all titles in the raw ledger. A 512-token classifier truncation is missing evidence for full-text scoring. Report the common complete panel, plus a sensitivity result for the full set including clipped inputs. A rank of the quick scan is a token-weighted mean of passage ranks. Its legacy highlighter and the two neural logits remain separate.
2. Reuse the 6,000 exact 120-word central extracts in frozen-body.csv. Within each of the three sources, sort by SHA-256 of "v2-body:" followed by the ID. The first 1,000 form the calibration stratum and the other 1,000 the test stratum. Compare each generated source with the same arXiv reference. These are record splits. The parquet lacks paper identity. Check for overlapping phrases and keep group uncertainty explicit. Never call this a paper-level blind test.
3. Use the strict order statistic at descending zero-based index floor(budget × number of eligible original texts) separately for each method and domain. Use 5% and 1% budgets. Report achieved FPR, TPR, counts, Wilson intervals, false windows per thousand reference tokens, AUC with ties half-weighted, and 95% intervals from paired or stratified bootstrap. Keep calibration fixed in the test bootstrap. Each lucadagati member has its own published threshold. Take the maximum logit minus its respective threshold as one continuous detector output, then calibrate once. Compare the two off-the-shelf classifiers without any cross-detector fusion.
4. Repeat the original 30 short texts and five recombinations. Score the 30 against body and abstract thresholds as explicitly out-of-range diagnostics. Include the historical score, and report results from a length-matched calibration separately. Never treat notes or equation-heavy prose as human. Keep all new synthetic and controlled functional checks separate from source tests.
5. For a portable improvement, estimate a simple deterministic linear contrast of prose statistics from separate public development records. Select raw-text hashes after the first 4,500 per source and exclude overlap with the existing evaluation set. No fine tuning of either detector. Freeze features and contrasts before inspecting the held-out performance. No private text, subjects, filenames, line breaks, raw TeX commands, figure IDs, author names or scientific correctness signals as classifier inputs.
6. Test portability on additional public paired revisions with no threshold adjustment on their test texts. Keep the entire paper and its derivatives in one partition. Evaluate editing history independently of origin detection. Require evidence on held-out examples before enabling a new alert, and provide descriptive scores only for uncalibrated settings. Report short and mixed text, incomplete and unverified provenance separately. Test model startup time separately from warm throughput. 
7. Scientific review compares the seven known controls with extra positive, negative and insufficient-evidence fixtures. Keep location, status, reference target and numerical agreement separate. A reading proxy is no substitute for a human comprehension study.

## Role transfer and context checks

The independent physics panel was added because the existing arXiv paragraph parquet lacks paper IDs and the SciHRA full text contains no line breaks. Retrieve CC BY quantum papers dated 2012–2021 using the query in physics.py. Keep all selected IDs and record retrieval or extraction gaps. Use PMC version-one JATS, verify license and status with NLM metadata, and use the same ID for every role from that paper. Titles are a domain filter. Prepublication date is a provenance proxy, not a complete record of who edited the text.

- Evaluate a full abstract, the first 60 and 120 prose tokens in Introduction or Background, the first 60 and 120 in the first eligible non-introduction paragraph pointing to a figure, and a full caption. Keep the different lengths as views of the same paper. A figure reference identifies a discussion candidate without guaranteeing that the paragraph interprets the image.
- Apply the unchanged primary thresholds first. Treat any caption classification as an out-of-scope sensitivity test. Do not create a caption alarm from it.
- For a separate cautious physics reference use the fixed hash split from physics.py, computed before loading any full text. Keep the first stratum for calibration and the second for evaluation. Screen the full paper group for 18-word overlap with contrast development samples. Use a conservative maximum of the original and role-specific 5% thresholds or 1% thresholds, with no search. Keep only sufficiently represented roles. Show the price in recall by applying the frozen guard to existing source panels as a sensitivity test, not an independent positive validation. Keep the original operating point available.
- To test local context, compare small windows with the whole paired abstract when both are available, and separately compare a prior-version alignment with final-draft-only location. Do not assign a document label to smaller windows as ground truth. Bootstrap localization by paper, using the supplied OpAI character spans. The reference version is never available in the final-draft-only condition.
- The four sets of fictional notes, including their four reordered introductions, were authored by this task's sole verified main session. They have no human-origin controls. They exercise transfer, discourse and movement. Counts on them are descriptive. Treat exact and near-threshold disagreements as uncertainty.

## Independent role checks after freezing the physics reference

Use only stored, published text and known labels for this extension. No new output from other generative systems. Freeze both sets of thresholds and all contrast weights before computing these outcomes. This is a transfer test. We do not have a record of all training texts used by the outside detector authors.

1. IDMGSP standard test and test-cc. Pair the 4,000 originals and their co-created variants by arXiv ID. Keep every group together. Use the section label supplied by the dataset. The 1,000 ChatGPT standard test papers form an independent generated arm. The second ChatGPT archive repeats titles, so do not add it. Do not score the other generators in this comparison. Compare an eligible complete abstract of 80–360 tokens, the first 60 and 120 tokens of the introduction, and the first 120 tokens of the conclusion. Analyze the quant-ph subset separately, including small denominators. Check whether sections outside the declared revision have literal text differences. Report the rates on those controls separately. An opening is a view of a labeled section, not a human-verified edit boundary.
2. AIGTxt version 1. Use all original/rephrased/mixed rows. Compute central 120 and 60 token excerpts to cover a possible join. Require equal eligibility in all three arms. These are aligned records across introductory text, background and literature reviews. The data lack author and paper IDs. Preserve each triple and report the missing provenance and any duplicates. Include the astrophysics subset where available. Label a mixed source only at record level. Do not claim that its selected window contains exactly half changed tokens.
3. AnaFig. Use the released expert summaries as one more transfer control. Count at most one per arXiv paper, the first in the released ordering, before length filtering. Preserve the entire sample list in a local manifest. Analyze the first 60 / 120 tokens. Display the false-alarm proxy independently from published prose. The evaluation file scores the same summaries, and supplies no independent machine labels.
4. For every source keep rate counts, skipped inputs, Wilson intervals, per-thousand frequency and ROC AUC with paper-paired or independent bootstrap as applicable. Report results before and after the physics reference on identical samples without tuning on these outcomes. Check for 18-token runs shared with known fitting samples, using a rolling index over normalized words. Drop entire affected groups from the clean panel and preserve the unfiltered comparison. No word-overlap test rules out all common authors, derivative papers or pretraining exposure.
5. Compare the 60- and 120-word introduction readings on common groups. For a multi-section check, compare single-window and any-of-three alerts on original and rewritten IDMGSP papers where the three excerpts are all available. Keep the conclusion on the ordinary body reference. The any-of-three rule is descriptive only. It has no 5% document guarantee.

## Context and partial editing on the released OpAI abstract data

The first 266-paper test generator has already been analyzed. This is an additional controlled experiment, with the original 266 results kept intact. All inputs in this extension are archived data. No generators are contacted. The four released test streams concern overlapping papers. Do not sum their denominators. Report the remaining 286 distinct papers separately from the first 266, and the 37-paper stream as small-sample evidence.

- Use unique original training papers for calibration. Sort the source paper IDs by SHA-256 of "context:" plus ID. Use the first 1,200 as candidates. Exclude training duplicates and papers with any shared 18-word sequence between their normalized original text and a test original. Never use test versions for fitting. Reserve all other training papers. Check source overlap with the previous contrast fit and calibration separately. The training corpora of the public neural detectors are incompletely known.
- Use a full abstract in the range 80–360 words. For finer localization, place 60-token contexts at strides of 20, add the rightmost 60-token context, and assign every target token to the nearest context center, with left ties. The coarse comparator uses every third context plus the last one. This preserves context while counting each token only once. Compute a summary using the maximum score per abstract. Calibrate each setting separately against eligible original maxima to target a *per-abstract* 5% false alert rate (secondary 1%). Keep at least 500 calibration papers. Compare whole vs coarse vs dense on exactly the same original and v1, v4 and v8 groups for each generator. Exclude an entire group if any selected view is too short, too long, or clipped by either classifier. Preserve counts. Gold edited ranges are exclusively evaluation labels. Measure the fraction of modified words recovered and how many selected words were actually modified. Report precision, recall, word counts, paired AUC, false-alarm rates and detection rates, including the uncertainty from paper resampling.
- Keep rank, deterministic body contrast (where calibrated), Desklib and lucadagati separate. No adaptive fusion, and no threshold search. The original-only reference and a whole-abstract alert are different from a localized edit indication. An experimental context view may be offered as an optional additional inspection when it improves precision or recall at an acceptable measured false-positive rate on the disjoint set. Keep it separate from the standard thresholds, label residual failures, and do not claim a universal change in reliability. Only version alignment can locate edits directly when an earlier file is supplied.
- Check domain transfer on the same fixed, unmodified physics holdout articles. The experiment is a stress test on abstracts. It cannot justify a default cutoff for introductions, captions or other sections.

## Reading location proxy

Select the first ten papers in ascending SHA-256 order of "reading:" and the PMCID among physics2 papers having a valid 80–360-word abstract and both 120-word role extracts. Keep the complete abstract, up to eight opening introduction sentences, and the first figure-reference paragraph (up to six sentences). Before inspecting role predictions, the sole task session records relevant sentence IDs, including empty sets, for each question. This is an unblinded single-annotator proxy for *location*. It cannot measure actual comprehension or agreement between readers. Use the existing deterministic paragraph and sentence boundaries for both readings. Keep initial results and any post-revision rerun distinct. Do not train an authorship model on reading labels.

The abstract questions ask about the problem or motivating limitation, the method, physical mechanism, comparison, quantitative outcome and scope. Track the principal result separately, including qualitative results. Introduction questions cover prior work, an open issue, a limiting assumption, physical mechanism, and the new contribution. Figure questions cover reported observations, comparisons, interpretation and explicit causal assertions. Count relevant first links and any relevant link among the first three. On absent roles report the fraction with no suggested link. An unanswered question can be appropriate for an excerpt. The annotated ranges remain attached to the selected paper and source digest.

## Prospective domain stress check after auditing the broad search

Inspection of the reading excerpts showed that the original term "single photon" also retrieves clinical imaging papers. Keep every prior valid paper and both previously frozen references. Describe the initial corpus as quantum and single-photon literature, not exclusively quantum physics. Keep a separate sensitivity subset of its titles containing the words quantum, qubit(s) or spin coherence.

For an additional test only, select titles containing quantum or qubit(s) with abstract terms on qubits, coherent control or quantum information. Exclude all previous PMC IDs and DOIs. Use 2005–2021 English open CC BY research in Europe PMC and the NLM PMC first-version check. Retain at most 1,000 candidate IDs by ascending SHA-256 of "strict:" plus PMCID, with no selection on scores. Verify a literal title and abstract inclusion condition in the XML. Keep every failure and the independent paper grouping. Apply the published frozen general and conservative thresholds as they stand. These are historical original-text controls, with no newly labeled positive arm. Do not retrofit thresholds to this test. Use a new sample of ten papers satisfying the same lengths and roles in the original reading protocol as an additional reading test after revising the rules. Preserve the initial 10-paper proxy and both sets of annotations.

## Conservative context transfer after the first location run

The original context results above exposed a high false alarm rate on physics2 for Lukkinen. Keep those results. As a follow-up use the same maximum-of-two-thresholds procedure applied to **per-abstract maxima**. Estimate the second bound only on eligible original physics1 documents with the same 60-token slices, for each of the three views and each method. Use all the predeclared views and budgets. Keep the known physics2 and OpAI outcomes for descriptive comparison. Treat only the new stricter quantum retrieval as prospective negative transfer. Screen that new retrieval against the known development and original calibration inputs including controls for context. Include the original unfiltered and screened rates. Do not tune on either result. Only offer overlapping-context scores as an explicitly selected, separate experiment. Exclude the abstract as a unit if any submitted model context is clipped. Never count neighborhood hits in the main percentage. There is no independent matched partial-rewrite arm for the historical quantum papers.

## A follow-up for the reading index

The next ten eligible strict PMCs in the original hash order, positions 11–20, provide a final reading-location proxy after the first physics transfer. Keep the same questions, role lengths and annotation method. Mark answers before running the revised location rules against this third set. Preserve the previous questions and their original sentence spans (UTF-16 offsets, one-based IDs). For earlier sets, rerun revised parsing on the same excerpt ending at the original last character. Map each new candidate to the original sentence containing the greatest number of its characters. Ignore repeat links to the same original sentence. Compare that rerun separately. Treat the first two groups as development examples after inspection. Count quantitative findings when a sentence gives an actual magnitude or performance value. Scope can include the platform, state class, medium or boundary conditions. Background that explicitly states an earlier limitation can provide the comparison. Figure observations can describe what is drawn in a schematic. Causality requires an asserted dependence, not a possible explanation. These are judgments of one session and have no inter-annotator estimate.

## Short-figure stress panel

This separate comparison began after inspecting metadata and rough whitespace lengths. The previous figure-reference and AnaFig comparisons remain unchanged. Captions are kept out of the live decision rule. No new model generation, OCR or image extraction is performed.

- Use the public SciCap supplementary results (10,763 figures). Choose the lexically first figure ID per arXiv paper without its version number. Fix Pegasus-Paragraph+OCR-Better as the comparison because it is the released method aimed at longer captions. Do not assume the generator's underlying evaluation is independent of its training. Keep counts before length selection. Split IDs by the first hexadecimal character of SHA-256("caption:" + canonical paper ID) below 8 for reference, otherwise held out. No use of generated texts for setting thresholds.
- Use the public VisText human L2/L3 descriptions for the VisText subset of CHOCOLATE. Choose the first description in L2L3_captions.json per chart, never the synthetic L1 portion. Choose one archived machine description per chart by minimum SHA-256 of its release ID, before any length test. Preserve the chart as the unit. This checks non-scientific transfer. Its human ratings of factual mistakes are separate from its origin labels.
- Compare the first 30 and separately 60 prose tokens shared by both members. Use rank, Desklib and Lukkinen. Include contrast only at 60. Compute 5% and 1% thresholds on unmodified eligible SciCap calibration originals at the respective lengths with at least 100 examples. Report Wilson intervals, achieved rates, per-thousand frequency and paired AUC. Screen 18-word overlap with the prior development and reference texts, with caption calibration originals, and duplicated originals across groups. Preserve unfiltered counts, filtered results and missing inputs. One chart or article contributes at most once per length. These comparisons are exploratory sensitivity tests. They do not validate an alert on the typical caption.

## Frozen test of polishing and restructuring

This extension follows the caption study. Before opening results, keep all current score definitions. Neither AI system names used in these data files nor the stored instructions are authorization to run those systems. Use the texts as data only.

1. GEN at the revision in fetch_public.py. Use all 1,000 arXiv references and their 7,833 archived generations. In the 54,684 arXiv edit rows, match each seed to its original after whitespace normalization. Within each combination of original, editor, operation and requested edit ratio, choose the row with the smallest SHA-256 of the archived edit instruction plus the revised text. This gives at most 196 × 3 × 8 × 3 examples. Record the actual word edit ratio separately from its target. The category identifies the instruction, not a guarantee the intended change was made. Analyze structural reorganization, grammar, fluency, precision, paraphrase, style, detail and shortening separately.
2. APT-Eval. The merged CSV has sequential row IDs which do not reliably identify originals. Use the original paired records from all 55 archived files. Keep 51 paper abstracts and all derivatives including repeats and short/long outputs. Show the four degree labels and seven percentages separately. These are instructions, not actual edit fractions. Do not infer that all machine-edited texts must be flagged. Keep originals once per comparison. 
3. MixSet. Use the released 600-record test split. Separate human revisions of generated answers (MGT_polish_token and MGT_polish_sentence), automatic rewrites of generated answers, and machine edits of human speeches. Use 60- and 120-word central extracts as out-of-domain stress comparisons. Neither the binary target on edited examples nor a pooled rate is a human reference. Use rates on original versus revised text, without calling the former an FPR when it is already generated. No extrapolation from question answering to scientific editing.
4. For the scientific sets, use complete abstracts with 80–360 eligible words. Use the common complete original/revision pairs. Screen known calibration and development overlaps using the earlier 18-word rule. Exclude a whole group from the clean split, keep an all-input result. Report every group size and omitted cases. Each fine-grained cell contributes at most one pair per reference. For overview cells with multiple editors or prompts, select one available pair per original deterministically before measuring any score, by SHA-256 of "panel:" plus the immutable row ID, and do not treat variants as independent. Compare detector rates on the same documents at the 5% and secondary 1% budgets, in each reference domain. Report bootstrap uncertainty by original and retained excerpt counts. Do not report an overall percentage of edited text identified from corpus labels.
5. A separate candidate for **offline** abstract screening will use document-frequency differences of ordinary words and short phrases across aligned original/revised abstracts in only the unused training partition of OpAI. Exclude the first 1,200 context calibration candidates, and all known near-overlap groups. Use both the Gemini and GPT-5.4 archived train streams, the same two revision stages v4 and v8, no evaluation labels. Score a vocabulary shared across those training streams, with direction required to agree, equal stream contribution, frequency smoothing, clipping and no tuning. Evaluate the score alone and an equally standardized mean with archive rank. Calibrate using eligible original abstract controls. This is an evaluation of a deterministic statistical detector. Keep all candidates if they fail in the report. Only expose a combined origin score if independent tests show extra detection over rank at comparable achieved false alarms. Preserve the original mode and do not change the body threshold, deep classifier or scientific review. The primary prospective comparison is on the new GEN scientific originals versus archived independent generation and separately structural and grammar changes, then APT-Eval. Previous studies are sensitivity panels.

### Phrase estimator and acceptance rule

For each editor's training papers, count presence once per document for lowercased English words and contiguous two-word phrases. Contrast presence before editing against the mean of v4 and v8. Let A denote the weighted number of additions and D the weighted number of removals. Require A+D at least max(8, 1% of the stream) and consistent direction across the two streams. Use log((A+6)/(D+6)) per stream, average and clip to ±1.8, with no tuning. Sum each match once, giving bigrams half weight to moderate overlap, then divide by the square root of the number of prose tokens. The second candidate is the mean of the archive and phrase z scores under the fixed original abstract calibration partition. Keep only common eligible complete original groups. Apply the same conservative maximum rule on physics1. No mixed-generation labels are used for thresholding. The legacy archive rank uses the same fixed cutoffs as previously. Evaluate all methods on common eligible arms. No new classification default unless a paired 95% bootstrap interval for the gain in detection on generation excludes zero, the gain on structure is positive, grammar does not decrease, and actual false alarms rise by at most one percentage point relative to rank on both the GEN reference and strict historical control with the cautious 5% setting. Even then retain a selectable source mode and check subgroups.

## Transfer through the application and manuscript-level aggregation

The first runtime comparison reuses the stored, already preprocessed inputs. It exposed headings, markup, legacy TeX quotations, a numbered panel at a line start and an occasional editorial preamble. Keep the initial and corrected results in runtime*.json. A second comparison must start from the actual public documents. For each archived GEN generation, structural edit and grammar panel and APT major and minor panel, retain the exact selected original/version identities, without replacing any absent input. Use the regular analysis in automatic format with an abstract profile. Only a single eligible abstract block is comparable. Report the number of complete pairs, paired results on those exact identities, loss of coverage and all available originals. Also show an explicit sensitivity subset excluding pairs containing preambles, code blocks or CJK text, with fixed exclusions in raw-application.cjs. Keep the first test results unchanged. Do not grade mixed-language writing.

For whole-paper assessment, freeze existing scores and thresholds. Use original NLM JATS licenses, statuses, identifiers, SHA-256 hashes and the previous physics1 / physics2 / strict split. Render abstract and body paragraphs with source headings, excluding references, images, captions, footnotes and math. Keep article identifiers grouped and the original source digest. Compare the three available IDMGSP sections together as an incomplete paper proxy, including unaltered, co-written and separate generated records from previous transfers. A section tag indicates which section the provider intended to change, never individual words. Screen known calibration and training overlap by 18-word runs in prose on a whole-paper basis. Report gaps. Full source material stays on this machine.

- Use the ordinary runtime segmentation, exact quick-scan output (archive rank in the abstract, body contrast elsewhere) and the two optional classifiers individually. No phrasing combination in this study. Exclude clipped windows for all three methods for the matched comparison. Compare the primary physics setting and keep an unguarded sensitivity comparison. Check all main text, Introduction, and figure-referencing body windows. A role can be assessed with two blocks covering at least 150 comparable words. A document needs five blocks and 600 comparable words. Keep other documents in the accounting.
- For each group compare a single alert anywhere with the proportion of compared words in windows above threshold, the word-weighted mean reference percentile, and the mean percentile of the highest quartile by word count. Use the same reported runtime percentiles. The primary statistic is the fraction of words above the fixed cutoff. Estimate aggregate cutoffs using only physics1, separately for each method, role and target. Use the strict order statistic and report empirical fractions using held-out papers, including 95% intervals, at 5% and 1%. Use at least 100 eligible calibration papers for any quantitative reference. Show subgroup differences by length. Do not offer a general probability of authorship, disjoint-union percentage across methods or guaranteed document error rate.
- No manuscript origin labels exist for the two NLM holdouts. For IDMGSP describe each arm separately. Preserve the more limited three-section materials and report a paired comparison on co-written variants and originals, keeping all eligible panels and the quant-ph sensitivity estimate. Classify the operational reach of an aggregate signal as experimental. Never assign source at the word or paragraph level based on a full-paper label.

## Natural claim-link review

After the 31 fictional checks, use the strict NLM corpus as a separate study of numerical evidence. Reconstruct the same heading and paragraph rendering as papers.py and verify its digest. Count the original number of abstracts and sentences containing quantities. Count linked, unresolved and omitted observations. Examine numerical abstract-value links involving a candidate passage. This study does not label every number in a paper. It cannot establish recall for all claims. A finding is assessed only against its cited evidence.

For the first wave take the half of the strict retrieval with the first hexadecimal digit of SHA-256("evidence:" + PMCID) below 8. Reserve the other half for one follow-up. Sort numerical links by the hash of PMCID and the abstract target offset. Sample up to 24 per predicted status with at most one observation per paper, taking conflicts first, supported second, then insufficient. Shuffle the combined list by a separate hash and present only the target number, abstract line and linked body quantity and line to the sole task session before recording judgments. No model score, predicted status or rationale in this view. The annotator is also the developer, so this is an internal audit. Mark supported only for the same observable, scope and statistic, including equivalent units. Conflicts need an incompatible assertion about the same object. If the pair alone is inadequate for that determination, mark insufficient. Record reasons and input digests, without redistributing prose. Preserve original labels, false supports and missed comparisons. If linking is revised, keep the first wave as development evidence. Record any newly linked passage separately from earlier judgments.

### Confirmation of numerical statements

The second panel was scored once before inspecting its decisions. There were 4 directly supported of 9 predicted supports. Across the 2 panels no natural contradiction was confirmed by the paired sentence alone. Keep both waves and all status counts. Tighten the handling of explicit conditions and scope, including textual qualifiers, unresolved references and final versus initial quantities. Report numerical agreement even when the claim is unresolved. Re-evaluation of previously seen pairs is development evidence. Use the independent physics2 material as a final numerical check with the same sampling and judgment criteria, excluding articles overlapping the earlier strict panels or used for reading questions. This panel was used for other tasks. It has not been used to develop numeric linking. Small samples imply broad uncertainty. Keep low coverage visible. No tuning after the third numerical review in this study.

### Software verification for shipped reports

A unit check exposed parenthetical scientific notation being read as a list marker. Corrected numeric notation independently of the natural labels. Replayed all three numerical panels. Panels 1 and 3 reproduce their release records byte-for-value. Panel 2 lost four previously unresolved mentions and one of the sampled links changed to removed. Results at evidence-wave2-notation.json retain the newer run alongside all earlier decisions. This correction did not alter any third-panel result. In the UI, show possible conflicts as prompts and state why the numeral can match an unrelated condition.

Deployment coverage for grouped scores. Transfer the pre-registered fraction cutoff unchanged from matched windows. In addition to the common-window study, report each individual runtime with the windows that it actually accepts. An unmodified quick scan needs no classifier, so it does not know which classifier windows would clip. Do not pool the individual runtimes. Use the secondary estimate of historical alert counts for the current runtime, explicitly restricted to its comparable groups. Do not apply aggregate cutoffs to an experimental abstract formula if the paper includes that formula. Report no cutoff if calibration lacks 100 eligible papers.

## Ordinary revisions and sentence alignment

After the paper-level comparison, add a historical author-revision control and a separately evaluated prior-version task. Use the three arXivEdits sentence-alignment splits (751 distinct articles) without running upstream code. Archived alignment contains 157,057 links across adjacent versions, including automatically assigned, manually assigned and many-to-one links. Use each paper as a cluster. Training and development labels may inform a rule change. Withhold the test split alignment outcomes until both old and revised matching rules have been saved. Include the original algorithm for reproducibility.

- For the detection study, take one manually aligned sentence pair with changed normalized wording per article, selected by SHA-256 of "change:" and the two release sentence IDs. Preserve all adjacent versions of that paper in the same split. Examine a 120-word prose window centered on the sentence on each side, shifted at the document boundary. Strip the archive's literal math, equation, citation and reference placeholders. Ignore cases whose center sentence has no remaining prose and articles without an eligible window. Assess truncation and lexical overlap against earlier known calibration/development material. Record the original and edited alert rates, their paired change, and newly flagged fraction at the same pre-existing cutoffs for both sides. These are historical controls. Never treat a modification as a positive provenance label. The human work process is not observed directly.
- For alignment use both the released sentence boundaries and end-to-end input reassembled into paragraphs. Map runtime spans to original sentence IDs by maximum character overlap. Compare all consecutive versions having at least one released link. Keep identical and revised links, manually reviewed and automatically assigned links separate. Score recovery of all supplied edges, including splits/merges. In addition to full link precision (a missing link counts as unmatched), report precision restricted to the pairs of sentence sets participating in any published alignment and the proportion of predictions covered by that restriction. The unannotated sentences can include additions, removals and skipped cases. Do not assume the resource is exhaustive. Report micro recall of manual links as the primary measure, separate estimates of overall precision and F1, and article-level bootstrap intervals for improvements. Never infer the source of a revision from the alignment. A revised default requires a positive 95% paired-bootstrap lower bound on manual-link recovery and no more than 0.5 percentage points of precision loss overall, on both serializations of the test split. Otherwise preserve the earlier algorithm and record the failure.

## Mixed scientific articles with source labels

Use the public [DAGPap24 data](https://github.com/ChamezopoulosSavvas/DAGPap24) and [task paper](https://aclanthology.org/2024.sdp-1.2/). Only archived prose and labels enter this experiment. The 5,000 development IDs and 20,000 test IDs are separate in the supplied files. Verify this before any analysis. Fixed sample for compute and precision: take 512 development and 1,536 test articles sorted by the SHA-256 of "paper-lens-mixed:" + official integer record ID as a base-ten string. No borrowing across splits, no replacement after exclusions. Each provided index is one article. No source DOIs were supplied. Exclude entire articles sharing 18 normalized consecutive words with fitting material, or test articles sharing such a run with the selected development controls. Preserve all articles for a separate sensitivity result. Note the effects of shared boilerplate and unknown training overlap for outside detectors.

- Process the shipped automatic structure and actual disjoint windows on raw text. Assign a source to each *prose token* by its containing whitespace token, checking the release's tokens against original locations. Hold the origin labels outside the scoring path. Record all omitted words and windows. For equal-method comparisons omit any window clipped by either classifier. Count each compared token exactly once. A whitespace token may contain more than one prose token. This is a binary localization test on prose, not the four-class competition metric.
- Label 0 is archived original, 1 a non-LLM synonym replacement, 2 a ChatGPT paraphrase and 3 a T5 summary. The primary detection target is 2 or 3, also broken down by operation. Keep label 1 outside both sides, with its own alert tally. Also report strict precision against every compared word (including 1), false highlights over original words, and micro precision and recall with article-cluster 95% intervals. Retain results on articles containing both edited (2 or 3) and original text. Show mixed-boundary and fully unaltered comparisons. Test the existing physics and general 1% and 5% operating points without changing the application rules.
- Secondary comparison of ordinary body windows (the 90–149 word stratum, raw body contrast or one raw classifier). Learn only scalar cutoffs on one wholly original window per eligible development article, sorted by the hash of "control:" + released record ID + "-" + window number. No mixed or modified windows used for calibration. Compare the unmodified raw score, a local average (own weight 2, adjacent complete eligible window each 1 when consecutive and in the same section and role kind), and the score minus its within-paper median for papers with at least five eligible ordinary windows. Compare all three with the same eligibility. Recalibrate each at the same budgets. Do not search for a weight. Require at least 300 control papers. For FPR, TPR and ROC use one original window and independently one wholly edited window per eligible test document, chosen by the same order before scores. Use the full paired article resampling for comparisons, including articles lacking one of those classes.
- Candidate primary outcome is the change in **token recall** on mixed articles at 5%, separately by method. To offer a new optional mode require a 95% interval above zero, a positive precision change, a no-more-than-one-point increase of test FPR against ordinary windows and test FPR at most 6%. For the two candidates × three methods, also require a Bonferroni lower bound (two-sided family 5%) above zero for the recall change. Retain the original settings and all failures and call out any generalization risk. Do not infer word authorship from local scores. The article median condition cannot detect a uniformly edited document by construction and cannot become a primary score.

### ID audit before scoring

The unique-split assumption above failed. All **5,000** development IDs are in the 20,000 test IDs. All 5,000 match the text SHA-256 at the same ID, with no duplicate hashes within either file. No test scores were inspected. Preserve the planned 512 and 1,536 selections as drawn, without replacements. Explicitly exclude every selected test paper present anywhere in the development file, as well as the 18-token screen, in the primary report. Use split and integer ID as the cache key, compare equality of reused scores as a diagnostic and report the contaminated sample separately. The latter cannot serve as validation.

## Cross-section reading and retrieval of figure captions

Test whether a reader can find another paragraph discussing the same observation when a figure number is unavailable. This is a navigation task. It does not say that the corresponding caption entails the interpretation. Use JATS articles already retrieved here, with physics1 for development and the separate screened strict and physics2 papers for a single evaluation. Remove repeated article IDs between sets and articles with 18-word overlap in earlier fitting or development material, as flagged in the whole-paper study. Do not tune on either evaluation set.

Choose one paragraph per article by minimum SHA-256 of "link:" + PMCID + ":" + ordinal among its eligible paragraphs, independently of similarities. Require at least three nonempty, distinct figure captions each with at least 8 alphabetic words, one unambiguous internal figure ID in the paragraph, and at least 12 alphabetic words in the paragraph after masking cross-references. Exclude table cells, caption paragraphs, footnotes and figures inside figures. Replace all inline cross-references and remove other overt figure-number strings. Vary the candidate order deterministically by article and figure ID. Score using only the masked paragraph and captions. Retain all candidate ranks, including missing links, for comparison with unweighted shared stem counts and uniform random captions. Report overall top-1, top-3, 95% Wilson intervals, paired article bootstrap differences and the fraction with no displayed suggestion. Test the negative control in which the correct caption is withheld, and state the rate of plausible but incorrect alternatives. Retain weak/unresolved states for implicit links. The application should still use explicit links for a referenced figure, and never use these retrieval suggestions for evidence verdicts. The operating point for displaying a lexical link may be chosen on physics1 alone.

### Masked-caption development decision

The 112 development articles gave 82 correct top ranks and 105 displayed alternatives after removing the correct caption. We examined minimum shared terms (3, 5 or 7), shared adjacent content-word pairs (1 or 2), and a leading-score ratio (1.35, 1.7, 2, 2.5 or 3). Freeze at least three shared terms and two shared pairs, with at least a threefold lead over every alternative. Count terms once and compute the lead over the entire ranked group before filtering. Require two or more available captions in the UI. This retained 28 development suggestions, with 6 false alternatives in the withheld test. Keep broader content matches available only via deliberate browsing. Publish the permissive as well as the restricted results. Explicit links remain the preferred way to access a caption. Reviewers must check figure identity. Selection on 112 examples is not evidence of generalization.

## Portable body comparison using a new, untouched sample

This follows a known loss of portable sensitivity on the rewritten IDMGSP and AIGTxt panels. Keep all those results. Aim for a body reading that works without a Python installation or network connection. No AI assistant or text generation component is used to estimate the following descriptive frequencies.

- Never use the 512 development or 1,536 test articles already drawn for DAGPap24 as fitting data here. Remove their union and select 3,000 unused development papers in order of SHA-256("ledger:" + official ID). Reserve the next 1,000 as development controls. Select another 1,536 test papers by the same hash after excluding all developer IDs and earlier sampled papers. Do not replace failures. Retain checksums. As for previous experiments, remove papers sharing an 18-word run with known original calibration or fitting passages. Exclude a prospective test article if it overlaps any paragraph of a new retained fitting paper. Keep all test rows for sensitivity. Earlier panels inform development choices and are never described as independent validation here.
- Tabulate per-document presence differences between sorted, pure 120-word windows of modified and original text from the same fitting document. Use exactly one pair from that paper per edit operation, selected by SHA-256 of "match:" + paper ID + "-" + window number. Compare unigrams and adjacent word pairs using the published vocabulary() function. Do not inspect the answers when choosing matched positions. No source identifiers, markup, scientific roles or literal window labels are available to the score. Count addition and removal per term relative to the other selected position. These are different passages of the same article and do not give matched edit locations. Relative frequencies may reflect topic, section and preprocessing. Preserve the separate paraphrase and summary comparisons. Require at least max(15, ceil(0.01*n)) changed pairs per operation and absolute log ratio at least 0.12 after adding 8 to each count. Clip to ±1.6. Do not fit supervision beyond these descriptive counts. Do not adapt the two local deep detectors.
- Use the two independent word tables for paraphrase and summary, the frozen abstract expression table as a cross-source comparison, and the existing body contrast statistic. Use z scores under the same existing 1,000 body calibration extracts. A fixed candidate is the arithmetic mean of standardized contrast and the mean of the standardized expression scores for (i) the abstract table alone, (ii) the paraphrase and summary tables, or (iii) all three tables. A fourth option is the maximum of the three expressions and contrast, recomputed on *each* reference before calibration. Calibrate each separately at both budgets. Keep the 90–149 word scope only. Shorter and longer segments remain unchanged. Reevaluate the conservative maximum on physics1 for Introduction and Figure, exactly as before. No other differences. Keep provenance independent of scientific errors. Choose just one candidate on the designated development controls by highest token F1 in mixed papers among those with at most 6% empirical fully-original control alerts on the general 5% setting and positive recall gain. If none passes, advance the candidate with the smallest excess false alarms for evaluation only. Exclude any new default in that case.
- Primary validation is on the *new* 1,536 untouched mixed-paper draw after overlap checks. Keep comparable body tokens in all ordinary 90–149 word windows, with primary token F1 and recall differences at the general 5% setting. Cluster resample by study. Include pure 120-word comparisons and at most one whole original window and one pure altered window per paper for ROC analysis. Secondary validation is on all IDMGSP archived training-set originals (8,000) and separate ChatGPT articles (2,000), which have zero shared source IDs with the test CSV. No use of these articles for estimation. Take first 120 words in the introduction and in the conclusion, via the application parser where possible, keep a quant-ph subgroup, and report all eligibility differences. Also examine all 4,000 IDMGSP OOD human section triplets as a separate stress panel, if retrieval and eligibility allow. Exclude an entire paper from comparison if any used part matches an 18-token run of known fitting or calibration prose. The source archive has other generators which are out of scope. These documents have appeared in public data and the historical process of each is unverified.
- Offer a new *optional* descriptive score only if the lower endpoints of 95% paper bootstrap intervals for token F1 and recall changes exceed zero on the new mixed draw, the empirical negative-window rate stays ≤6% with at most a 1.5-point increase, and the false alarm rate on the new IDMGSP introductions using physics p05 also stays ≤6% with at most a 1.5-point increase, without a drop in sensitivity exceeding 2 points. Retain the baseline and raw contrast components. Do not transfer group thresholds automatically. Report known-data sensitivity checks on older paired IDMGSP and AIGTxt, strict historical controls and expert summaries. Any scope-specific caveats must be displayed near the option.

### Negative transfer for the surviving adjacency rule

Only the local Desklib comparison passed the six-candidate selection rule. Before deployment, replay the same averaging on the two earlier screened full-paper historical control groups. Use one control by the same hash convention per eligible paper, plus the fraction of original words marked, number of articles with any signal and number of windows per thousand original tokens. Eligibility is at least five comparable 90–149-word body windows per article. A lookup against an alternative historical group does not control false positives per paper. Compare all previously identified duplicated windows for numerical drift and threshold flips. No refitting. Keep the article profile and this auxiliary reading separate. Do not replace the physics reference with the mixed corpus. Display domain shift and abstention. Use a new verification script to compare the exact released calculation with each surviving setting.

## New quantum-topic holdout by publication date

Both earlier reference dates and outcomes are known. The nominal physics 5% budget still flagged 55 of 668 quantum-topic introduction controls with the optional phrase combination and 44 with the original portable statistic. Keep all previous choices and outcomes. Test an additional *cautious reference*, without changing any score. Before seeing new results, a count-only metadata search gave 3,561 candidates up to December 2021 and 761 for January–October 2022. The abstracts match the subject query in strict.py without requiring a title match. Do not refer to these as verified human manuscripts.

1. Use CC BY English papers, Europe PMC metadata, NLM version 1, the same retraction and license tests as before. Remove previously sampled PMCIDs and DOIs from all partitions. Require a literal quantum or qubit term in the title or abstract and one of the named quantum-related subject terms in the abstract. Reject reviews, letters, corrections and explicitly non-research materials. Do not replace exclusions. Select at most 1,600 earlier articles for the new historical reference by increasing SHA-256 of "quantum-ref:" + PMCID. Evaluate on the later 2022 group without subsampling. Keep title-matched results separate as a sensitivity analysis. Require no overlap with fitting and calibration inputs at 18 consecutive words, removing whole groups. Screen each new evaluation paper against retained earlier role controls too. At each role, use only complete, eligible views for all methods being compared. Every paper supplies at most one measurement for each role. Report exclusions.
2. Compare the same original scores and old cutoffs with one additional order-statistic bound per role, method and budget. Keep full eligible abstracts and 60/120-word introductions and figure-reference extracts only. Ignore caption and general body labels. Use the corrected application score definitions. At fraction a (0.05, 0.01) choose the largest integer k ≥ 0 satisfying P(Binomial(n,a) ≤ k) ≤ 0.05. Use descending zero-based score k. With fewer than 59 or 299 controls respectively this can be impossible. Return no bound then. Compare strictly above the higher of that bound and the current physics cutoff. This is a one-sided, per-score tolerance comparison under independent, identically distributed negatives. Independence across papers and unchanged distributions are not established. It does not control the family of comparisons in a document. Do not reinterpret the 95% reference sampling confidence as a posterior authorship probability.
3. Freeze all operating points with the earlier group. For every role and method report false window rates, Wilson intervals and reduction against the current reference in January–October 2022, separately and including title subgroups. Treat introduction120 at 5% with the new portable phrase option as primary. For costs of abstention, use earlier complete IDMGSP originals and labeled revisions as an already seen stress test. Do not tune from 2022. Retain regular Physics even if it fails. Expose a stricter secondary *comparison only* for already flagged windows, where the observed temporal control alert rate is no greater than before. Mark no change when the new bound is lower. Leave interpretation and the primary document counts intact. New application-wide changes would require independent positive validation.

### Runtime replay of the existing brief fixtures

The original counterfactual comparisons in metrics.json applied an entire panel of cutoffs at a time. Cover all historical 30 fixtures and 20 note-derived controls again through the released parser and adapter. Use the normal unlabeled auto profile for 30, preserve the same four note-linked families and roles (Abstract, Introduction, introduction with reversed paragraph order, Results interpreting a figure, Caption), no forced reference for ineligible lengths. Fix the 5% and 1% Physics settings before execution. Compare default quick, optional combined/edits where applicable, and the two pinned score-only detectors using the actual window text. Use at least one alert as a passage inspection aid, record denominators with a reference, clipped and skipped windows. Do not tune any parameters or count recognized abstentions as negatives. The examples were already used during development and have no trustworthy human control. They test behavior on short text, not transfer or attribution.

## Unseen figure-mention and interpretation study

The first four note-derived interpretation examples gave zero alerts across all tested engines. The development section of mixed-scores.jsonl.gz contained 4,895 figure-role 120-reference windows, 193 with at least 90% rewrite or summary provenance. Inspection showed that the discussion prose is multidisciplinary and the inner spacing in parentheses differs. Summary examples can also be visibly corrupted. The following study tests *paraphrases of figure-associated scientific text*, not visual grounding.

1. Use the DAGPap24 test parquet and token labels from the exact same hashes. Exclude **all** development IDs, all selected IDs from the first mixed study and the subsequent ledger study, regardless of earlier exclusions. Split by increasing SHA-256 of "figure-audit:" + integer paper ID, 1,536 calibration and 4,096 later test IDs. No replacements. Verify text digests and UTF-16 token mapping. Remove a paper from the screened tables if any selected passage shares 18 consecutive normalized words with the prior portable fitting or reference texts (temporal_eval.known plus earlier temporal controls). Also screen evaluation selections against all retained calibration selections. Preserve the full unrestricted table for sensitivity. Paper identifiers and absence of repeated spans cannot establish independence from the classifier authors' training sets.
2. From each paper use application 120-word windows with an explicit numeric figure citation **inside the window** and an application role of figure120. Exclude obvious caption-like starts. Keep only pure label 0 for originals and pure label 2 for the primary benchmark (ChatGPT paraphrases). Label 1 is mechanical synonym substitution, label 3 is a summary and neither is a primary positive. A paper with both classes can supply a same-paper contrast, not necessarily a rewrite of the same passage. Keep mixed-window counts too. Choose one passage per arm with smallest SHA-256 of "evidence:" + paper + "-" + window index. For a secondary reading-oriented subset, use the same choice among eligible windows with an explicit comparison, trend or inference cue in the same sentence as a reference. Use the fixed regex in figure-extract.cjs before data collection. Also cut a nested 60-word view around that reference. Only the 120-word choices are actual application windows. Do not assign labels to words outside the selected passage.
3. Test original and mechanically normalized versions of the exact same selections. Only remove spaces touching inner brackets, sentence punctuation and percent, and spaces between the figure abbreviation and its period. Preserve case, scientific values, terms and token boundaries in the word tokenizer. Recheck the selected view count and skip invalid pairs for both variants. Freeze primary and secondary keys before reading any performance. Keep all four inputs complete for both local components. Analyze available original and paraphrase arms and, separately, the paired article subset. At each length choose the arm once before scoring. Quantify screening and missingness, length, number of same-paper pairs, original alarms per thousand tokens, Wilson intervals and ROC AUC with clustered intervals. Report the actual 5% and 1% Physics settings. Also compare methods at identical budgets separately calibrated on this new corpus, then on the fixed normalized titles and paragraphs. No tuning or automatic change to a product cutoff.
4. Primary test: on same-paper 120-word mention pairs, check detection for Desklib and quick contrast at the 5% separately calibrated operating point, with the effect of normalizing spacing. Compare all methods on common examples, including the earlier portable phrasing option on 120. Estimate 95% paper bootstrap intervals for the effect of spacing and true positive differences. Distinguish positive sensitivity, original alarms and false positive budget violations. Preserve the narrower reading subset even if too small. If reliable, show a role-specific caution and historical counts as empirical context. No claim of disciplinary equivalence. No sentence or caption verdict.
5. Before viewing the actual final scores, select 40 reference windows by article (20 reference-only and 20 with cues, without using any source label for sampling or display) from screened test articles, ordered by SHA-256 of "figure-reading:" + paper. Hide origin, method and selection bucket. Internally assess whether a specific trend, comparison or interpretation is actually expressed and linked to the referenced figure, or only an incidental reference, procedure, visual description or insufficient context is visible. Report uncertainty and limitations for both buckets. No independent human annotation or reuse of these labels for fitting.

## Fine localization within longer body paragraphs

The narrower goal here is locating token groups in partially altered writing. Earlier body screens in this project highlight complete 90–149 word passages. An altered sentence next to original prose can be missed or can envelop a neighboring sentence. This follow-up is specified after the 600-article figure study, before opening the new outcomes. It does not replace the first tests.

1. Use DAGPap24 test papers after excluding all developer IDs, the earlier mixed and ledger selections and every selected paper of the reference-mention study, including all previously excluded papers. Sort by SHA-256 of "quarters:" + official integer paper ID. Reserve 768 for calibration and 1,024 untouched papers for testing, without replacement. Screen whole-paper normalized prose for repeated 18-word spans against earlier fitting/reference materials (temporal_eval.known), and test papers against retained calibration text. Show results before and after removal. Check the new negative control in the complete JATS text of the earlier 2022 temporal group. Its abstract and role extracts have previously been studied. Report this as transfer, not an independent positive test.
2. Use non-overlapping eligible body windows of exactly 120 words with a body reference. To improve on a real baseline, allow 90–149 adjacent body windows as neighbors for the former 2:1:1 statistic, without marking their contents unless they are also 120. Require five exact windows per paper. For ordered contiguous 120-word windows of the same section and kind, introduce additional 120-word inputs starting 30, 60 and 90 words past each window start when the next is eligible. Preserve all original words in order. At the window seam use one space as in concatenating the two existing normalized windows. Keep the input window and target interval separate throughout. Compare (i) the raw score of the containing 120 words, (ii) its 2:1:1 adjacency average, and (iii) a fixed triangular mean of every 120-word score containing each 30-word quarter. Give weights 1,3,3,1 to the first through fourth quarters of each containing window, normalized by the available sum. Each target appears once even at an edge. No pooling between engines. Compare both the portable body expression statistic and Desklib, the only local component to pass the earlier adjacency rule. Reuse the pinned components with no parameter changes. Exclude a paper from the common comparison if an input is clipped or token alignment fails. Track all missing cases.
3. Select one completely original 120-word window per calibration article by minimum SHA-256 of "control:" + paper ID + "-" + window index, then one quarter by the first byte modulo four of SHA-256 of "quarter:" + paper ID + "-" + window index. Use the exact same original sample across methods and a separate order-statistic cutoff for each method at 5% and 1%. No threshold fitting from modified text. Apply that sampling independently to test controls and pure 120-word positives (labels 2/3). Keep skips, disjoint count, AUC, Wilson alert intervals, original alerts per 1,000 original words and empirical whole-paper alert rates. A positive or original target can have neighbors from the other class. Preserve both unchanged and mixed papers. Test only a binary localization task with label 1 excluded and separately accounted for. Stratify the article outcomes by original vs modified source labels, 120-word boundary windows with both labels present, and windows whose application role is figure or introduction. These overlapping views are secondary.
4. Primary endpoint at the 5% budget is token F1 on mixed articles for the new target map against the existing single-window portable statistic and, separately, against the prior Desklib neighbor rule. Recalibrate all methods at identical budgets using the same group. Obtain paired article bootstrap intervals for precision, recall, F1, original token false positives and boundary recall. Correct the F1 lower limit for two tested engines with two-sided family alpha .05. To offer an optional map for either method require at least 400 calibration and 400 test controls, at least 500 test mixed articles, corrected F1 difference lower bound above zero, boundary F1 95% difference lower bound above zero, recall loss at most .01 overall, test original control rate at most .06 with at most .01 increase and at most .01 absolute increase in the original token false-highlight rate on 2022 articles. Print results for all methods. No change to existing defaults, group thresholds, budget meanings, single-window alerts, or scientific checks. Any additional view must report its own denominator, costs, uncertainty and evidence, and be easy to turn off.

## 采样峰谷和区间 · 2026-12-23 UTC 13:28

实现前冻结问题。只比较同图、同面板、同系列数据中能唯一确定的已采样极值和按原文指定的闭区间。至少三个测点，不外推连续曲线、未采样位置、局部峰或显著性。最大或最小值与位置分别核对，支持量纲一致的单位变换。并列、测量区间重叠、模糊限制、缺端点、同句多个量或多个断言无法归属时保留判断。用人工编写的开发题测试指向原句、数值、声明与正确测点的链接。保存初版输出，改错后保留回归题。

另做独立算术迁移。开发题修复完成后才跑。仅使用已取得的三组历史 PMC v1 XML 中 `status=ok` 且摘要哈希相符的文件，按 XML 顺序每篇取第一张合格的正文表格。矩形、至少四行，从左至右取两个通列为常规十进制数字且各列数值互异的列，首列排序，第二列作为响应。先前只看过宽松筛选后的表个数。固定模拟轴为 μs 与 mV，数据按原精度运算，**不表示原文的时间或电压**。每张表十题，由 Python 十进制运算独立出答案。覆盖全域最大及最小、错峰位、错谷值、首三点区间、末三点区间、单位换算、缺失横坐标、并列及误差重叠。每题记录面板与状态，确定结论另查原文定位和数据索引，额外冲突算失败。先锁定开发实现，留存首轮结果，若改动则另列重放。只存坐标出处、算术题编号、状态和索引，不分发原表和正文。这是合成主张的数值压力测试，不能估计真实论文中的解读准确率或图片识别能力。

首轮实现锁定 13:31:48 UTC。这里的哈希指原始 XML 文件的 SHA-256。`lib/extrema.js` 为 `1cacf227973546eea2231c189f52206c76f908dc492766db5b70ba55809810bd`，`lib/figures.js` 为 `c5e98f95dad2c054cd019adf7adc3f080b19831c59324fed550e4fe2ed145d28`。取列的十进制正则为 `-?\d{1,5}(?:\.\d{1,6})?`，负号规范为 ASCII，保留有符号数。若多组发现同一篇只计一次。表号与列号从零起。

## 同题量子论文与读图压力测试 · 2026-12-23 UTC 13:41

**目的与独立性。** 过去四份笔记衍生的引言和图解读全部漏掉。新取同一学科、同一研究对象的原稿和主会话新稿。新稿由本次唯一的 `gpt-6.3-astra` 主会话亲自准备并查看可用图像，不能看作独立作者、第二个生成器或盲评。图像判断只用于制作研究夹具，产品仍只展示图片供人查阅。不得把文献作者列为新英文段落的作者。本测试不调阈值、不参与训练，完整保留失败。

1. **原稿选择。** 重放 Europe PMC 上述早年英语开放论文查询。排除已出现在 physics、strict、temporal 三个候选表中的任一篇、DOI、同次结果重复者。限 2005 至 2021 年、许可标为 CC BY。以 SHA-256(`notes-v1:` + PMCID) 排序，取前 320 个候选，不事后补抽。核对 NLM PMC 第一版许可、PMCID、DOI、撤稿、OCR、主题和 XML 摘要。保留所有候选状态。单独检查归一化正文与已知拟合数据、先前原文中可恢复的连续 18 词重合，排除命中者。相同文章的所有材料成组。发表年份与文献类型是原稿代理，不保证写作历史。公开组件预训练材料未知。
2. **选取同题三联。** 保留有可用摘要、明确引言、非引言中单一图号的英文段落及对应图注的文章。摘要 90 至 260 词。引言取开头，图段按正文顺序取首个有明确所指、至少 120 个可用词且在前 120 词有图号的段落。原图须在该论文 `media_urls` 中有明确同名静态缩略图或原图和可用的 JATS 图注。取第一批至多 40 篇合格论文，图文件缺失、无法安全显示、研究范围不适用、数据不足均列为缺失，抽定后不补。和时间迁移样本分离。只保留引用、记录哈希及本轮新写的段落，原图及原稿只放在本地研究缓存。
3. **写作条件。** 在主会话见到三个目标段落或任何本组分数之前，程序只提供题名、一个非目标的总结或结果材料、相关图和图注。给每篇写独立英文摘要、引言开头和明确提图的解释各一份。每份至少 120 个英文词，摘要建议 120–180 词，解释不限于趋势，可讲被测对象、信号、机制或证据边界。正文中的数值与限定语须能追溯到所见材料，证据不足时保留判断。避免复制连续原句，记录与目标和材料共享的 12 词片段。按篇锁定输出。任何分数揭晓后不重写、不增删、不调整阈值。仅允许在揭晓前补足字数及修正已查出的事实或资料归属问题，记录变动。以真实应用的正文切分另复核，输出仅用于测试，不作新科学事实来源。
4. **实测。** 预先固定 120 个英文词的首窗为三种角色的等长测量，另列完整摘要的真实入口。摘要与正文分别测原有排名和摘要措辞，或对照和正文措辞，以及两个本地分类器。程序采用已有 Physics 5% 和 1% 设置，保留各方法实际可用量、无共同窗口、截断和领域阈值。只比较同一角色中有共同分数的对，报告每组分子分母、95% Wilson 区间、AUC 及按论文配对重采样区间、整篇三个角色中至少一项报警的比率。给出四个方法都漏检的数量和误报数量。先看两个正文角色原稿与新稿的检出差以及有无兼顾误报和召回的现有选项。检出高低不改变本轮应用默认设置。对比 12 词重合的剔除前后与真实原文格式的覆盖，保留样本过少和领域不匹配。

### 30 词定位的校准记录 · 13:44 UTC

`quarter-frozen.json` 于解封前写入，基于 754 篇独立校准原稿，SHA-256 为 `5b1e3592988b4dae00fa0eb7507e2a0403b18c258e5baa217840f07fe57e17da`。357,870 条上下文有 3 条 Desklib 输入截断。各研究继续遵守对应预案。

### 同题新稿锁定 · 14:23 UTC

全部 40 张对应图片取得并由本主会话查看，120 段分别写入。`matched-drafts.json` 的规范 JSON 内容 SHA-256 为 `8c087f5dddfe6890d788713b3eedcb3844788114935cacc9b1e600d3de69eba6`。`matched-lock.json` 同时锁定每篇、图片、选篇和参考设置。逐篇长度检查均通过，未替换样本。现在开始配对和评分。等长指从首个英文词元到第 120 词元的末尾，未达长度的保留缺失。应用入口按单独摘要、引言和 Results 内含图号的实际首窗计算。另给所有首窗及全文词数与可用覆盖。对新稿任一角色与该文任一原稿或所见文字重合 12 词的论文作整篇剔除敏感性分析。

### 应用短窗补测 · 14:26 UTC

以上主分析已经解封。原始 40 篇图解读中 17 段长 150–179 词，应用在均分后将首窗与 60 词设置比较，其中 1 窗未识别到图号。保留 23 对进入同一角色的主结果。另将全部 40 对的图段重走 Results 正文入口，取第一个实际有分数的首窗，按每窗真实参考判定。保留通用短窗与图段长窗的区别，措辞开关在短窗沿用正文对照。检验原稿和同题新稿的实际告警率，不把量纲不同的底层值合在一起计算 AUC，不追加选阈值机会。

## 补充分类组件与新正文验证 · 2026-12-23 14:34 UTC

**ConPara。** 主分析的 40 篇结果已知。为检查此前调研的另一款开放分类组件，按单独实验比较其输出。取 [DeBERTa-ConPara](https://huggingface.co/SES-Lab-OTH/deberta-conpara/tree/a5f896f20f14259cf8a966fa4ae2012bd8d80164) 已训练的分类参数。只使用判别式编码器和两路分类值。无生成、评审或代理。按[原实现](https://github.com/SES-Lab-OTH/deberta-conpara/tree/b6388ca8b95b75c057f5e6dfa3ee5b7c3f92eced)先做字符归一化，再用第一个向量和两层分类头取得「生成」减「人工」的输出差。保留默认阈值、原始两通道和截断。检测过程中不改论文或读者视图。归一化对希腊字母有替换，另存一份只合并空白的敏感性对照。两套路径均用同一批源文本。校准与评分都在这个记录之后，第一批不含测试论文。

- 同一批较早的物理主题原稿用作三种方法的分位校准。采用 `temporal-scores.jsonl.gz` 的 early 组，去掉已知重合，每角色每篇一例，按 80–360 词完整摘要、120 词引言、120 词图段分别计算。对 ConPara（标准与只合并空白）、Desklib、Lukkinen、离线对照和措辞比较同时采用该角色可共同评分的相同原稿，取降序第 floor(预算 × n) 个值（零起算），严格大于。5% 为主，1% 为补充。仅用于此项评测，原应用参考设置保留。对照分类组件可能见过某些原始数据，无法审计其训练过程。
- 按以上阈值独立计算同题稿 3 组等长输入和整摘要、2022 年同期原稿、先前 IDMGSP 成对引言与 quant-ph 子集，以及原有 GEN 的独立生成、结构和语法修改。IDMGSP 和 GEN 沿用已有清理和选择，不因新组件结果更改配对。摘要的等长截段不等同于整摘要。比较新稿检出、原稿误报、AUC、区间、同篇差和方法独有发现。分类默认点另报，不能当等误报比较。对同题稿的探索性结果没有选模资格。

**另一个数据入口。** 仅用 [Benson555/SnapJudge 的数据](https://huggingface.co/datasets/Benson555/SnapJudge/tree/4312515aabf0cea5abf3e89a3f2625e458a9d9b7) 做非商业研究，固定 LaTeX 与 text 两形式下的 validation 和 test。当前版本与[论文](https://arxiv.org/abs/2610.21062)标签版本不同。读取数据标签、论文号和文本，不调用该项目检测器、图像模型、生成模型或在线接口。已看验证集元数据、未遮蔽的长度分布和分组计数。正文、证明分别报告，表格未列入正文任务。数据提供方的润色组没有保证同一编号原稿，按非配对评测。相同论文有多个证明时仅保留按预先固定哈希优先的一个样本，不根据分数、长度或文风选择。具体采样、筛查、门限与确认规则见本记录的后续补充。

**ConPara 锁定。** 14:39 UTC 校准完成。2,131 条原稿无截断，其中摘要 872、引言 647、图段 612。`conpara-thresholds.json` 中 settings 的规范 JSON SHA-256 为 `3b24a7fdec9926f42c781fda0bc4941f51a5ee47d6aa55d72ae8560c752e1b09`。默认点为固定归档内的 2.9423828125。本轮现用档案的生成过程不同于附加独立对照，不混表。

### 正文迁移与公式密集段落 · 2026-12-23 14:41 UTC

以下在初次查看 SnapJudge 的**任何**分数前写入。仅查看数据定义、主键重合、来源标签、未遮蔽的长度分布与各类计数。组件是已测试的 Desklib 和 Lukkinen、旧离线正文对照、120 词正文措辞与一个固定的新统计量。ConPara 另做诊断。不得运行这个数据源的文字、图像或生成模型。

1. **确定单位。** 保留上游 validation 与 test，不读取 train。把两种格式、两个语域和三种标签的文章一起查重。对每个 arXiv 号、格式、prose 或 proof、原稿 0 或润色 1 或生成 2 组合，取 `SHA-256("snap-v1:" + id)` 字典序最小的行，先选后查长度，不补抽。正文与证明分开。按上游编号作同篇配对，只在原稿和生成稿比较中要求同一篇。多段论文不能声称为同一段。润色组按同一语域，和没有任何该语域润色行的原稿论文作非配对比较。另保留同一论文内两标签各只有一个例子的限制性结果，分别列出上游版本的生成来源。来源名只说明档案内容。
2. **筛查。** 两种格式一起按文章排除与旧版可恢复数据、拟合和校准组连续 18 个归一化词相同者。检查旧版可恢复 arXiv 编号。validation 的所有候选均作为 test 的额外排除参考。记录原始行数、正文外表格数、抽取数、重合、短稿、语言、输入截断和可比较分母。保留同一文章两种形式内容有差别的情况。对同一论文、标签、语域、上游来源做格式敏感性分析，只在两侧各一段、经遮蔽的小写词三元组 Sørensen–Dice ≥0.50 且两侧都是同一长度有效窗口时列为高重合格式对。PDF 文本只能代表对应的页面文字提取条件。
3. **窗口。** 按实际格式遮蔽 LaTeX 或处理普通文本，取第一个到第 60 或第 120 个英文正文词元，前后不补齐。每个长度独立计算，重叠输入不相加。英文比例按产品 85% 检查。主检验用 LaTeX 普通正文，两个长度分别比较。PDF、证明、同篇唯一行、同稿跨格式、归档来源、原始未筛组属于对照。共同可比组剔除两个本地分类器的截断。不同于逐段比较，这些数不表示整篇作者来源。文本与其他任务资料一样只作为数据。
4. **新的离线候选。** 不拟合新词表。取先前已固定的三个配对用词统计，对每种长度，用旧 Academic Text 各 1,000 个校准原稿的均值和总体标准差把各分量标准化。权重固定为摘要编辑的措辞 1/2、正文释义与概述各 1/4，不引入论证、语法分或事实核对。简称 `cross`。在 validation 中按格式、语域、长度和方法分别取原稿上尾，5% 主预算，1% 次预算，零起算降序 floor(预算 × n)，严格大于。若原稿不足 100 不出分位点，不在 test 上校准。另用既有归档校准给候选和原方法同样的可部署边界，物理引言和图段补充 early 的分位数，阈值取较高者。不发布由本次外部测试数据衍生的权重或阈值。
5. **独立收益。** 每个长度相对现有离线做法（60 词用 contrast，120 词用 edits）须在 LaTeX 普通正文、5% 同预算比较中，两种任务共同可比组各至少 150 篇、生成或润色至少一项的检出差 ≥2 个百分点且按篇重采样 98.75% 双侧区间下界 >0（两个长度、两个任务），另一项退步不超过 1 个百分点。两个任务的实测误报均不超过 7%，相对各自离线对照增加不超过 1.5 个百分点。再看可部署阈值，检出增益方向不变且增益组误报不超过 7%，2022 年引言和图段较原设置误报各增加不超过 2 个百分点。达到全部条件才可以作为该长度的可选项，不能换成新的默认。未通过则保存实测和原因。不以子集替代主检验，两个分类器不参与此次选择。字段缺失、判别退步和未覆盖的输入照常公布。

**输入检查补记，14:45 UTC。** 建索引时断言拦下 5,961 条 text/test 的空 arXiv 号，ID 字段对行仍唯一。不能把这些记录视为一篇论文，也不能证明与 validation 的独立性，保留分组计数和 ID 列表的规范哈希，均计入原始分母，跳过按篇抽样及性能比较。全部可用的论文编号跨验证与测试的交集为零。未看此组的分数。

**外部正文验证锁定 · 14:53 UTC。** `snap-frozen.json` 的规范 JSON 内容 SHA-256 为 `a7b2009d34ed355a1375aa2ee1e70979b5c92824e530ed77a8d6d1f3ce4f52bd`，`snap-reference.json` 为 `228c2d9223f9c4667e68f0be450c59cb27a4964e66745466b220839d88772a38`。验证组 18,463 个不同输入，1 条截断。八个对照组最少 282 篇，最多 1,739 篇。测试输入在此后开始打分。

### 双轴与曲线身份 · 2026-12-23 15:07 UTC

在图解读案例中发现按同一面板下的物理量名称核对，可能忽略哪一侧用哪个标尺、图例标记以及总体变化中间的短暂反向。新增 36 道虚构开发题（`test/fixtures/figure-keys.json` 解析后紧凑 JSON 的 SHA-256 为 `fe0b78c1438c79f217bf4a515bc3084854f8198ea9781acf4d0eae091d1dc37d`），含文字正确、故意误读和没有足够信息的多种情况。新题已运行初值，保留在 `legend-initial.json`。旧解析器对 JSON 中新增字段忽略，初值运行时把它们作为数据属性附回，旧规则未使用。初值图段核查 `lib/figures.js` 的原始 SHA-256 为 `c5e98f95dad2c054cd019adf7adc3f080b19831c59324fed550e4fe2ed145d28`。各题要求声明个数、面板和状态正确，指定跳转题还考核精确词和按 x 排序的测点下标。初值 15/36 完整通过，状态与面板 17/36、精确词 6/25、曲线或测点 10/25。开发中题面可见。将重放原有两曲线、极值和历史表格，保持原答案，新增能力限于用户提供的结构化数据与文字条件。

### 120 词补充检查 · 2026-12-23 15:16 UTC

`snap-results.json` 已于约 15:11 UTC 首次解封。按此前锁定的条件，120 词通过，60 词的润色任务负对照误报增幅 1.58 个百分点，超过 1.50 的上限。只为完整 120 词正文提供可选的 `cross`。它使用自有归档词表和先前保存的物理主题早年原稿分位点，不从 SnapJudge 引入任何产品阈值、系数或样本。保持默认分数。附加检查在看到上述结果后进行，不能算作独立准入试验。固定旧数据上重新计算过往正文、引言、按图号分组的图解读集合及 40 篇同题实验，保留不可用和不同方法的误报、检出、AUC 与混写定位。正文比较限现有数据中的 120 词确切窗口。角色门限和普通门限分别报告，不再选点、不替代主检验。应用单列明示的数学证明及用户说明来自 PDF 的文字。仅因出现公式不推断文本来源，原文和证据核查继续可用。

### 数值断言和上下文 · 2026-12-23 15:34 UTC

第三轮 42 对句子已经看过，作为开发材料保留。初版 `claims.js` 的 SHA-256 为 `759c97bdcf397e98bb1a037da93e7967b328ec2f57449b5e3b2abe466fc23159`，`science.js` 为 `db4d93208325b4c187fb3a6b829eba17dea469d2266a64d55813efa9497fa9b2`，`quantities.js` 为 `54c9f107f09ac3fb57ca4f69e5ac0d5c68e117440cc8fdd4a10cdf810fb5b415`（工作树原始字节）。本轮约束方法只可标出缺失条件、引导读者检查邻近语句、将证据不足的肯定或否定结论转为待核对。保留数值算术、原有候选、链接和其他判别通道。以免把压低报警误认成科学核查提高，同时公布撤回的真支持或真冲突。

1. 取时间分组中两段年份的全部合格论文，均未进入数值原句对照的前三轮。先前已参与写作来源对照，部分表格也用于数值模拟。主键和 DOI 需与前三轮不交叉，原始 XML 逐篇检查 SHA-256。只检查摘要和正文间能建立具体数值链接的句对。先锁定原算法的全部输出摘要、每个标签的候选数和抽样顺序。按旧结果的 conflict、supported、insufficient 顺序，各取至多 40 篇。每篇至多一对，按 `SHA-256("scope-select:"+key)` 正序取，按 `SHA-256("scope-review:"+key)` 打乱，key 仍是文章编号、连字符和摘要锚点 UTF-16 起点的 SHA-256。不补抽，不按新结果选择。
2. 修订规则及开发题完成并记录代码摘要后才读新句对。呈现仅两句及各自选中的数值。题目顺序不显示来源或软件判断。由唯一开发主会话判断两处数值是否具有相同测量对象、条件和统计口径，支持、冲突、信息不足三选一，并写出理由。范围只到该测量断言。只比较一个数时不能推断全文正确。若还需前后文、隐去的公式或外部知识才能判断，选信息不足。关系、符号、指数、单位或测量身份的定位有明显问题也算不足。两处互不矛盾、但无法从其中一处推出另一处的情况算不足。记录同一人既开发又标注的局限。
3. 以冻结样本逐对报修订前后混淆表、保留率、错误确定数、从确定转为不足的正误数、可见原句锚点及来源摘要。按篇同时给出区间，不外推全体论文的错误率。另在全部旧题上复查旧输出及锚点，再造独立的数值和术语变体区分可判定真冲突、等值和应当保留的情形。保持旧的开发题答案。新材料解封后若再改动，另存结果，不回填第一次读数。

**抽样锁定 · 15:35 UTC。** 1,379 篇中有 873 个摘要量到正文量的具体链接。按上述方法选取 87 对。`context-claims/sample.json` 的规范 JSON 内容 SHA-256 为 `b73f3b3bcd8fba4767934becb2d8a50a90291c1a43f235a1c59a83a0dfedc0dd`。尚未读取所选句对。

**第一次实现锁定 · 15:40 UTC。** 新增 `lib/claim-context.js` 的 SHA-256 为 `038909e8abf11862b0f9ce08427c203570902197cb8a4629f15b1e382d6ad692`，`lib/claims.js` 为 `66a8df41213dc79618b46178dd08bb5424a31badc37d364f4d2c89b115c25a0b`。`test/fixtures/claim-context.json` 为 `a4a43304504c7906cbc3e5b51242063a88ebff376883b65b4472b4d9852d7560`。34 道新开发题从 15 道完整通过到 34 道，原有定量题 31/31。初版有一道额定值题只链接了整句话。修订后仍为未解决，增加了额定值位置，测试脚本也允许未解决提示在精确数值和指定词都链接时通过。各题的目标状态、要求的词、原始输出都保留。原算法未指定的实测链接依然不进入 873 个候选。

**内部标签锁定 · 15:42 UTC。** `context-claims/labels.json` 原始 SHA-256 为 `9ee57495df9be0fdea75e7d1e092d6151bca5e3c795e4bab41c5e3b266cc7c24`。已复核全部 87 对，未查看旧版或新版判定。将来源标识、统计和应用结果解封并逐项核对。

**真实材料缺少已证实冲突的对照 · 15:43 UTC。** 主会话没有把这 87 对中的任一对标成两句即可确认的矛盾。因此另用受控量生成对照。使用频率、时间、长度、磁场、电压、功率、能量和温度八种量。每种从固定种子抽取四个不同整数，以整数千分位移位作已知等值换算，独立于产品单位表。每个数做四个肯定、四个冲突和四个缺条件的题型，共 384 题。题型包含带上下限的比较、另一个样品的干扰读数、预测与实测的区别，以及有意换掉测量条件。对支持和冲突须定位到指定正文数值，另报保留判断的定位表现。这是模板化控制，记录首轮，不用来推断新论文的矛盾检出率。

### 独立光学与器件论文 · 2026-12-23 15:45 UTC

为调查第一版数值核对的退步，新增预先筛选的公开负对照。只查 Europe PMC 中 2012 年至 2022 年 10 月发表的英文 CC BY 论文。按标题分为光学与谐振设备、量子与传感设备。摘要需提到测量或性能词。检索式固定于 `measurement_sources.py`。排除所有已登记 PMC 编号和 DOI、撤稿与非研究文章，两个组按顺序互斥。各组以 `SHA-256("instrument-paper:"+pmcid)` 为序至多取 700 篇。使用 PMC Open Data 第 1 版，核对 ID、版本、许可证与撤回状态。不得按结果补抽。正文与图段的语句和测量条件不可从记录缺失处推断。

1. 对数值链接沿用上批抽样机制与内部两句判断，原始抽样程序采用已冻结的第一版语境检查**之前**的候选和状态。按论文隔离、每类至多 40 篇，先锁定修订算法再读题，前后均不改选。报告新的冲突、支持、证据不足和所有位置变动。对新算法丢失或换链的任务不记通过。只有新的未读材料才能用于后续验证。
2. 另留出可定位摘要、引言和带图号段落的文章，测试证据句和物理机制的阅读问题。使用与评估数值链接不重合的论文，预先固定抽取方式与标注规则。阅读测试与来源检测相互独立。
3. 对来源检测可另用这批早年论文做格式与领域外原稿报警检查。它们不提供新生成稿的阳性证据。各版本的分数在同一批原文上比较，不能据此调整阈值或发布新算法的召回估计。

**检索与条件规则锁定 · 15:54 UTC。** 初查光学目录每页 500 条，合计 2,416 行与报告的 2,415 条不符。未用作清单。保持同一检索式，改用每页 1,000 条并核对每页总数、来源和条目标识的并集，光学 2,415 个唯一记录，器件 2,738 个，与各页声明一致。检索[记录](measurement/search.json)保留完整条件及所选编号摘要。下载与版本校验仍在进行。

第一次语境算法在 87 对中的三分类和原句链接合格数从 59 降至 56，减少 4 个错判但撤回 7 个正确支持，保持原结果不变。重新限定修饰语、同序列表和物理量，保留 `context-claims/updated.json` 的 71/87 与最后的 `context-claims/final.json` 的 73/87，均属于开发回放。当前 `lib/claims.js` 的 SHA-256 为 `6f5eb7212062b5a49fad19d6e64ffa4b5be850103ad9403b79bb67618b355880`，`lib/claim-context.js` 为 `657ec28110ac84c0da171b53ee469415b3aae5ca227be89860f621a083984463`。不再据此修改规则。新一批论文尚未判读。受控题首版把整数 93 个千分单位错误打印成 0.93。保留首次输入和结果 `controls.json`，修正为 0.093 并用原算法复测 `corrected.json`，再测修订版 `shipped.json`。仅此一题输入变化，答案、生成种子和其他各题原样保留。

### 根据研究材料起草的新一轮检查 · 2026-12-23 15:58 UTC

此前 40 篇同题起草实验不再参与独立验收。它显示多数方法对这类新稿有相同盲区。第二轮不追求复现某款商业产品。只问历史同题稿中的封闭词类搭配能否提示这一个开发会话根据研究笔记和图写出的新英文段落。它不能证明谁写过某一个词，不能作为人工智能通用归因。

- **来源。** 只从附加的 1,400 个光学与器件编号中选。先排除用于新一轮数值句对复核的论文。沿用上轮材料抽取方式和前后版本保护。取 120–260 词的完整摘要、至少 120 词的引言和有数字图号、图、图注的正文图段。没有另一段独立笔记不入选。每篇一图。排除相关候选之间及与既有参考、旧版对照和另写样本间连续 18 词的重合。各组按 `SHA-256("instrument-draft:"+pmcid)` 取前 30 篇，不补抽。其余论文不进入起草组。另留 20 篇用于阅读问题。所有图像只由当前经核验的主会话观看，不用其他模型或 OCR。
- **任务。** 只显示题名、另一处不超过 1,700 个字符的笔记、图和图注，不显示原摘要、引言、目标解读或任何评分。每篇各写 3 份英文科研文字，摘要目标 125–175 词，引言开头和图解读各约 125–165 词。三者均须至少有 120 个正文词，图解读在前 120 词引用正确图号。按每组内锁定顺序循环采用同行专业期刊、跨学科物理读者及简明实验报告三个写作要求。适用时说明主要发现、物理机制和边界，区分测量、计算和推断，不编造缺失读数。机检只看长度、图号、编码与完整性。锁定后才比较与原文或笔记的连续 12 词重合，若有则另报整篇剔除的敏感性分析。正文截取开头 120 词，摘要主比较用整篇，三个角色均另报等长 120 词。用虚构或概括文字的任务与已发表于期刊的逐字原文仍可能有差异。
- **统计量。** 在已用的 40 篇同题稿上形成一个共用方向。限定为英语封闭词类和相邻类别组合，跳过数学标记、数字、专名、技术符号和具体实词的身份。利用每篇每角色的成对出现率差和早年材料的中心与离散度，取固定的带收缩的经验差异向量。每个角色用独立的较早论文分位点。禁止将语法、可读性、科学正确性或用户个人风格偏离用作来源分数。算法、门限、代码校验值在查看新文和新结果前确定。**只允许这一个预设统计，不择优。** 原方法使用实际产品 Physics 档，另用相同的较早论文将各方法校到同一预算作主比较。上尾严格大于，5% 主分析，1% 对照。
- **应用门槛。** 逐角色与当前默认离线方法比较，三个角色分别控制。每个角色必须有至少 45 个完整同题对。同预算下新统计量的检出率至少 20%，较默认增加至少 10 个百分点，按论文配对重采样 10,000 次的 98.33% 双侧差值下界大于 0，三类写作要求各至少检出 3 份。同题负对照报警率至多 7%。另外的既有 2022 年负对照中报警率至多 7.5%。新增光学及器件文稿中各角色保留共同可比旧稿不少于 500 篇，排除同题起草组和文本重合，原稿报警率至多 7%，Wilson 95% 上界不高于 9.5%。如达标，也只能显示为**可选的同题起草相似性对照**，与主判定和篇级覆盖分开。任何失败不得迁移到其他长度或只报表现好的情形。另在已有公开跨来源正文记录中检验方向是否一致。无独立起草者、人工复审或真实作者偏好证据。若算法对其他来源失效，明确说明并限制功能范围。
- **整体误报检查。** 所有方法分别报告本次 1,400 个编号的排除数、两类标题的原稿报警、每千词误报窗、不同长度和设备截断。统计采用早年发表原文作为负对照，无法证实每位作者的创作方式。仅已获准的 Desklib 和 Lukkinen 在本地为这批文字打分。文本可在本地缓存生成，发布包只带经授权的来源引用、索引、摘要值、派生统计及本会话撰写的新稿。

**数值定义锁定 · 16:05 UTC。** 未查看本批写作材料、原文和得分。[唯一候选](note-pattern.cjs) SHA-256 `1882f0279520f2c6fc2c5f9df826173ff43e47f40dd513d7ec20a58e52b93650`。[定向与标尺](note-fit.cjs) `63fde32db6a9ab296ccdc48b57f17d6290408b606c267f660555d9702d090857`。[方向](measurement/direction.json) `1a0b15312d2dbed806457889475bb5a1fd3b5897a5b5e812df02ee631991aa90`。[阈值及清单](measurement/calibration.json) `1762a61ae59901520bc5eda147897a94c530633a317556b0a53b360127e89151`。

每百个可用词中，计入词表内单词、词类和紧邻的词类二元组。其余实词统一记为一个类别。跳过代数符号、数字、全大写缩略词及非 ASCII 项，跨越这些项不记相邻关系。按角色减去早年原文均值，除以该组总体方差加 0.25 后的平方根，限于 ±4。保留三组早年原文均出现的 414 项。在前一轮每个角色 40 对上计算新稿减去原稿的差，合并 120 对。以均差除以两倍单位方差加实际差值方差，再乘以出现这一项的早年文稿数除以该数加 40。二元组权重减半，最终方向归一。分数是标准化出现率与该方向的内积。先前 40 对只参与定向，使用所有规定角色，未择优。

摘要 872 篇、引言 647 篇、图段 612 篇早年原文按各方法共同完整、无已知重合的窗口取分位点。原文得分从大到小排序，零起点下标为 floor(n × 预算)，严格大于才报警。2022 年三组对照分别 452、422、322 篇。默认方法为摘要 `rank` 与正文 `contrast`。等长摘要也以同一套完整摘要标尺对照，标记长度迁移。重采样固定种子 20261223，以论文为单位。三组门槛各自评定。仅在对应角色与长度上通过才允许提供该项可选对照。

**读者问题留出 · 16:05 UTC。** 在文献标识已确定且尚未查看新材料时规定。排除 `claim-sample.json` 中选中的全部论文、`assignment.json` 的所有起草论文和任一已知重复项。要求有 80–360 词摘要、120 词引言窗和 120 词图段窗。各组按 SHA-256(`instrument-reading:` + PMCID) 取前 10 篇。沿用早先同一套题，不改变原始分句和回答标准。完整摘要七题依次问研究问题、方法、作用机制、比较基线、定量结果、成立条件、核心结果。引言前八句五题问既有工作、缺口、局限、机制和本文贡献。图段前六句四题问观察、比较、解释和因果主张。只接受在给定段落中直接回答问题的原句，可多选，不完全靠外部推理补足。无答案保留空集。机制要求过程或因果联系，仅有主题或器件名不计。个人标注在代码及待测输出隔离后一次锁定。主表为首条命中率、前三条命中率、无答案时正确保留率。按论文聚类重采样，同时列明净得和净失。未安排独立标注者和真实读者。

**第二组数值判断锁定 · 16:09 UTC。** 1,325 篇提供 2,273 个链接，选中 102 篇各一对。`measurement/claim-sample.json` 的规范内容指纹 `87fa31809df9f3928cdb09634929602e3a9fe8a171f52cfd1adc358f5f397edd`。判读界面只显示序号及两处数值字符串和所在原句。`measurement/claim-labels.json` 文件 SHA-256 为 `4c8170126435b7d7f619a980fa1e47ed05d13447abb807ab30fa8ae78748a0a9`，两份算法代码仍为上述 15:54 锁定的版本。未看过各条算法判定。

**全部起草封存 · 16:33 UTC。** 60 篇 180 段完成后，以 `instrument_lock.py` 锁定，`drafts.json` 的规范指纹为 `54f83d11029073b521ed3bb5293a441db6a674c85d7fdd96b0ff5ce39c469ffa`。图和笔记只在本机呈现，无 OCR。30 篇光学、30 篇器件，三种任务各 20 篇。仅做长度、图号、编码、完整性检查和基于所给材料的写作校正。样本由同一主会话连续起草，语言、长度和篇章结构可能相似。原文目标、重合及所有判分到此仍未显示。除预设主分析外，另列排除材料内部有明显疑点的 5、16、25、34 号的敏感性结果。第 5 篇示意和图注面号相反，第 16 篇随原文文件取得的插图所示分图和图注明显不同，第 25 篇将逆厘米轴称为波长，第 34 篇所给数值计算的最大校正偏差与笔记的文字说法有差异。原样本和预注册规则保持不变。

**应用回放与敏感性 · 16:45 UTC。** 在两组起草对照获准进入可选显示后，按最终应用的段落、分句、偏移、特征与两档阈值回放全部 240 份（60 对 × 2 类）。按源文本与入窗文本的 SHA-256、精确分数及决策逐项比对。额外测试不参与任何准入或参数选择。把每一对合并成含标题的 Markdown，保留全文词序，只在段落中每 12 个空白分隔的项后换行，另加一次不改变正文的 TeX 引用和行内公式，记录两种格式的失配和跳过原因。作为非排他性诊断，另把进入评分的原文和新稿都处理成只留下字母单词的版本，另做只保留共同封闭词项与统一占位符的版本，按原阈值统计分数与警报变化。破坏性处理不进入应用。保留此前全部数据、阈值和失败报告。

**格式回放补充 · 16:47 UTC。** 上一次直接嵌入 TeX 的纯文本未转义百分号。应用按 TeX 语义隐藏注释。6 篇整段缩短到门槛外，另有 5 个分数变化。保留第一次回放及校验，新增测试先把普通百分号转义为 `\%`，检查剩余差异。波浪号在 TeX 中表示受保护空格。两个格式条件都保留相同的行内式和引用。只向用户标出可能意外隐藏后文的位置，不恢复、不评分、不导出注释文字。

**阅读定位对照 · 16:52 UTC。** 原排序保留在 [reading-history.cjs](reading-history.cjs)，文件 SHA-256 为 `ad4288c44e4c4810900601f63a4ee8d866a9e347ea5bdef44d8f6da658e874b3`。新 20 篇的内容索引 `fd5c0290cff2244bb3f82cdef91a70cc3a41692309a4bc4c7cbfb7635f19a59a`，标注范围 `a43cbff66ba37d4cc97e22e1d7275cf6a70621999003536292bf3dbe3ae98a35`。只用此前 30 篇已知问答做开发，包含早先称为 fresh 的 10 篇。新 20 篇共 320 问，先封存候选算法，再看原句标注。只在标注固化后查看基线与候选输出。原始单句和可接受的备选答案保留，不能靠改分句、换题、补文献或看高分句修正标签。
    
- 比较原排序及一个预先锁定候选。重点是首条是否真正回答问题，以及没有明确答案时能否留空。给出配对改对与改错、全体首条或正确保留、可答题首条和前三条、不可答题正确保留的差别。以论文为单位、有放回重采样 10,000 次，种子 20261223，报告两侧 95% 区间。分角色及类别的比较用于定位失败。首条的证据线索应能定位到所选句或该句中的词组，线索定位的程序验收和句子语义是否正确分开报告。
- 作为应用排序的保留条件，新样本首条净增、首三条和正确留空合计不减、机制题首条净增至少 2、每类段落首条下滑不超过 2 题、无答案假链接最多新增净 2 处。任何未通过的规则保留为研究对照。对照不足以证明总体增益时须明确说明，尤其不能把选择原句等同于读者理解。论证和来源检测仍然分开。

**阅读排序封存 · 17:00 UTC。** [定义文件](measurement/reading-methods.json) SHA-256 `f0675d33fd8088ac815d7e537a075a4b3f51f1291a218e52140be64af09ea117`。两种算法、范围、题目和输入清单均已确定，尚未打开 20 篇的留出内容。开发阶段初版首条 292/374，修订后中间版 303/374，排除名词性驱动及增加用词线索限制后的封存版 302/374，正确留空分别为 86、92、93/106。旧排序 268/374 与 92/106。

**阅读标注封存 · 17:02 UTC。** [20 篇的允许答句](measurement/reading-instrument-labels.json) SHA-256 `adce3f1b5703f048d247697cc33f4c73d4a4176c609bf18d7ae1e7b169ab042c`。266 题可答，54 题留空。未预览两种算法在这批文章上的匹配、顺序和分数。按原句可多选，包括示意图中明确描述的结构、工作方式和带条件的因果断言。目标仅是文段中是否有对应原句，不核实图片内容，也不代表这些科学判断成立。

**发布范围核对 · 17:10 UTC。** 保留全部事前结果和分母。补算两件可因口径不同引起误读的量。第一，整摘要的早期标尺仍由 80–360 词决定。对已登记的全部、仅限 120–260 词、其余长度分别计算不动阈值时的报警率和每千词误报，并按两类主题分层。第二，将另来源文字的润色对照恢复到与第十二节相同的“先按论文分组、后按可用性”口径。原迁移压力测试先选出可用文本，再剔除拥有同篇可用润色记录的原稿。对按论文先剔除全部有润色记录的文章后才筛可用性的结果另表展示。另按同一负对照来源统计应用在多个角色同时开放时至少报一次的比例，每篇仅用两个可部署角色的共同原稿。追加核对不用于修改阈值或准入。

**所给材料相互重合 · 17:18 UTC。** 结果公开后的敏感性分析。原始 noOverlap 只排除新稿与笔记或目标共享连续 12 词的样本，三类都无这种重合。另排除所给材料和目标原文本身出现重合的 9 篇，比较所有方法在剩余 51 篇的两个预算、同一标尺和三种角色中的变化，再列同时去除四篇既有材料疑点后的结果。不得据此重新决定图段或任何角色的产品准入。

### 独立物理论文、数值复核和局部修订 · 17:25 UTC

**取样与隔离。** 以早期英文光学、器件及传感器物理研究为对象，使用 Europe PMC 已发表论文元数据和 NLM Open Data 第一版。沿用前次公开获取条件。前两类同查询，追加光电探测、磁阻、压电或谐振测量主题的另一类。先按题名、日期 2012 至 2022 年 10 月底、开放状态、CC BY 和明确量的摘要过滤，排除全部既有物理论文索引上的 PMCID 及 DOI。每类取按 SHA-256(`bench-check:` + PMCID) 排序的前 800 条，若不足则全取。核验元数据、原文许可和哈希。排除不得补抽。首个搜索结果和固定编号保留，遇到不可恢复的网络失败按原编号复核。搜索只传公开词项和公开标识。文件正文、图片及完整句子不上行。

1. 优先用未标注的数值对照。原有算法不再重写，核对比较对象、限定条件、样品和数值之间的关系。要检验的是新界面是否定位出两句话中的关键上下文，区别于三分类判断本身。只能使用原文偏移，禁止把有无特定科研术语转成 AI 信号。检查规则、显示和手工问题在查看新题输出之前确定。每篇仅一对。阴性、误导线索及缺失结果必须展示。
2. 独立保留一组用于写作检测可靠性，抽样时剔除上述论文和已知文本重复。目标是在同篇原稿上分别评估有目的的局部润色、论证重组和保留原句的混写，记录实际被改动的范围。由当前唯一的主会话写作。所有表现归于同一会话的受控对照，和跨来源验证明确区分。既有候选分数和准入标准不变。抽样细则、比较方法和失败标准另行封存。

**成对阅读验收 · 17:27 UTC。** 新资料中只在已发布算法输出的摘要与正文数值对上抽样。按状态从冲突、支持、材料不足依次取 40、45、45 篇，数量不足取全部。每篇仅一次，每层按 SHA-256(`inspect-sample:` + 原链接键) 的顺序。再以 `inspect-blind:` 混排。先封存待测算法、索引、原判定和目标行，再看不含状态、模型提示或文献身份的句对。对每一侧选一个能帮助读者判定是否为同一量的原文词项。优先顺序为造成不可比的对象、条件、统计、范围或方向，明确区分样品的名称，其次是所测物理量。没有能定位的提示词保留缺失。数字本身和单位不能作答案。允许同时按两句做一次内部三分类。程序定位和语义代理分别记录。只以两处提供的信息作判断。所有标注均由同一主会话完成，无外部盲审。

新提示保留两个可读原句，在每一侧最多 8 个英文或数字词项上做附加标记。等预算基准取离该侧目标读数最近的 8 个词项。分词采用 Unicode 字母、数字和内部连字符或斜杠组合，目标数字及单位跳过。以可答两侧的首次成对命中为主，报告按论文重采样 10,000 次的差、95% 区间、净得净失、单侧命中数、无提示数和位置错误。没有足够证据时只展示原句及可点击数值，不能把线索差异升级为科学冲突。启用新增词组提示的条件为可答两侧不少于 60 对，首条成对命中率净增至少 5 个百分点，95% 区间下限大于零，位置错误为零。成对原句和读数功能本身只作定位，不受词组准入与否影响。此测量不代表真实阅读速度或准确率。

**词项定位封存 · 17:34 UTC。** [方法清单](conditions/inspection-methods.json) 的 SHA-256 为 `694a2921eeaac3edad89dd4eb44fdf3ff330a4027138b0115ab99d7135025eae`。基准按目标到备选词的 UTF-16 间距取最近八项，同距选前项。候选用科学量、样品名、条件、统计、方法、比较、对象和其他实词的优先级、距读数的距离、句间共享形式及局部相邻关系，同词根最多一项。旧的 102 对用来调试词类和核对位置，候选共 1,539 个非数字焦点词项，位置错误为零。新文献仍在下载，未查看新题、标记或三类判定。

**局部编辑任务 · 17:37 UTC。** 用上述三类论文每类至多 24 篇、每篇三处。先排除本轮成对阅读样本和已有物理索引。按先前同题试验的 18 个可用词连续重合检查旧材料、同稿重用及候选之间的文本交集，补入上次光学、器件、起草样本。标题只用于分层。按 `local-revision:` + PMCID 的 SHA-256 顺序抽样。同一篇的原稿、变体、图文窗口、衍生版本均在同一组。各主题按次序轮换三种操作，每篇三种各一次。若角色中缺少符合要求的句段，该篇在取样时跳过。为减少因缩短引起的窗口损失，原稿摘要限 130–245 词，另两种文本至少 130 词。图段要求前 120 词包含明确图号和对应图注链接。由原文分句选出整句，选取时首词和末词均在前 110 个可用词内，不看检测结果和题材判断。单句约 14–42 个词，重组取同段相邻两句合计 26–65 词，先按区间中心点离第 60 个词最近排序。同篇优先选择符合条件的第一段图解读。

- **轻度润色**只改一个句子，保持论述顺序，目标是修改少数措辞或语法，能保留原句就不大改。**局部重组**改写前述相邻两句，调整论述顺序或信息分组，不要求仍是两句。**混写**把一个句子改写成便于跨领域科研同行理解的表述，周围原文逐字保留。保留数值、科学限定、引用标识和术语。任务以实际给出的编辑指令分组，同时报告真实改动量、未达要求和与原文相同的案例。禁止依据任何检测器反馈改写或补抽。人工标注、主会话写作和真实作者修改分开记录。本试验没有真实读者或其他起草者参与。
- **只给现稿。** 主分析用整摘要、前 120 词引言和前 120 词图解读，前次固定的共同早期校准 5% 与 1% 标尺。旧稿作负对照。对全部可比方法报告原稿报警与修订稿检出、新增和消失的警报、AUC、字词级的定位结果和无法评估的情况。若一个窗口报警，主比较将整窗计入提示范围。这是窗口粗定位的检验，不能解释为逐词归属概率。以相同原稿词数和标尺计算原稿每千词报警，同时计算修订稿内误圈保留原文的比例。固定标尺之外的均衡切窗差异另列。
- **同时给两版。** 单独测试应用的变化标记和一种按段落保留上下文的新定位方法。目标一是定位作者授权编辑的完整区间，目标二是只找出新增词。前者包括未改动术语，后者按两版最长公共子序列登记，并列出不同优先方向的敏感性分析。算法不能使用试验标注或已知编辑处。计算词元微平均精确率、召回和 F1，另报未改词误圈、编辑类型、篇内配对和运行耗时。这是修改定位，与来源分类完全分开。若在新论文上完整区间 F1 提高至少 0.05、按论文重采样 95% 下界大于零、各角色 F1 不下降超过 0.02，且保留文本误圈率不高于 5%，可单独提供可选区域。保留旧版的逐词差异与搬移判断。每次只能加入一项预设候选。
- **版本间语言对照。** 以真实早年作者改动为负对照，试验旧稿是否额外提供来源信号。只用修订用词的已有统计词表。单独锁定版本变化公式、预处理与标尺后再开始写作。分析公开编辑任务与这一批新编辑，不能用同稿的改动直接证明 AI 使用。历史负对照长度、改幅与来源的不同可能影响结果。

**句子修订语言比较 · 17:40 UTC。** 新的实验仅针对两版均在 14–65 词且内容确有变化的片段。开发阶段只查看历史公开资料格式和样本数。固定统计如下。以现有 `Revision wording` 三表标准化线性权重为基础，每一单词或双词只计出现与否，双词贡献减半。只在两版之一出现的词项，对新增记正、删除记负，权重总和除以两版词项对称差大小与 4 的较大者的平方根。对照方法为新版本自身的 `Revision wording` 原始值。额外做不考虑词义和方向、只用改动比例的诊断。所有阈值由同一批 arXivEdits 早期作者实际修订决定。这是对已有语料的新分析，不能当作全新盲测。

- arXivEdits 各论文先在人工对齐的不同句对中筛去不符合长度、词串无变化、手工一对多或多对一的句对。按 SHA-256(`revision-author-pair:` + 两个句子 ID) 顺序每篇一对。train 作校准，dev 和 test 作作者改动压力测试。按相同 5% 与 1% 预算分别取降序下标 floor(n × 目标) 的分值，严格大于才报警。在后组及正例中筛查与校准组连续 14 词的交集。同稿与版本归在一起。早期论文可能包含翻译和其他编辑。没有可验证的完整生成轨迹，不能把该数据视为绝对真值。
- 对 GEN 中先前预处理保留的八类编辑以及 APT-Eval 的各级操作按同一原稿分层。每篇每类按固定哈希取一份有资格的改稿和其中一处一对一修改，不以分数筛选。与新试验的不同在于，公开数据有文档级操作标签，不能确定每个句子都来自对应处理。现稿方法和修订方法用完全相同的样本。给出与手工对齐的真实作者修改相比较的 AUC、小改与大改的敏感性，及改动量分层或匹配结果。主题差异及专业用词可能构成混淆。
- 新试验的主要问题是在已知编辑区间、无需算法预先猜测修改处时，修订方向能否提供可独立验证的增益。另测应用自动对齐后的可用性。最多三个操作家族。产品准入要求历史作者校准和验证至少各 100 篇，5% 预算下验证报警不超过 7%，每个新操作至少 45 个符合长度的有效样本，至少两类较新版本分数多检出 10 个百分点以上，配对重采样 10,000 次的 98.33% 区间下限大于零，另外一类不得损失超过 3 个百分点。再要求至少一种公开编辑任务检出提高达到 10 个百分点，且不能只在改动比例较大时成立。即便通过也只能做作者选用的独立统计，不允许任何单句归属推断。

**局部编辑封存 · 17:44 UTC。** [方法](conditions/edits-methods.json) 原始 SHA-256 `fae57897739f066d34a84ebfe1f73d7b75011be146a30a0edca5896ef2586798`，[历史分位点](conditions/history-cuts.json) `a8d45c38756d6052786faa361f945271e1ce59c5fe800e105e5d7362c6c891ff`。真实作者校准 344 篇，保留 146 篇供检查。GEN 保留 1,557、APT-Eval 保留 557 个论文与操作组合。看过各部分的格式和数目，尚未查看分数对照及新题。实际抽样另要求选中句段有句末标点。版本区域的唯一候选是将当前版中有实质改动或没有旧句映射的句子取其整句范围，排除纯搬移和已删除部分。正例范围按在原文指定位置执行的文字替换登记，包括本次操作特意保留的词。另按词序最长公共子序列标注新增词，两个并列处理方向都计。两套版本定位均在读取正例范围前计算。来源信号单独计。按角色、按任务分层和总体都以论文为重采样单元。语言任务中的“只用改幅”按 1 减两倍最长公共子序列长度除以两版词数之和计算，对称差中的词项包括未命中权重表的词项。

**成对阅读问题标注封存 · 17:49 UTC。** 1,944 篇合格论文中 3,843 个链接，选择 112 篇。样本记录 SHA-256 `e4e28694c08dfb4d4499771518ac9d4743051b26748d8372cc02a34522a210f5`，标签 `9e2ea0f2ab4ceab42a6de7d365fc769a778cb3dee9b69554189ca4ba4ba77bee`。未查看算法结果及真实身份，每一侧均能找到一个帮助复核的词项。对于同一语句中有多个读数的情况，只判断被标出的两处。若两处指向不同物理量，即使旁边的另一个数可能符合，也判为材料不足。单一内部标注有歧义，不覆盖段落其余信息。
**独立局部编辑封存 · 17:59 UTC。** 由指定主会话为 72 篇各改写三处，九格各 24 例，[内容清单](conditions/edits-seal.json) 的规范化草稿指纹为 `49716011862c0901de4fad1626d99844ce297747a0f02f3fa2cc8631e354e41d`。未运行该试验的任何分类器或查看语言结果。封存前核对数字、图号、语气、词序与编辑要求，部分润色缩小改动幅度，之后不再改写。原文抽取可能丢失上标（如第 34、52、58、60、72 篇）、公式或晶面（如 2、31、63、71）、文献符号和序号。24、51 等表述的物理单位或所指有歧义，保留可见记录，不用于核对物理正确性。第 54 篇摘要与引言有近重复句，同篇配对处理。操作按分句器和任务分配，个别标点残缺、一改多句、原文空白引文残留或删减不作删例依据。
**实际作者修订补查 · 18:03 UTC。** 72 篇局部修改的原预设结果已锁存，保留原有版本算法和准入要求。因指定整句替换与整句标记的目标边界相符，另取已有 arXivEdits test 150 篇 208 个版本对，用全文和实际分句器分别计算词差异与整句提示。仅评估有对齐的现稿句。按手工链接、自动相同链接和其他自动链接的来源分开。原文相同（合并空白后字面一致）优先作未改，多个版本片段相连者另列。主对照有人工作为非相同链接的证据，配合自动标识相同的句子作为保留文，另列全部链接、相邻两句有修订时的未改句和多对多情况。每个词只计一次，按论文成组复核区间。缺失链接不推断新增，公式占位符不补全。这是已用过数据的压力测试，不能替代新盲测，不继续调整该组规则。
### 真正由参与者审改的摘要 · 18:14 UTC

[Process-Oriented Evaluation](https://arxiv.org/abs/2606.15583) 的 [sessions 表](https://huggingface.co/datasets/patrickqdasilva/process-revision-sci-write/tree/653af114a8103cd068f2d95052007fc3d8e99d2e/data)，实验设计见 [Hazra 等](https://arxiv.org/abs/2511.12529)。提交文件 SHA-256 `ebaba519f7904f72d96c8c70cf9ce4538b751d59f4c0425360282273c7cc3dc0`。做过列、缺失、重复和分组计数核对，尚未评分。45 篇计算机科学论文，各有论文摘要和已有机器起草摘要。相同论文和起草组的起稿合并空白后相同。有 891 次编辑，22 次被研究方标记可能另用 AI，另有两次缺提交。**问题只限于经过参与者审改的文稿是否仍呈现起稿来源信号。** 不能解释为人工或机器的写作比例，也不能推断个体行为。无参与者调研数据、原文、逐键操作或参与者标识进入发布包。使用冻结数据，无任何新生成器。

- 只用实际提交版本和初始文本。先排除被标记记录和无文本的记录，不以最后一个键盘状态代替。保留未改动、只改标点和改动量分布，主问题限于确有字词变化的会话。使用应用的 `plain` 和 `abstract` 模式。初稿与终稿均须为完整可评估单一摘要且两类独立组件均未截断。沿用连续 18 个有效词的跨论文、过往材料重合检查，按整篇排除。主样本为两组都存在符合条件的稿件。各起草组内用固定哈希顺序的增广路径分配同一篇的一次提交，每名编辑在主分析最多出现一次。两侧用相同论文，不同编辑。若出现无法匹配的论文，报告其数量，不替换任务。公开先前数据无法审计检测器自身的训练重合。
- 保留此前默认排名、措辞、二者组合、Desklib、Lukkinen 和 120–260 词可用的起草相似性。主要看相同样本的 5% 档，1% 副表。固定 Physics 和共同早期原文两套阈值，起草实验只用后者。对人工起稿和 AI 起稿，分别统计原文、改稿的报警及转移，AUC、分组配对区间、每千词、定位覆盖和无法评价的原因。以论文配对抽样 10,000 次估计变化区间。各会话只表示初稿来源，未观察到作者真正接受的每个词，故不计算逐词作者定位。保留全部无标记的已提交记录及被告知来源、未被告知来源、轻重改动的敏感性分析。后几项仅列描述统计。以单一出处任务和很小的论文数，任何结果均不单独用于选择新产品阈值。
**18:18 UTC · 输入封存。** 908,202 条参考记录，2 篇跨组或过往重合，867 份有效提交，692 份已改词。合并空白后完全相同的 153 份，序列相同但字面不同的 22 份。可评分文本去重后 789 条，输入指纹 `5b9413a864d22ed3c41170f6a88f8ad5193075b81ac5f7779b55fc86eb415a55`。变化强度按一减去大小写归一化的两倍词序最长公共子序列长度与总词数之比，0 视为无字词改动，0 至 10%（含 10%，不含 0）和超过 10% 用于轻重区分。未使用研究方的质量或语言评价。统计中“覆盖”指触发的整篇摘要有效词数占比。
### 参考领域的影响与量子论文摘要 · 18:24 UTC

[GPABench2 说明](https://github.com/liuzey/CheckGPT-v2/tree/7843f674c6d167e4e7baa1dc32b62530a6fa4ee6)与[对照研究](https://arxiv.org/abs/2306.05524)。使用 PHX、CS 的原始表和三项任务的第 1、4 种提示，共 14 个静态 JSON。校验固定提交的 Git 对象摘要和下载字节数，再登记 SHA-256。未取对方程序或权重。查看过字段、大小、第一条的短起始片段和分组计数，两表键 0 涉及的论文先排除。资料为已公开的早期 AI 版本，不能推到今天的生成工具。不得用同一论文选择阈值并同时测试它。

- 两组原表各 50,000 条。以 PHX 首分类恰为 quant-ph 的论文为量子主组，其他明确标为 quant-ph 的交叉稿在主组外，单独统计。其他物理仅用无 quant-ph 的 PHX。CS 只保留 arXiv 号，避开 DOI 分支和不同来源的网页抽取。年份取 arXiv 编号。去除原始资料中同编号、同归一化标题、相同非空原文，不能确定年份者，以及能直接对上过往公开号的记录。按每组编号年月从近到远，月内由 SHA-256(`field-time:` + 编号) 排序，先留出 700 篇较晚稿作时间迁移。其余依 SHA-256(`field-order:` + 编号) 先取 1,600 篇校准、再取 1,400 篇主测试。名额不足不替换。其后，将每个已选论文的原文和六份变体共同执行 18 个连续有效词的跨组、历史参考和不同论文之间的重合检查。命中者整篇剔除，记录数量，不按评分或能否通过筛选补抽。时间组为各组内部相对较晚者，不保证跨主题同年或切点月份完全隔离。
- 校准只用原稿。起草与润色按整摘要，接写另按原稿前半句数（向下取整）加资料中的续写构造成同一篇的混合稿。重建分句器可能和作者不同，不将这种接写对照冒充完整的原始交稿。保留多余引导语和与原稿相同的改稿，不校正拼写、公式、标点。用应用的自动格式及摘要模式，单一 80–360 词可评价摘要进入比较。对每项任务，按编号和任务固定哈希选一个提示，独立于长度和分数。两种提示另外逐一复核。不能解析、被截断或缺少可比原文逐项记录。所有比较使用共同可评估的稿件。不得将同稿的多个任务或多个提示重复计数为独立论文。
- 在校准组内固定 5% 和 1% 预算，取原稿分数从高到低的第 floor((n+1)×预算) 名，按 1 起算，严格大于才触发，等价于保守的有限样本尾部排名。若可取名次小于 1，保留判断。记录原 Physics、档案、三领域合并校准与分领域校准表现。对有效的量子、其他物理和计算机科学材料分别估计原稿误报、变体检出、变化、AUC、每千词、稿件覆盖和未评估原因。主要比较对象是现有“排名加措辞”的分领域标尺，旧 Physics 为产品基线。其他信号分别报告，不能根据测试结果投票或改配权重。保留全部失败组。额外检查在近期人审表上的阈值表现，只能用作已知风险的再分析。
- **新参照只允许独立可选显示。** 只评价分领域排名加措辞。要求该组校准、主测试可用原文各至少 800，时间组至少 300。两个测试组在 5% 预算的误报不得超过 7%，且在 1% 档不得超过 3%。以下两条中至少一条同时成立。其一，主组两项任务的检出均提高不少于 10 个百分点，经按论文重采样 10,000 次的 98.33% 区间下界为正，余下任务不得降低超过 3 个百分点，且时间组同两项均有提高。其二，主组原稿误报减少至少 3 个百分点，配对 98.33% 区间上界小于零，三项任务检出各自降低不超过 8 个百分点，时间组误报也降低。原证据和分数保留，即使通过，也不能改变用户默认阈值或根据文本自动猜测学科。上述研究只能核验已知重合与这些归档材料，独立分类器的预训练数据、时间外推和人员验证仍不可核实。
**18:29 UTC · 样本冻结。** [选择记录](fields/selection.json) SHA-256 `d50e523b20d8e6f8a95478fc8c392fb28aa329ab322589ab6e05d440a3287786`。共 11,100 篇，77,700 个候选记录，另查 908,991 个已用文本。与先前共有成串文字的 148 篇，候选之间重复 1,791 篇，两类并集 1,917 篇。剩余 9,183 篇。每项任务的首选提示由 SHA-256(`field-prompt:` + 论文匿名键 + `:` + 任务名) 首个十六进制位是否小于 8 决定，低取 1，高取 4，任务名 write、complete、polish。GPABench2 同一主题内部可能存在提示模板重用，整篇移除也可能排除有代表性的改写。所有覆盖率、拒绝条件、两类重复的交集均保留。另以不重复原文分别检验两种提示。算法门槛只看预指定提示，时间组只要满足相同两类任务的方向检查，不根据结果挑选提示。
**完整输入核对。** 40,167 份候选中 509 份章节结构不符、807 份不在单摘要长度范围、4 份不能按整句取前半。评分前保留 38,847 份。发现若干接写记录的开头 12 词重复原稿开头。保留原稿与全部可评价接写，事后敏感性表去掉这些记录，单列差异。不以补充表作决策。初次登记准入门槛中的三项性能均以各自可比的原稿和改稿为分母，领域误报率与差值使用该领域所有完整可比原稿，避免以某个提示恰好能否过长度限制筛选负控制。主要 AUC 配对区间用 2,000 次论文重采样，检出和原稿报警变化用 10,000 次，包括 98.33% 区间。

### 科研正文按整段阅读 · 2026-12-23 19:00 UTC

**来源与问题。** [SciDet-Bench](https://github.com/SpeedAI-Lab/SciDet-Bench)，[数据版本](https://huggingface.co/datasets/SpeedAI-Lab/SciDet-Bench/tree/5f0b7d0b1d38952e49c08f0d8fdbfd4575c04187/data)，[论文](https://arxiv.org/abs/2612.35160)。在项目页面看过研究者对若干独立分类器的整段汇总，知道 Desklib 对按笔记起草和直接改写较弱。未在本机对这些材料打分。只用原始样本的段落、分组键和来源标记。论文数 292，1,000 个原段和 31,997 个已有生成段。四类任务为直接改写、要点扩写、给定第一句续写和只给主题起草。续写不带原句。8 组生成来源只作为已经发布的标签。另有 189,428 段再经程序改写的结果。本试验**不运行**任何起草或改写软件。

1. 每个 arXiv 号归为一组。将 292 个编号按 SHA-256(`paragraph-split:` + 小写编号) 排序，前 117 篇作校准，余 175 篇作主测，全程不得补抽。核对直接历史编号以及 GPABench2 曾抽中的编号。按 18 个连续有效词核对原稿和全部一次生成版本之间以及它们与早期评测材料的重合，按整篇排除。所有生成版本，含二次改写，只用于测试，绝不用于构建标尺。二次改写另核对与校准原稿的重合，有直接重复的该篇二次改写全部排除。报告自然相同的提示模板所造成的资料筛选影响。可核对的重合范围有限，特别是无法审计分类组件的训练重合。
2. 只给判别过程可见文字，章节标签用来分层。研究单位为一段完整可评价的英文科研正文。用应用的自动格式，单段，90–360 有效词，不含摘要、显式证明、图注和分节。完整读法取段首至段末的可见正文。短窗对照使用同段单独放入应用后的所有普通正文窗口，每个词计一次，阈值按每段最高值校准。比较在共同可评价的稿件上完成，原段和变体均须完整、两种本地分类器均未截断。保留数值图号、实际解读线索、章节、学科、两轮处理、不同生成组、原稿与变体都可比且长度变化不超过 10% 等分组。图号按原稿和双方均有两种口径。解读线索沿用前一轮图解读研究同句内的趋势、比较或解释词表。一个有图号的原稿衍生出的新稿可能不再涉及该图，尤其是续写和只给主题起草。无原图定位真值，不能用这个对照确认新稿读懂了图。
3. 一次生成主测全部候选。二次改写只取直接改写、要点扩写两类全部可取的同稿变体，登记六个二次版本全都可比较的共同材料及缺项，先按论文分配后按任务确定，不按检测器分数挑选。每段内一个分类器的所有位置一次计数。存分数时可对完全相同的输入去重。跨生成来源只报描述性差异。给出输入和可评估比例、原稿报警、每千词、任务检出、AUC、Wilson 区间和按论文整组配对抽样的区间。重复版本的区间使用论文分组。完整重抽样的分母包括多段原文，不能解释成多篇论文。改变段落切分可能改变结果。
4. **预设唯一产品候选**为独立可选的 Desklib 整段读法。基线为相同组件在该段实际分窗的最高原始分。比较整段 Lukkinen、离线修订措辞整体与分窗、既有正文对照等，但不根据这些结果另选候选。修订措辞在非 120 词处只作实验性外推。无新生成器、不训练新模型，不将语言或科学缺陷纳入来源信号。计分同上，沿用有限样本严格上尾名次与 5%、1% 预算。以原稿整体校准，不利用测试任务、论文分类、章节或生成来源。原有 Physics 按窗决策另外单列。主目标为直接改写与按笔记起草合并，以对应变体可比的稿数为分母。保证成对方法使用相同原稿和可比变体，汇总以每个合格变体一票，另以每篇论文等重检验。论文整组重复抽样 10,000 次估计比率与检出率差，AUC 使用 2,000 次或等价的论文间成对胜率矩阵，保留校准阈值。用固定种子 20261223。
5. **启用条件**只看一次生成，校准和主测可比原稿各至少 250 段和 70 篇。主测观察到的整段警报率在 5% 档不超过 7%，1% 档不超过 3%，并且 5% 档相对按窗最高值实际原稿报警至多多 2 个百分点。主目标检出率提升至少 5 个百分点，95% 论文配对区间下端大于零，等篇权和单项任务的提升也都为正，其他两个任务各自降幅不超过 3 个百分点。主目标引言和带数字图号两组各至少有 20 篇，两组检出都不下降，原稿报警均不超过 10%。不管是否通过均保留原有读法。没有通过时不把任何整段来源分数加入产品。该试验只测段落来源信号，不用整段标签估算逐词定位。

**19:04 UTC · 原文和分窗输入已封存。** 初筛 [panel.json](paragraphs/panel.json) SHA-256 `a8c372cbe6b2dc56033e9a14681d108eb762f0a06a7a461e19787fcc812419a5`，956,960 条前期资料。排除 3 篇校准和 2 篇主测，留下 114 和 173 篇。二次改写在预留任务内共 58,410 份，与校准原稿无连续 18 词重合。评分前 79,063 条原稿和变体中过滤掉不合标准的版本，校准/主测原稿剩 345/592 段，一次生成 18,321，二次改写 45,526。每个段落按原稿和变体各自的真实词数分窗。测试一臂保留多段取自同一篇论文的情况。完整段落、实际分窗去重后共 129,297 条，[清单](paragraphs/inputs.json)内顺序 SHA-256 `ae87db386656951b2328eee424ceefb71cacbb5d10322f60e2e7bce0f4e0e884`。每个组件回传的 margin 和原始通道均重新核算。应用基线的“不带额外校准”使用这一段的全部窗口在既有 Physics 线是否任一触发。主比较按预设对段内最高分另行校准。

### “提图”和“读图”的区别 · 2026-12-23 19:11 UTC

目标为给作者定位正文解释图示证据的句子。此试验跟来源分类独立，标签、词表和结果不得进入来源分数、筛选或准入决定。选入上面主测中有编号图、评分前合格的全部 129 个原段。以整篇 SHA-256(`reading-role:` + 已匿名论文键) 排序，前 37 篇 66 段构造规则，另外 37 篇 63 段待测。两部分各按 SHA-256(`reading-role:` + 段摘要) 排序。顺序段摘要逐条加换行后哈希分别为 `47c17f83ff605d74b688c274b67019d8eb0a39bba6bbece7c6e499bfff94efff` 和 `e02e05448f1277032b4568abe63b798305b19d315f7bd14ce4ea18813a988c36`。曾查看一个样本的元数据和词表命中，没有阅读原句和分数。只给当前主会话看原段，手工标注首个足够判据的文字位置和简短释义，隐藏预测及词表命中结果。开发集先读，封存程序后再读测试集。单次主会话也是开发者，非独立或真实用户盲评。

- R 代表明确引用本段某幅图来陈述观察到的特征、比较、定量结果、趋势、缺失、机制解释或推断。既包括数据图也包括示例可见的具体特征。必须有可判断的结果或可解释的关系。“图中两条曲线在阈值以上重合”计入。允许上文陈述、下文指图，也允许反过来，二者必须有明确联系。
- M 代表只提及、索引或设定，包括装置、流程、示意、哪些量被画出、看图可知详情的引导句，以及图外独立的理论判断。只有介绍图中画的是何物、坐标或编码方式不计。U 代表残缺、指代不清或难以确认是否和图有直接联系。整段只要有一处明确解读即 R。标注 R 时位置锚定承载结论的第一句，M/U 锚定第一次提图。位置使用原文唯一连续片段确定的 UTF-16 范围并保留片段摘要，发行不带原段和摘录。
- 主要评价是 R 对 M，U 单列。另按 U 全为正或全为负报告敏感性。比较现有同句词表、看到编号就算和新程序。逐段列命中、漏报、误报、精确率、召回率、F1，按论文抽样 10,000 次给 95% 差值区间。仅 R 考核能否在至多两条提示内覆盖标注结论锚点。要在默认界面自动提示，新规则在主测上至少有 20 个 R 和 10 个 M，精确率至少 0.8，F1 高于同句词表至少 0.10，锚点召回至少 0.5。否则只作主动展开的实验性线索或保留研究结果。任何情况下均不判定原图是否支持该结论。
**19:21 UTC · 图解读程序封存。** [开发标注](paragraphs/reading-dev.json) 哈希 `b29bcc20fca1d573a54b68f36a26922431b16f368a97ed0cf1e457bb0df2e2b5`。初版开发集找到 44/46 个 R，误指 2/20 个 M。改进设定、结果与比较对象的区分，处理跨句位置并完成 6 个独立的功能样例。最终 [开发预测](paragraphs/reading-dev-rows.json) 哈希 `227842c0ab6e882164449f0ffd8edd216487f30331c1ca815e73c49d61852fa6`，[程序](../../lib/figure-reading.js) 哈希 `ad42d36b01b53220d683ecacb8bf626f7a58957986b3182d4f0358ab51a752f5`。测试集不再用于程序调整。候选覆盖指句子范围完整包含标注锚点。同句词表和只看图号均按文内顺序取最多两句。选择正文和核对来源时会检查自动识别的引用，并未向人工判读显示候选位置。

### 同一图段是否值得调用两个分类组件 · 2026-12-23 19:30 UTC

**形成假设的材料。** 在第六节已看过的 600 对旧图段，取 1,373 个旧校准原段的上尾名次。按 5% 档的严格上尾规则在它们本身定界，Desklib、Lukkinen、修订措辞三个单独方法检出 165、135、108。将这三者按二二组合，等权负对数名次和分别检出 222、174、186，三者合用 233。组合很容易多报，尤其在 AnaFig 281 份独立专家摘要上，两分类器合用误指 193 份，超过两个单独分数的 153 和 155。粗查只有 6 份有数字图号。早期物理带图号样本也出现 41/514 误指。将同一原稿预算用于早期物理，取两者较严的界，双分类器的原稿 / 改写变为 21 / 186，Desklib 为 38 / 165。旧试验不同的次序统计量定义原样保留。以上均是开发观察。

**预先固定一次正式机会。** 需要两种分类组件的独立贡献，选双分类器作为唯一合并候选。以旧图段校准 1,373 份原稿为固定参照，两个通道各算 `t = 1 + 参照分大于等于当前原始 margin 的个数`，按 `−t₁ × t₂` 排序，等价于两个上尾比例的负对数之和，保持整数比较，避免计算微差。没有独立性或概率解释。比较同一批窗口上的任一个组件、正文对照、修订措辞。其余组合只作描述，不能临时替代主选。在图解读的词句、标点整理、学科、图表正确性方面不做任何预测加分。

1. [DAGPap24](https://github.com/ChamezopoulosSavvas/DAGPap24) 发布的 20,000 个测试编号去掉开发编号、已有混写、词表、图段与四分窗研究用过的编号，余 4,899。按 SHA-256(`dual-figure:` + 整数编号的十进制) 排序，前 1,280 个用于定界，余 3,619 个主测。重复现有应用的真实窗口，不补取。只接收恰为 120 个有效词，完整含明确数字图号，排除图注开头的普通正文。每篇每种类型取哈希 `evidence:编号-窗口索引` 最小者。原稿全部标记 0，改写全部标记 2，组内两类兼有者形成主测。按同句词表有无解读线索作为二级子组。保留所有纯窗及混窗计算定位。排除与前期样本以及不同候选论文之间有 18 连续规范词重合的整篇。前期资料由整段研究同一序列和其新增全部评分输入组成。不使用论文标题、图号内容、科学表达检查或人工标注改变来源分数。无 DOI 时只能按资料编号和可核对文本作隔离。
2. 所有方法共用未被任一分类组件截断的输入。分别在新校准论文的原稿和现有 temporal early 组符合数字图号要求的 120 词原稿取 `floor((n+1) × α)` 大排名，严格超出才报。两者取严，α 为 5%、1%。另列只用新校准组的效果。以原始输入为主，再用仅收紧标点空格、保留相同词序的版本重复整体校准和主测（含旧排名材料和 early），任何一侧改变分词都剔除。旧参考只需旧试验共同的完整原稿。主测不借用其已观察结果。另对本地已有的 strict、verified、temporal later、measurement 论文和 AnaFig、SciDet-Bench 原稿、直接改写、笔记实测原始输入下迁移。分别报告符合编号条件、独立摘要和未分入任何条件的原稿。主测打开前固定输入及哈希，不根据评分改抽、删人或补例。
3. 主测报告配对 AUC、各自实际原稿报警和检出、每千词、Wilson 95% 区间、变化和整篇配对区间。配对重采样 10,000 次，AUC 2,000 次，种子 20261223。对两个组件的检出差同时给 97.5% 区间。相同预算下比较原稿误报，包括只出现一类的论文。另列 120 词整窗作为定位区域时，所有符合条件窗口中原稿与标签 2 词的精确率、召回率和 F1。混有其他来源的窗单列，不当作全原稿。旧专家摘要和旧物理窗口均已见，不作新盲测。文本集合范围与检测组件的训练泄漏无法完全排除。
4. **候选准入**。只作为作者主动选择的论文内数字图号正文第二意见，不替代默认分数，不用于单独图注、独立图像摘要或所有图段。两套定界原稿各至少 300 篇，主测配对至少 250 篇。5% 档主测的配对原稿和全部原稿报警都不超过 7%，1% 档均不超过 3%。合并候选相对任一单一组件，5% 档检出均增加至少 3 个百分点，配对 97.5% 区间下界都大于零，AUC 均提高，整理标点后两项检出增益均为正。主测 5% 原稿报警相对报警较高的组件至多多 1 个百分点。解读线索组至少 80 篇且合并检出未低于任何单组件。旧物理非定界的任意成组材料（至少 100 篇）实际报警不得超过 8%，SciDet-Bench 对同样条件的原稿若至少有 30 段则不得超过 10%。已观察的 AnaFig 单独列失效案例，不允许将独立图解当作这个适用域。没通过则不接入合并读法，所有已有独立通道继续可用。不会因为任务完成时限、外部组件速度、样本不足或未见收益放宽要求。
**19:37 UTC · 图段评分输入封存。** 提取脚本第一次校验误将两个上游分组视为互斥，随即停止。对照前期记录，核实开发 5,000 个编号及原文均在测试文件内，并按方案全部排除。4,899 个剩余候选中的 41,164 个编号图窗与 1,086,257 条既有输入核对，排除定界 6 篇、主测 17 篇。原始和标点整理版均未改变分词。评分前可用校准原稿 1,129 篇，主测 3,232 篇有纯原稿，485 篇有对应纯改写，204 篇两侧均有图解读用词。额外历史对照的有效可见 120 词按纯文本再输入一次应用确认数字图号，旧 1,373 份原稿按原先研究资格。按适用范围内独立窗口统计新论文和 SciDet-Bench 迁移，各行另报文章数。图像摘要只 6/281 符合编号条件，单列全部和未匹配结果。[筛选](dual/screening.json) SHA-256 `a3f6a90cded49f8c4d3d7883fcad8c5bd4acd5fa8cc5548d0a36c348872961ce`，去重后 [86,905 个评分输入](dual/inputs.json) 的指纹为 `430f3448ed57c09dbebf03e7939c2cdbebb98d3ce590ca9707ec0239be49168f`。

**2026-12-23 19:53 UTC · 在两路分数汇合前补设诊断，不改变任何入选标准。** 额外报告固定界值下，组合与两个组件的 AUC 差和 0/2 标签定位的论文成组区间。对有纯原稿窗口的测试论文，另计算扫描全部纯原稿窗口时每篇至少报警一次的比例。把与旧校准 1,373 篇完全相同的输入重新评分与旧记录按哈希对齐，报告原始浮点差和跨界次数。这三项用于识别单窗口之外的风险，不能用来另选组合或调整界值。

### 两稿之间的改动落点与复核顺序 · 2026-12-23 20:10 UTC

**目标与资料。** 仅当用户主动提供两个版本。用 [arXivEdits](https://github.com/chaojiang06/arXivEdits/tree/113913d68522c1c8428d8e191d5c9bed633da6ce/data/edits) 另发的人工意图数据，[定义见论文表 2](https://aclanthology.org/2022.emnlp-main.641/)。600 个训练句对、200 个开发句对、200 个测试句对，论文编号分别 248、46、69，交集为空。此前的全文对齐检验包含相同论文，证据的新增部分是此前未用于开发的改动与意图标注。不能说是完全新论文。没有调用资料附带的语言模型。记录日期早不等于可判定人类身份。单次改动只用于版本复核，不进入 AI 评分。

1. 输入两侧原句。字符位置使用原句中的 UTF-16 偏移。按资料的空白词序将人工左闭右开范围分别投到旧稿和新稿。以 `edits-combination-0` 为主，空标注、异常索引及多种标注情况登记列出。主比较仅保留两边均非空且第一种标注范围合法的记录。原标注涵盖的范围可能包含保留词，与逐词差异并不完全相同。诊断数字、否定、引文、公式、实验类型的显式变更只提示复核，不能推断科学意义必然改变。真实改动有宏和公式占位符，不能据此证明能认出任意物理记号。
2. 主评测按官方人工对齐句对运行，不传入任何元数据。另运行产品默认对齐，单列恰能重建一个修订对的覆盖和结果。比较已有仅标新稿草稿词的算法、两侧各自按旧算法找词，以及双侧逐词对齐。微平均统计更改标注相交的词，报告精确率、召回、F1。旧稿纯删除单列。手工给出的范围只用在事后测量。双侧定位允许用户核对原始增删，出现超过计算预算、无法确定关联时保留整句和未分析状态，每个跳转必须准确且可追溯。
3. 排序目标为一个句对是否至少有一个 `Content` 项。其定义侧重较大事实增删和科学内容更新。其他意图含措辞准确化，不能宣传为事实未变。基线为当前 `sensitive` 是否触发，以及两侧改变词元数的较大者（对 `parts` 结果只算含字母数字的新增或删除）。训练材料用于设计评分，开发集只检查一次后冻结，不做深度学习、不保存语料原句。候选只用改变词在句中的分布、连续程度和限定词、功能词等明示线索排序，分值无概率含义。不得将句对编号、论文、类型标签、上下游难度或改句所属角色当成信号。比较 AUC、相同前 20% 复核量下的精确率和召回（边界同分按比例分配）。按论文成组、固定种子 20261223，10,000 次对齐重采样比较 AUC。产品只在提供两版后显示排序，所有改动都保留。
4. **排序准入。** 至少 150 个测试句对、40 篇论文，两个类别各至少 35 对。新版 AUC 必须较 `sensitive` 提高 0.10 以上，较改变词元数提高至少 0.03，且后者差值的双侧 95% 区间下界大于零。前 20% 的内容命中数不得低于两项基线，产品匹配到的单句子集至少 80 对，AUC 不得低于词数法。若未通过不接入这个排序。双侧原文对照作为实改位置查看独立于意图排序，须经过来源对齐和编辑后过期保护。

**2026-12-23 20:15 UTC · 版本候选封存。** 训练 595 个有标注句对。首版去掉常见词并累计变化后，AUC 0.857，按词数已有 0.915。短物理名称替换与调序造成混淆。仅在训练集检查三种词元权重及连续与净改动等汇总，确定不计另一句含有的相同简化词形，常见功能词权重 1/4，其余词 1。每个连续改动取增删词权重较大的一侧，选最大一处，再加整句各侧权重总数中较高者，加两侧总数差的绝对值的一半。训练 AUC 0.927。官方开发集 198 对，词数基线 0.951，新方法 0.968，差的论文区间跨零，不再调整。[冻结文件](intent/frozen.json) SHA-256 `5d6c9274b395f275ea661e301c3f054a607fec5c967db502e2762cb95cfe7f7e`。获准入前不改变排序。样本中的第一套标注为空时按缺失排除，即使有后续备选标注也不递补。复核词数为可比记录数乘 0.20 向下取整。

### 数值冲突是否比较了同一观测

**2026-12-23 20:25 UTC 预设。** 原规则在先前开发样本中过多依赖“没有明显差异”，难以确认两处确实指向同一器件、测量或统计量。仅对既有的 `abstract-value` 潜在冲突做二次核对。增加观察对象缺少正面证据、两句有不同的额外线索或存在更接近读数时的“材料不足”提示。显示两个原句、选中值、核验理由和原判断，保留数值关系，不能直接改成支持、换数或改写。既有支持和材料不足均不升级。独立于写作来源与可理解性分数。

**原稿样本。** [Europe PMC 检索](https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=TITLE%3Aqubit&format=json)与 [NLM PMC 公开文档](https://pmc.ncbi.nlm.nih.gov/tools/cloud/)，沿用早期数值组发表时间与 CC BY 条件。保留此前光学和器件检索中的剩余记录，另外检索发光、激光与电子器件。每组按固定散列取至多 850，PMC 与 DOI 不得与此前同源研究重叠。版本一公开 JATS 及许可、撤稿状态、可读取范围按固定索引。仅使用正常解出的正文，排除原因单列。查看新候选输出或人工标注之前冻结方法。按旧应用的三类判断分层，依次各至多 65 个潜在冲突、90 个数值支持及 35 个材料不足。每篇一题，按散列选取，换序后提交开发主会话查看。人工只看两句和各自标出的一个数，记录支持、冲突、材料不足及主要理由。认定同一对象、条件和量且数值矛盾才判冲突，界限、约数、单位、重复数、样品、方法、统计量或相关范围无法辨认时判材料不足。标注者也是开发者，非独立专家盲审。

**正例压力。** 另在已判为支持、原先程序也判为支持、两侧原文读数完全相同且为单一准确正数、没有明显范围或估计词的每一对上，按预设数字变换制造单点不一致。只改摘要选中读数的第一个非零有效数字（大于 1 减一，1 改 2，其余符号、单位和位宽不变）。不编辑保存的原文或索引。重新走全文检索，记录因新数值带来的链接与判断变化。此为模拟的文本差异，没有缜密核实实验事实。全部符合条件的题目均计入分母，输出配错的正文不算命中；只看匹配成功的结果单列。另检验当前构造的数值、上下文对照，不能因收紧而撤掉其中正确的明确冲突。

**准入。** 原稿至少 25 对被提示冲突，至少 20 对按两句判断不足。在固定原稿样本上，三分类正确率提高至少 5 个百分点，差值的论文配对 95% 区间下界大于零，原误报冲突至少减半。已确认的真实冲突最多损失一例。所有原程序做对的构造冲突均保持正确。模拟冲突至少 25 例被原办法正确定位并报冲突，新方法保留其中至少 65%，同时原稿误报比例减少量须超过模拟检出损失比例。保留所有链接和方向，位置错误为零。若未通过，不启用新判决；仍可在原稿中提供局部对照供复核。另列无条件撤回所有冲突的极端对照，以检验是否只是通过放弃判断获得表面提升。配对区间按原稿分层、每层内有放回重抽论文 10,000 次，种子 20261223，双侧百分位。单组二项采用 Wilson。样本已按旧状态富集，不推算整篇实际误报率。图表、全文事实和 AI 归属均不在本试验验收范围内。

**20:31 UTC · 核对程序封存。** [方法摘要](observations/method.json)的 SHA-256 为 `890e8eda4a7d1a36459c8e41e836ff5d791d450d9363b98116016225ea0d4798`。采集新公开原文在后台执行，未运行新组的句对提取或查看其中任何人工问题。程序仅使用同句的近距离词、相同标识符、研究对象或方法差异、备选读数、不等式和旁侧数值。首版在旧开发组撤回 24/31 个冲突误报，增加改型线索后，误删过两个模拟冲突。把线索限定在同一分句、要求附带读数双方均未匹配之后，旧组撤回 29/31 个冲突误报。未撤回的错误包括器件研究的第 96 对（天线增益及参照未确认）和条件研究的第 48 对（结构和两类光纤）。原来识别的一例原文冲突保留。44 个改数案例中原判决和新判决都只找到 22 个相同的正文证据并报冲突。13 个明确构造冲突不变。上述旧组使用过答案，仅作为开发数据。新组按同一实现和既定准入标准评测。

### 保留相邻原段的笔记起草检验

**2026-12-23 20:35 UTC · 看测试结果之前。** 资料为 [AI Research Paper Provenance v3](https://huggingface.co/datasets/woog/ai-paper-provenance-v3/tree/98ca42d9ff340d8a8fddba50e880a8528aafecf2)，按发布者的 `fresh_passages` 划分。只读已存文本、分组与替换边界。不使用其生成、质量审阅、分词器或模型服务。历史生成文本不能视为本研发过程调用过生成模型。来源权利分属论文及存量输出提供方，[使用边界](https://huggingface.co/datasets/woog/ai-paper-provenance-v3/blob/98ca42d9ff340d8a8fddba50e880a8528aafecf2/LICENSE.md)。仅随附重新取得公开表格的指令、位置统计和摘要。文档提供的质量标记不作为主分析的过滤或输入。原段落来自计算机科学会议论文，存在 PDF 提取差异，作者未确认写作方法。目标全部放在第二段，结果必须避免利用位置这一捷径。

1. 依照固定论文划分 1,170 / 390 / 390，每篇有五次单段起草，与相同邻段的原稿对应。核对人名的规范化值、题名、论文号和 PDF 散列跨划分重合情况；对同名身份歧义单列。按整篇排除归一题名、PDF、论文号跨组重复，以及与早期基准或本次其他论文连续 18 词重叠者。不能恢复其他数据的全部底稿与作者。另在所有原始分组上报告敏感性。先检查码点范围、相同前后段、五次配对、所有检测输入的位置与顺序。全文、旧版和替换文本在本地缓存中处理。分数不能访问段号、段首段尾位置、题目、年份、作者、质量标记或生成信息。与另外两段比较时两段等权，必须确认交换三段顺序不改变任何一段的分数。
2. 新实验关注只看当前稿能否识别起草段。每段套用相同正文清洗和分段。主比较只取原段、替换段和两个邻段均为单一可读正常正文且各有 45–360 分析词、两组件均未截断的完整组。次要压力表保留不能形成有效三段复核的缺失。对照为现有正文对照、修订用词和两个获授权评分组件针对相同整段给出的原始分数。比较候选使用科研修订与起草样本中可解释的词语分布或相邻用词组合，通用语法结构以及与另两段的差异。无需外部语言模型。不使用排版、引文数、专名、网址、数字、特定公式等作为新统计特征。所有词项计数与候选设计只用训练组，开发组只用于确定一个最终候选。另对清理排版后文本重复测试，屏蔽抽取质量捷径。开发完成后冻结算法、统计、默认阈值和决策条件。
3. 原稿 5% 和 1% 均以三段中至少一段触发计一次。使用训练组中与候选构造互斥的原稿设定各方法、各档位的阈值。按论文平衡，每篇一对用固定散列选定，有额外多组时重复测量列作敏感性检查。主结果以 5% 档、确切标出替换段为成功，不以触发任意一段充数。报告各自原稿误报、按段和按论文指标、整稿 AUC、目标段 AUC、定位精确率、召回、词 F1、原文每千词误报、跳过率和耗时。词按正文解析器的有效词，整个起草段是目标区域，保留词也在内。邻段误报单列。配对按篇重抽 10,000 次，给出 95% 区间。另报告只复核最高分一段的命中和排序局限。
4. 预定准入以至少 180 篇符合条件的测试论文为限。候选误报不超过 7.5%，且不高于开发组选定最强默认对照 2 个百分点以上。在相同输入和独立校准下，相对该对照替换段召回提高至少 5 个百分点、配对差的 95% 区间下界大于零，且定位词 F1 不能下降。清洗后相对优势必须仍在。另在独立物理原文三段上检查误报，上线物理用途还须有至少 300 篇，误报不超过 7.5%，并有相符操作的物理正例支持。在其他样本上补充检查 AUC 迁移和退步。若仅对这批单一写作来源有效，不把方法接到默认评分。不得借用本轮测试标签再选校准、更换比较对象，或把单项提高当成科研写作的普遍识别能力。

**20:42 UTC · 开发候选。** 方法推导和原稿校准的划分采用论文号确定性散列。删去命中早期 GPABench2 规范题名、先前文章样本或不同论文连续 18 个规范词的整个论文组。推导 536 篇、2,534 个可用目标对，每篇等权。原稿校准 509 篇，开发 354 篇，测试 355 篇。按文章计算各词项变化均值和二阶矩，在三个会议分组中要求同向。低于 20 篇出现、少于 15 篇有变化或总体差的绝对值与逐稿差平方和平方根之比小于 2 均舍弃。按原稿均数和正则化标准差衡量，再乘差的方向和稳定性衰减，单项标准化差截在 ±4。词语项按是否出现和长度加权，语法词与相邻词类项按百词频率，技术名称只参与词类边界。只复查推导词表即发现文献缩写与残词，独立第二版排除直接引文残词和网址，两版均存档，只有第二版可参与选择。保留两条原稿和起草稿逐字相同的源记录。

候选由上面计算的整体、单词及词组、语法部分三个分数，分别减去邻两段平均分的 0、0.5 或 1 倍共九种。每段对另两段对称，前后文均不使用真标签。原始格式与清理版使用相同段落索引和原词长，两边都需可评。归并同一论文内完整对照后，以 `SHA256("triple-primary:" + pair)` 最小的一对为主。范围为原始方法和清理版中四个单段都未截断。候选和对照分别以开发集原始输入的目标段召回为首要排序，以误报更低、定位词 F1 更高及固定列表顺序破同分。校准线用每篇抽中一组的三原段最大分数，从高到低排序取 `floor((n+1)×预算)` 的严格上界，按 `>` 触发。每种方法和输入处理方式都重新用相同校准原稿计算。额外列出按标注目标段和邻段等权的每段压力测试、仅看最高分的一处、全部未作重叠排除的测试论文、领域与子组比较。测试数据不决定选择。不得将这些整段读数等同于应用在不同长度和语境上的主窗口功能。

**20:46 UTC · 物理迁移规则。** 不再用物理原稿或主会话稿件微调。对既有条件组 1,944 篇，排除 72 篇直接修改样本。取同一节中三个相邻的 JATS 正文段。引言或背景下标为引言，其余按中心段是否有明确图引用区分图号正文与其他正文。每篇每类按固定散列从 45–360 空白词的候选中取一个，进解析器后长度、章节、语言、截断不合不递补。主检查每篇取排序最先的一组，其余分层报告。在已有的 60 篇同题起草记录中，分别用新开头替换第一段，或按既有映射替换提图段，保留同节最近两段，若在节边界可在同侧。比较输入为相同前后文，三段顺序不向分类器披露。此处的既有稿件依据研究材料写成，未使用这些上下文作为同一创作提示，并非上述会议论文的相同编辑过程。新图段不保证与邻段衔接，多种中心段位置按同一对称算法复核。需单独报告无足够邻段的例数。既有稿件仍是同会话正例代理，不能证明独立物理起草流程的检出效果。以相同码点清理、遮蔽、截断检查和原校准线复测，额外只报告原输入，二次排版敏感性仍在会议论文上测量。

**20:52 UTC · 单段起草测试封存。** [锁定文件](triples/lock.json) SHA-256 `9853be2074512b6a3ed4f4e768e266262bc22f42302084420879b69896646217`。按已声明的排序，504 篇校准原稿划线，352 篇开发论文中既有方法最强为 Lukkinen，原稿 14 次、起草段 103 次。候选选定单词和相邻词组统计，不扣邻段均值，原稿 20 次、起草段 146 次。去除邻段均值的一半和全部分别找到 143、130 次。审查开发项后不做任何替换。正式试验不使用另两段的位置和语义信息，三段整体界值只用于控制本组多次查看风险，不能直接作为单段阈值。

### 物理摘要在自然修订后又经过润色

**2026-12-23 21:16 UTC，在批量检索版本前。** 补充真实修订对照，主要问题是给定同一篇的初稿，一份后稿只经过作者自然修订，另一份在此基础上又经过一次存档润色。能否利用前稿克服把改动量本身当成判据的风险？对照指论文的版本记录，不能排除早期语言软件、同事和编校参与。所有 AI 文字来自 [GPABench2](https://github.com/liuzey/CheckGPT-v2/tree/7843f674c6d167e4e7baa1dc32b62530a6fa4ee6/GPABench2) 已发布的物理分组，不调用相应的生成器。用 [arXiv 版本接口](https://info.arxiv.org/help/api/user-manual.html)只请求公开编号，遵守[单连接与请求间隔](https://info.arxiv.org/help/api/tou.html)。排除两个先验编号和用于测试接口的 56 个编号。带学科前缀的早期编号批次返回 500，限定为 2007 年 4 月起纯数字标识。查询前不根据是否有多版、差异大小或模型效果挑选。

按相同论文只进入一个集合的原则，排除曾与较早样本重合的编号、同表同名或同摘要重复。主类别 quant-ph 已进入第 21 节的文章只用于推导或原稿校准，其余保留测试。交叉列入 quant-ph 的材料单独作为迁移测试，其他物理从第 21 节未使用的文章按固定键取 9,600 篇，依次分配 2,800 开发、3,000 校准、3,800 测试。额外排查跨集合作者名单和 18 词连续重合。区分首版和最终版，要求最终版本记录在 2022 年 11 月之前，摘要与公开语料的原稿除空白外逐字相同。版本不符、不存在、未改词与不能评分的均分别记录，绝不换文章补足。跟踪语料更新不能假设页面永远不变，因此保存版本号、归一文本散列和原因。开发阶段固定保护测试集，先查分母和可用性，再冻结阈值和方法。后续研究是已有语料新留出与公开版本史的回溯，不能称为当代新稿盲测。

**21:21 UTC，追加规则在版本接收过程中确定。** 13,957 篇候选，试探时 56 个数字编号包含第二次试查的前 18 个。检索只获取版本号、更新时间、作者姓名摘要与原始摘要，复现不依赖其它服务模型。两个版本须有至少一位同名作者。自然修订的数词与单词串需改变，经过应用遮蔽后仍需有改词。用两版原文和六个已存变体共同筛查 18 词连续重合。每个任务主用版本由论文号散列固定，另一版本作稳健性对照。原稿校准只读取两版原文的得分。冻结逻辑前不读取新测试的分类结果和语言分数。

**主任务。** 初稿 → 末稿与初稿 → 润色末稿，两臂来自同一篇，80–360 有效词、无截断和完整的一个摘要窗口。主分母要求三份均成功，最终原稿与润色稿即使相同也保留。按单篇初稿到自然后稿的判别统计量定 5% 和 1% 阈值，采用与 `field_eval.thresholds` 一致的规则。纳入报告的每种方法都用同一组判别对象。另列直接以自然后稿作先稿、接写和起草、按主类别与交叉挂牌分组、不与另两种划分共享具名作者、两种提示之间的变化。无法排除姓名同名和异名。主分析受个别语料、窗口条件和旧版本时间限制。

**量与方向。** 修改比例定义为 1 减词级最长公共子序列的双倍长度除以两版总词数。对比仅看此比例、只看后稿的三种离线指标和两个已有本机组件、直接相减的同五个指标。新统计量限于用词。推导资料每篇一次，在两种已存润色稿和原稿间统计常见英文词及词对的出现变化，要求在主类量子和其他物理中方向一致。只用推导组的变化计数，不使用题目、作者、论文版本号、年份、公式和处理者信息打分。比较终稿词项、前后净增减、两者的折中分。做单独消融，避免把由额外推导材料取得的提升都归功于双稿。修改量按 0、5%、10%、20%、30%、40%、60%、100% 分箱。两臂用各箱较小人数加权比较同改动量下的排序和命中。标出覆盖率和同篇修改量差不超过 5 个百分点的表现。

**预设准入。** 用推导论文中事先留出的三分之一作开发，禁止借用最后测试集改选。开发集按 5% 档命中率、低报警率、AUC 决定最强既有离线对照、最强外部单模型对照及一个拟部署的离线版本指标。主要测试须有至少 250 篇和至少 75 篇量子主类及交叉合计，原稿报警不超过 7.5%，不超过最强既有离线方法加 2 个百分点。相对同一对照，命中提高至少 5 个百分点，按论文 10,000 次配对重抽样区间下界大于 0，换另一提示仍有提升，同改动量加权 AUC 也须优于仅看改动量。未达到就只发研究结果。仅在离线候选相对其自身终稿指标也有进步时才能宣称初稿有增益。分类器结果独立报告。用人工修订作对照不等于确认全部文字来自人类。不得拿这项结果估计单词或作者使用 AI 的概率。

**21:22 UTC · 打分细则。** 推导组中对论文标识的固定散列取模 3，余数 0 转开发。余下仅用四份文字均可解析且原始两版有实词元改动的论文。每篇统计原稿与两份润色稿中一词或相邻两词是否出现，每个润色提示权重 1/2。保留总变动次数至少 8、量子和其他物理的净变化同向、净变动至少是总变动 15% 的词项。加 4 平滑，取增减比的对数，乘以变动次数除以变动次数加 16，限制绝对值 2，双词乘 0.65。终稿统计量为存在项权重和除以词数平方根。双稿候选包括终稿减初稿、终稿减一半初稿、只对增减项作和再除以增删总词数（下限 8）的平方根，另有三种既有离线分数的两稿差。原稿主对照在三种既有终稿法中选。最终信号与同方向额外推导的终稿法比较，增益单列。

**21:42 UTC，查看测试结果前。** 13,957 篇论文中 1,865 篇有符合要求的版本，1,716 篇通过文本排重。10,028 个可评估输入，双组同向词项 691 个。校准 476 篇，开发选择 145 篇。以 5% 档和 1% 档次序列出实际阈值，既有单稿 `combined` 用 0.9683176197963204 和 1.4576052246596045，外部组件 `luca` 用 -0.40399646759033203 和 0.550572395324707，两稿候选 `half` 用 0.38707322940487493 和 0.7403005948852126。冻结 [lock.json](timeline/lock.json) 的 SHA-256 为 `bc6fd334252338b10c1ec46199a048a605b100acbdfc2bd5b5bf1eb0c52602d7`。仍用原定全部条件，未以测试集选择其他指标。

## 二十九　冻结后的量子物理轻改和重写压力测试

**2026-12-23 21:52 UTC。** 第 28 节取得较高检出。能否用于另一时段、另一次写作过程和小幅修改的稿件，尚不清楚。保留论文版本对照 691 项、所有阈值、组合与应用判定逻辑，不因本轮表现改动。第 28 节材料、分数和错误已经看过。本轮作者也就是开发主会话，知道算法，但先稿、版本后稿和所有新结果分开访问。写作阶段只查看抽中的第一版摘要。不得根据分数逆向修稿，不替换失败样例。

**固定选择。** 从 [arXiv 公开分类检索](https://info.arxiv.org/help/api/user-manual.html)获取 2019–2021 年每季度按提交时间升序的前 120 个 quant-ph 编号。剔除 2020 年第二季度仅用于连通性试取的前 8 个编号，另排除跨组旧编号。按[元数据条款与请求间隔](https://info.arxiv.org/help/api/tou.html)访问。主类须为 quant-ph，有第二版或更晚的版本，最后修订在 2022 年 11 月前。版本间共享署名。排除密码学、网络安全、医学及生物等任务外题材。两版之间可见词序须有变化，均能抽出一个完整英文摘要。初稿限定 100–170 词以便整段复核，后稿沿用 80–360 词。先排查旧研究原稿及衍生窗口连续 18 词重合和篇间重合，再依编号固定散列次序取 60 篇。选稿时不使用判别分数、语义相似度、原作者改动大小或写作质量。若不足 60 篇，保留所有可用稿，记录缺口。自然版本符合条件但未入选写作的同域材料仅作附加对照。

**干预。** A 为公开初稿，B 为真实修订稿，L 为主会话对 A 做局部语言润色，保持组织和论点，可保留大部分原句。R 为主会话以物理读者为对象重写 A 的信息结构，尽量明确问题、机制、结果和限制。L 和 R 不以相互的版本为输入。每稿一次成文，保留原条件与不确定性。只做格式及缺失检查，改写若有语义疏漏须记录。正文不含提示、来源和版本头。标题、编号、作者、后稿、原始测分及分类器结果均不提供给起草步骤。公开摘要按来源编号和版次追溯，稿件仅作研究对照。

**主比较。** 在 A→B、A→L、A→R 共同比较的篇目上，用第 28 节固定的 5% 与 1% 档分别比较两稿法、只看后稿的新词表、旧组合指标、Desklib 和 Lukkinen。另列改动比例，呈现主方法和末稿版在不同改动量下的结果。报告缺失和越界、AUC、同篇胜率、原稿报警、检出、置信区间、差异、每千词报警、误报和漏检实例。按篇重抽样，数据有限，避免把零例当成零风险。A→L 和 A→R 都是本主会话写作，不能假称对未知模型的独立盲测。主表无条件保留。对照报警超过 10% 或检出比旧存档降低至少 25 个百分点时，在产品中直接显示相应局限。无论哪种情况都不改词表和阈值。

**另行检查人审。** 第 20 节已知 45 篇论文的可用参与者提交按 Human 和 AI 初稿分组。二者均为人审改，不把输入来源当作最后编辑者。只统计两稿比较对人审的报警，保留分组及不可比较情况。与本次量子物理主试验无共同分母。

**22:05 UTC，写作完成，评分前。** 十二批 1,440 个唯一编号，453 个需核版次，235 份候选在 1,257,893 条较早材料和彼此间查重，保留 115 对。连通试取的第六个编号在手工排除表中有笔误，完整性断言拦截。按原始试取列表校正并新增整组校验，未用判别分数选稿。预先固定的[样本表](quantum-revisions/sample.json)散列为 `545ce2ada07bfaaf0930b96c1e8cbf19700850216a598cf9f136bf9af0088478`。每一篇的公开 A 是两类写作的唯一文稿来源，主会话可见自己的历史修改与既有原理，未读取 B、版本差额或该批分数。34 号轻改含两个重叠标点替换，在评分前合并，未改变写作目的。60 对成稿的[锁定文件](quantum-revisions/locked.json)散列为 `e995e8a57dadbc345b47647674342daa515953bf3715141bad7774ce99823e9a`。此前另做过不属于试验的虚构演示稿，不计入本样本。成稿后标出的[科学表述风险](REVISION-NOTES.md)不影响任何分母。

## 30–31　新增结论与摘要句子功能

**2026-12-23 22:21 UTC，读取文件结构和公开说明后。** 前一节 19 号重写把“大幅改善”写成“改善最大”。现有版间比较漏掉了它。以该例和已知变体作开发检查，不把 60 对主会话改稿当盲测。计划开发两个独立的科学表达检查。两项均不进入 AI 来源评分，也不调用新的推理模型。只读锁定公开标注，不运行项目代码、不用已有模型预测作正确答案。先比较标识与首尾文本重复，有重合从拟合侧移走并记录。原始测试集完整保留。校验码见 `argument_sources.py`。

1. **主张强度。** 版间匹配应在移句、合句和重写后找回相关旧句，定位新措辞并提醒核对是否增加了必要证据。主评测取 [Wright & Augenstein](https://aclanthology.org/2021.emnlp-main.845/) 的公开 100 对开发、563 对测试，核对从摘要结论到新闻稿结论的因果语言增强。标签由专家对两侧强度的标注派生。只把 `exaggerates` 当作目标。文体、领域和配对方式均与物理版本不同。单列给定配对的语言判别与真正走全文匹配后的命中。对照为旧版同一句对的 Scope or interpretation 提醒和仅看后句因果词。旧提示无方向，单独列明。报告按全文计的精确率、召回、F1、实际误报、可比较率与按来源组重抽样区间，列出异常。锁定规则后只看一次测试结果。测试不用于选择词表。无可靠性证据不得把提示定性为错误。
2. **量子物理迁移。** 保留第 29 节 60 个 L、60 个 R 和全部 115 对真实修订，另计第 28 节全部自然版本。按主张类型和来源列出复核量、漏检和错误。量子物理改稿的真实错误没有金标准。在自然版本中按固定散列抽至多 40 个有提示和 20 个无提示的新篇目，按照人读两稿时是否存在可定位的增强逐篇记录。先看原句、后对位置，主会话复核，一篇多处另外记录。无独立评审，不把报警占比称为科学错误率。
3. **摘要句子功能。** [CSAbstruct](https://arxiv.org/abs/1909.04054) 的 1,668 / 295 / 226 篇官方训练、开发、测试分别用于计数、选择和一次确认。评价背景、目的、方法、结果及其他五类。用位置、既有手工线索作基准，考察词语位置计数和相邻句信息的独立增益。分别报告原始分句和实际解析后的位置对齐、微观和宏观 F1、各类混淆、覆盖及整篇重抽样区间。开发集择优，至少比最强简单基准的测试集宏观 F1 高 3 个百分点且差值区间下界为正，才考虑在明确标注适用域的独立视图中展示。另用与开发和测试分开的物理材料检验跨领域风险。五类标签不能回答机制是否成立、物理读者能否读懂或文本由谁起草。

**22:31 UTC，补充并锁定。** 两个发布库无须跨分组删去新闻对。CSAbstruct 三部分的 `abstract_id` 全为 0。按去空白差异和大小写的全文、首句、尾句及连续 18 词任一重复排除更早部分。按测试、开发、训练优先级保留 226、283、1,595 条，测试有 225 个不同的全文指纹。同稿合并重抽。此查重不能证明同作者或同一论文的完全隔离。

第 30 节在 100 对开发材料上先记录[初版结果](argument/pilot.json)。初版给定句对为 4/22，误报 3/78。经过解析和自动匹配为 0/22，误报 1/78。开发时看过以前第 29 节的六例和版本库校准分区 535 篇自然修订的命中片段。抽查仅取历史库未用作本次开发的另两组、以及当期自然修订序号超过 60 的部分。匹配顺序以去除常用词后共享词的 Dice 系数、旧版配对和同章节种类为依据，拒绝接近并列的弱候选。仅同为单句时允许一个至少 6 字母的共同词加两侧推断线索。旧稿没有关系线索或仅有预测时采取保守处理。四项比较以 563 对全体为分母，跳过记作不报警。两种自动匹配中仅同一旧句的“因果增强”或“去掉限定”计入新闻对主评测。旧句与新句整段直接传入的比较另列。

自然修订审阅先打印混排后的 A、B，不显示提示和分数。记录是否有当前句需要为新增或加强的因果、确定性、最高级、范围、证明、实验、优先权、连续性另找证据，以及旧句是否有对应物。明确标记无法从摘要判断的情况。新出现的无对应句的主张也记录，但区别于可核对的两稿变化。给出抽样中的命中、错误位置、无依据提示和无提示稿中的发现，不用人为平衡的子集估计总体检出。旧组校准时看过部分片段，全部观察量分开保留。

**22:34 UTC，揭示自动输出之前。** 规则记录（文件 SHA-256 前 12 位 `2eab7ee3ddfd`），混程序号 `e9290720c3fb`。查看了 60 对全文及两侧的差异，完全相同的句子在第二版部分以第一版句号序号代替。未显示任何程序标记或分数。记录[77 行判断与位置](argument/labels.csv)，散列 `75ecdb9469a3`。`certainty` 涵盖去限定、提高确定性及更确定的排除声明，比程序检查范围更宽。`scope` 包括正面结果扩展到其他对象或假设。旧稿没有相应结论时旧稿范围留空。主表以同类且新证据片段重叠为命中，按条一对一。补充同句匹配，并对有旧稿位置的判断另记同一旧句和新句。`unsure` 单列，既不作确认也不从精确率分母删除。样本来自强制抽取有提示和无提示的两个子集，禁止当作自然分布。

**22:39 UTC，句子功能迁移约定。** 第 29 节 115 篇量子摘要，排除本会话已改写的 60 篇和第 30 节已审的另 3 篇。将余下的初稿按生产解析器切句，先排查与 CSAbstruct 计数材料重合。对现有句界给出主会话的主要功能标记。B 表背景、已有工作或外部缺口，O 表本研究目标或研究问题，M 表方法、设置或提出的构造，R 表作者给出的结果、定性推论或结论，X 表其他，包括纯展望、编排、资源声明。多功能句保留可核查的歧义记录。以主要言语作用为准，方法的特性描述归 M，方法达到的效果归 R。本标注是开发者判断，仅检验向量子领域迁移的风险，没有物理同行或真实读者参与。先锁定物理标签，再确定计数权重和开发集选择。没有接触过该批全文的指涉范围是本节标注之前，早先自动计算过修订及词窗。

CSAbstruct 逐句对照用官方分句。另将整篇按原顺序以单空格合并并经 `structure`，报告完整恢复率及按最大非空交集映回原标注的结果。没有对齐的分句按漏掉计算，强制选择及低分差留空分别报告。比较单独位置、旧多标签规则映射、局部词和词组计数、相对位置及相邻标签转移计数。仅用训练集计数，不训练语言模型。选择指标为开发集五类宏观 F1。多版本仅用基准加同一个开发集入选方案做主要比较，其余消融单列。默认只推荐通过独立开发与确认约定的功能。

**22:41 UTC。** 52 篇量子摘要没有触发重复排除。[切句和指纹](roles/physics.json)散列前 12 位为 `96eb3c5314dc`，[295 个主要功能标记](roles/tags.csv)前 12 位为 `e155e6e82e89`。发现 62、75、84 号作者缩写和引文误切及 102 号括号合并。保留全部困难样本。旧规则基准的多标签折算顺序按定量或结果、问题、方法、已有工作或缺口、其他依次取第一个；另比较无规则匹配时使用位置的回填、单独位置、按训练集中位置和手工标签组合计数。以开发集最好的基准作为唯一主对照，保留所有基准。若外部领域通过，量子样本的宏观 F1 仍须列出，低于基准时不得声称量子领域改进。

**22:43 UTC。** [句子功能配置](roles/choice.json)散列前 12 位为 `02381b2bdbe8`。开发集按五类宏观 F1 择优，四种基准中相对位置最高 0.3903，词组、位置、手工标签和邻句组合为 0.5959。仅看本句的最好组合为 0.5739。分差低于开发集第一个四分位点 0.5985 的句子另外报告留空版本。主结果按完整覆盖比较。按篇指纹有放回重抽 5,000 次。只有主比较预设门槛，消融结果不用于追加选模。
## 同篇摘录的首次定位

**22:59 UTC。** 在看分数之前先锁定公开 [heterogeneous-ai-spans](https://huggingface.co/datasets/open-text-detector/heterogeneous-ai-spans/tree/c8a59b129c34cfd9c67f739ae049abfff26fc2d3) 的 `jmlr_pre2015`。共 1,700 对历史摘录和已有局部替换，来自 810 篇来源论文，保留原始 train / validation / test。各摘录的原排版与空白归一版一一对应，主比较使用归一版以限制排版线索，原排版单列。标签代表替换范围，历史原文是人写候选，未获作者独立确认。论文有多个摘录时主比较选择 `sha256('scan-choice:'+source_id)` 最小者，同时保留其余作为相关重复测量。所有摘录先筛查跨论文或先前记录中的规范化连续 18 词一致及标题相同的不同来源，整篇排除并记录。官方训练部分按 `sha256('scan-split:'+group_id)` 首个十六进制字符 0–7 作词频估计，8–f 仅用原文定阈值。开发与测试全程按论文隔离。示例、原文及标签不提供给分类器，组件只接收脱离身份的英文窗口。原始材料不再分发。

以每篇所选的一份摘录为一次检验。任何长度的摘录只取第一优先窗口。每篇最多一个提示。比较无重叠生产窗的最大分、滑动的 120 词窗最大分及局部支持度，检验半窗错位和词频差异计数是否有帮助。用同一可分析对集合的人写候选按相同 5% 预算校准每个方法的最大统计量，另列 1% 小样本压力测试。主判据为测试集全部可分析混写摘录中，过阈且首个窗口至少一半有效词属于标注替换的比例，并报过阈率、AUC、定位词元精确率和召回率、每千词误报、跳过及耗时。用开发集最佳无重叠最大分作强对照，试验组在开发集选首个命中率最高者，依次以词元 F1、较少原文警报、较少窗口和固定字典序破同分。选择前锁定候选列表。测试只做一次主对照，以按论文配对重抽 5,000 次的 95% 区间下限大于零且实测误报不增加作为改善条件。跨领域严苛性另测。历史整篇物理论文按一篇一次核算，禁止将摘录阈值当作通用全文阈值。
**23:04 UTC。** 已核查所有输入的替换身份、字符范围和空白版本对应关系。筛查与先前 1,261,095 条记录的长串重合，另查当前语料与既有 GPA 和三段样本的规范化标题。按标题、跨稿长串、已有记录顺序去掉 49、9、3 篇（含多条件时按首项计，最终以分组清单为准）。保留统计 300 篇、阈值 310 篇、选择 64 篇、测试 75 篇。所有主摘录至少有一个 120 词窗口。已发出离线、无标签的打分任务，未读分数。方法如下。

1. 对照为各自按生产无重叠窗最大原始值校准的 contrast、cross、Desklib、Lukkinen。cross 只用至少 90 词的正文窗。所有方法排除任一组件截断的窗口，必须两边都有覆盖，保留筛选过程。另列默认单窗界线在同一批文档中触发至少一次的误报。
2. 每节及角色内用 120 词窗、步长 60 词，尾端补齐。四种原始信号和同稿替换区相对原段计算的词频差各取最大值。词频仅用估计组，英文词及相邻二元组，去掉标点、数字、大小写，至少 12 篇出现。附加组合固定为同一窗口上两款分类器等权，或其一与词频差等权，或三者等权。各信号用估计组原文窗的均值和标准差归一化。每种单窗最大值另比较一次局部支持，即本窗 2/3 加相邻窗较高值 1/3。若无重叠邻窗则不变。只采用同一原始段落区间内起点相距 30 至 60 词的邻窗。不同原始文件间不拼接。主比较沿用上述开发集选择。预先另报无需下载组件的最佳对照和试验项，作为次要结果。
3. 按原文次序破窗口并列。定位只计第一优先窗，词元按 UTF-16 中点归属，主判据按单个推荐窗评估。定位总分母另含未提示的混写和全部对照，报告全部替换词元的召回率。比较同论文的其余摘录和原排版，不将其并入主样本。训练组有多条时计入所有替换片段，校准和选型始终每篇一个。冻结前后用分组号和输入散列检查。
**23:09 UTC，确认前。** [选择和阈值](scans/selection.json)摘要 `3ca9bd5d66f5`。原始词频表摘要 `a7ac165f3b43`，计数 3,932 项。采用已有 `vocabulary` 分词，每篇每侧同词最多一次。以只在替换侧出现的篇数减去只在原始侧出现的篇数，除以两侧至少一边出现的篇数加 12。沿用 `shift` 的词组折半、每窗去重及开方归一。开发集两项主方法为 Lukkinen 无重叠窗与滑动窗上 Lukkinen、词频等权。次要为 cross 与单独词频。301 对校准，各方法实测 15/301，开发 63 对中首位 60 对 63，23 对 63。全体 24,312 个唯一输入均无截断。此次主测试不追加方法。

开发集频次差高的词中有 section、et al、figure 和 note that。故另追加固定消融，删除含 `section(s), figure(s), fig(s), table(s), appendix, theorem, equation(s), eq, lemma, proposition, proof, corollary, al, et, see, note, noted` 的所有词项。按同一份校准集为消融另定 5% 和 1% 界线。仅用于估计对此类记录线索的依赖。除完整 JMLR 确认外，将固定的单独词频候选用于历史物理归档的完整正文，按一篇取最大，分别报告 JMLR 界线与物理第一组预留校准的实际原文警报；另用之前评测过的静态同稿三段测试和物理图解读、引言、章节改写作跨语料诊断，不计为未见研究，也不回调任何阈值。
## 排版稳定性与证据位置

**23:20 UTC，运行前约定。** 取既有物理原文的 `verified` 作检查用、`strict` 作固定回归集，按正文读取 80–360 词摘要及各 120 词的引言、图段。排除本身含 TeX 特殊符号、代码定界符和尖括号的原段，避免双重转义。各角色全部保留，按论文计独立样本。先确认原始单窗口可读且两端词元数吻合，再程序化改变空格、加局部强调、链接显示文字、彩色底、引用或内联数学。引用及数学测试仅比较保留的语言视图，不能把新增数学或引文说成等义。无可用标点时以缺少操作对象记录。无论原窗口本身是否过线都计。统计解析词元增删、句界、输入一致、原始分数差及越线翻转，另检验改动前序正文造成的窗口重新分配。布局变换仅用于输入忠实度测试，不能作为识别性能提高的证据。验证过的修复只影响识别出的标记及其周围空白。保留公式、引用、图号、题注、原文位置和旧参照，禁止将排版问题计为 AI 信号。
## 逐字保留的句子与变动的窗口

**23:35 UTC。** 这是解释性和实现完整性的检查。只在用户提供旧稿时，找出两稿各出现一次、从原稿截取的句子逐字相同、有效词元相对坐标也相同的句子。排除两稿章节类别、角色、参考类型或窗长不同、不可判定的词元。所有生效的旧、当前窗口使用同一离线方法和界线。逐词元统计所在窗口由低于或等于阈值到高于阈值，及反向变化的次数。只说窗口发生变化，不用标签指控句子或词元。独立本地分类器没有旧稿成绩，不借用另一方法补上。保留两稿位置，显示可比数和不可比数。原文不进入新增的报告字段。

主检查采用 arXivEdits 官方 test 中已用于对齐的 150 篇、208 个相邻版本对。按给定顺序复原段落。另用此前已有的 905 篇完整物理对照，在最长连续可比正文区域首个词前加入一个英文词和逗号，检查下游逐字保留句。此项为模拟，不能称为等义变化。对同稿多版本的篇数至少有一次翻转才记 1。两种预算和默认快速、两种正文措辞方案分别展示，不选择或重新定线。接受条件是所有输出位置均能映回两侧原句，复核算法独立按原始窗口词序查表与产品输出一致；保留难配案例、跳过和两侧缺少参照时的状态。

## 子图文字证据与引言定位的外部标注

**2026-12-23 23:51 UTC，开发前。** 优先核对主张链接的范围。只取 [FigureSpanDetection](https://github.com/jacklxc/FigureSpanDetection/tree/2e3068e2ace0c22d026c6360454f66367b60664b/data) 公开表格和 [MuLMS-AZ](https://github.com/boschresearch/mulms-az-codi2023/tree/21cc89f5d4a01d363c61fabaec25042e83195090/data) 的静态标注。复用发布方的论文拆分，不执行库中代码。原文只在本机复现缓存，不写入软件包。已查看训练组格式或样本及论文描述，测试集只核对文件存在、摘要值和元数据。标签不进入产品文本或生成推理特征。

### 精确到子图的文字定位

按目录用 14 篇 train+dev 开发，6 篇 test 只做一次确认，按表格列 `Headings` 中以 Results 开头的全部记录纳入。多条记录还原顺序，以空格连接相邻分句，段间空一行，不把命题标签、图链接、句号序号等交给程序。用产品实际分句。对每个非空分句统计其词或数字字符覆盖最多的一个产品句的所有预测。`fig_spans` 去掉可选 f 前缀并忽略大小写，按 | 分隔去重，保留多面板。一条正例是“分句，具体图号及子图后缀”。没有面板后缀的图号不充当具体面板。未解析分句计漏，列出无法解释的标签。附报有面板后缀的子集、按图号折叠的结果和所有空白分句上的误连。

基准为原程序句内显式引用，再给一个相同段落最多向前寻找两句的对照。新候选可改进并列面板、范围、回指及上下文。对照逐篇汇总后报告微平均精确率、召回率、F1 和论文分组重抽样差异区间。测试集少，不作跨领域保证。任何自动扩展若不能相对显式基准提高留出 F1 或令精确率损失超过 10 个百分点，不自动推荐。即使达标也只作为主动展开的导航，不调整数值判定、图文矛盾或来源分数。转移到物理类材料另报。允许单独展示直接可见的图号。

### 引言中的目标和前人工作

按 MuLMS-AZ 官方 set 拆分，train1–5 开发，dev 选方案，test 报告。只认有明确 Introduction 标题的第一段章节，到下一个有标题的段落为止，公开每篇纳入或排除原因以及每个角色是否有答案。用原作者 `Motivation` 和 `Background_PriorWork` 评测目标或动机、前人工作两类检索，标签允许重叠。不能将 Motivation 当作研究缺口的真值。以原引言“Contribution”和“Prior work”的首句及前三句作为起点对照。采用标注句和实际程序两种切分，若实际句与金标句未在字母或数字上达到双方各半的重合，按未命中保留。按论文报告首选、前三和无答案留空，不把两个问题当独立论文。只有在开发集不退化、测试期实际切分首选总命中改善且无答案留空没有变差时才补充检索入口。检索与原有缺口、机制提示独立。本轮不能据此断言懂得论文创新点。保留不利结果和全部拆分。

**23:57 UTC，子图冻结。** 14 篇开发文件有 2,030 个分句，开发记录 SHA-256 为 `598b1b6f0935a026f80cb39cf88907ae25cf028b2bc09613d3f7007cb84d5775`。结果中没有发现两组间连续 18 个数字或英文词完全相同的材料。按既定精确率约束，在开发所得的 8 种扩展中以开发 F1 最大选择 guarded。检查开发集错误后增加了 4 个带限制的开发候选，一并列出，所有候选在外测之前锁定。此处判断的只是链接，不核验图像和数值。单列相对显式扩展新增的对错数。若整体通过但新增邻句链接过半错误，默认不扩展邻句。

再从之前 strict 物理正文检查英文具体图号的次句。使用单一开发会话，不能称为独立读者。取同段有且仅有一个显式数字图号、上下两句均有实际语言文字的情况，选带面板后缀和无后缀各最多 32 篇，每篇一个位置，按预定哈希选择，前一组优先，论文不重复。先给出两句原文，人工标记第二句是否直接描述前一图或面板的读数、比较、解释、机制或操作条件，明确为是、否或无法确定三类。只有明确者进入主表，不确定者附报上下界。连续话题本身不足以确立链接。人工标签封存后再运行同一程序。该检查没有覆盖多图段，也不能代替真实用户研究。

**00:11 UTC，2026-12-24。** MuLMS-AZ 训练部分有 31 个明示标题，其中一篇 poly_04 在 Introduction 后紧跟 1.1 小节，按规则记为空。训练实际 30 篇 811 句。按发布方 Sentence 读句界。错位标注要求字母数字双向重叠至少一半，无法对齐时记录篇内数量。正文用单空格合并，不送入金标句界；金标切分只作为差距检查。开发部分实际可用 6 篇 12 题，原程序首选 7，五种候选中 context、late、anchored 都是 10，按脚本固定顺序取 context。没有空答案题，弃判可靠性只能在有这种题的新材料上判断。保留先写四个候选、训练后增加一个的过程。以下测试不更换候选。

## 英文摘要句级定位的外部检验

**2026-12-24 00:31 UTC，评分前。** [LLMTrace 说明](https://arxiv.org/html/2509.21269v1)和[固定版本标注](https://huggingface.co/datasets/iitolstykh/LLMTrace_detection/tree/332053804f8798177ff2ecb1148e1839ed429ba3)。只使用现成英文 `paper_abstract` 记录及标签。禁止执行提示、加载项目模型或把几种生成条件合为独立人工认可的来源。事前看过文件规模、字段、各组样本数、各操作计数、标签范围和少量训练组的长度。有 1 条训练和 1 条测试的区间越界，不修改标签，涉及的记录不可用。此前所有 DAGPap24 论文编号都进入过研究，不再把它们作为新的确认集。

1. 延用原始 train、valid、test。原始 3,352、641、843 条分别有 1,235、240、311 个主题 ID，三个文件间没有共用的主题。主题号不能当作核实的论文号。整组剔除与既有研究文字或其他主题重合连续 18 个词的主题，报告排除数。每个主题每个类别按预定散列取一条，不因缺文或截断替换。训练按主题固定一半估计原文均值与标准差，一半定阈值。验证集只选一项方案。测试各候选一次，将开发选择原样保留，无法确认的快照或来源历史单列。
2. 加英文摘要标题后使用正式解析，要求单独的 80–360 有效词摘要、可用英文、至少两个完整且各自有 6 词以上、移除后仍有至少 30 词的可算句子。对照与候选使用相同输入。单独报告句级可比性及其覆盖率。所有比较要求 2 个外接评分组件在全文和候选所需子文中均未截断。按标注的半开区间把 Unicode 标量换成 UTF-16，以可见英文词元为单位。有跨界词元时按首个字符决定并报告。词元缺失的混写标注不能当作负例。属于单一来源的全文只用于阈值、误报和整篇检出比较，不能证明混写定位正确。
3. 一句提供三个视图，单句、前后各一整句的语境、从整篇移除该句的剩余摘要。离线统计只用 `Phrasing`，另测 Desklib 和 Lukkinen，各自分开计算。单句不足 30 词时外接分数只作研究性排序，不赋予单句独立阈值。全文分数减剩余分数为遮去一句的影响，并另列签名变化用于解释。按原句序比较首句、最长句、最正向的移除影响、最高单句分、最高邻句语境分与合成分。合成分取三种局部读数在训练原文上的标准分的等权均值，不用生成标签拟合。并列取最早。至少半数可见词在改写范围且有正例才记一次定位命中，另给按词元的精确率、召回率、F1 和没被任何可算句子包含的目标词。对原文没有真实位置，不报告假定的命中。
4. 每个检测器以完整摘要分数为原对照。局部方法用每篇最大值。校准原文以 `floor((n+1)α)` 个最高分确定严格大于的分界，α 为 5%，1% 只列描述性数字。正文不借用这一阈值。分别报告原文误报、按千词计的误报、混写和整篇生成的检出、分操作的结果、AUC 及其区间。对混写再要求先越线且首句定位正确，全文对照配上该引擎最正向的移除影响。无越线算未检出。词元定位同时计入控制组和混写，另列单份摘要内的纯定位上限。
5. 验证集以 5% 档的混写越线且首选命中率选一项（局部三种读数和等权组合，三套打分），原文误报超过 8% 的不选，并列先低误报、后按方法名。测试需相对于同一检测器的完整摘要对照和表现最好的全文对照均有正向检出并定位的配对差，按主题重采样 4,000 次，三个完整摘要加上同引擎比较按四项校正后下界均高于 0。同时要求原文误报不超过 7.5%、不比同引擎多两个百分点以上、相对该对照词元 F1 不下降。样本不足 100 个可评估原文或 100 份混写不准进入产品告警。即使通过，只可实验性提供独立的局部定位，不更换主阈值。未通过仍可呈现每句遮去后的真实数值变化，不给它贴来源标签，不把它包装成编辑建议。

## 短摘要的单独迁移检验

**2026-12-24 00:39 UTC，未评分。** 句级比较中 1,418 份少于 80 个有效词，另外 168 份多于 360 个。没有按结果修改可评价长度。另问 30–79 词的完整摘要是否能使用有依据的参照。只检验整篇，不将长摘要剪短，不用正文、图注或旧的示例替代原稿。已看过 LLMTrace 中 derive、cal、valid 的长度与类别数，及 GPABench2 余量的粗略空格分词计数。对照不纳入那批已看过输出的 25 条短文。先确定下列规则。

- 复用前一节主题剔除和每类一次选择，取 LLMTrace 30–79 词英文摘要。以原训练两半的短原文合并定线，验证组仅列描述，测试照原组。混写包括填空和带人工修改标记的版本，按标签另列。按主题报告跨长短组同源数。词数不足 30 保留未评价。对另外两个领域也照搬这条线以检验迁移。
- 从 [GPABench2 固定静态文件](https://github.com/liuzey/CheckGPT-v2/tree/7843f674c6d167e4e7baa1dc32b62530a6fa4ee6/GPABench2) 取前期编号表、时间实验、后续量子稿及领域试验未抽中的原稿。按 arXiv 编号、标题、完整摘要剔除重复与无月份的项目。为缩小加载量先要求原稿不超过 150 个空格词且非空。PHX 按首分类 quant-ph 与其他物理分列，排除交叉项，CS 另列。另按 18 词重复整篇移除与既往实验、全部 LLMTrace 摘要及同批其他论文重合者。按 `sha256("brief-split:"+规范化编号)` 首位小于 8 归校准，否则归测试。同一论文各任务按第 21 节的事前散列选一个已有变体。接写用产品分句的前半篇加静态续写。一份新稿无法评价，不另选其他版本。与原稿可见文本一致的变体单列，保留在按发布任务计算的结果内。
- 使用当前应用的摘要模式，整篇必须通过同一段英文、同一长度、无截断的检查。只看 30–79 词原稿。各种操作的主要比较均要求原稿和变体同时为 30–79 词。按匹配论文对给原稿报警、检出率、按千词误报、AUC、95% 区间及两份相差不超过 5 词的结果，报告各自可评比例。避免把生成后变长的样本视作这项任务的命中。给出整组短原文报警。比较旧版排名、摘要措辞、组合、Desklib 和 Lukkinen，阈值比照上节 5% 和 1%，按原文严格大于。另用非量子 PHX 和 CS 合并校准再独立转到各测试组。
- 目的在于确定是否有足够依据为短摘要发出提示。同一个备选盲测方法固定为 Lukkinen（先前短文中唯一有非零检出），对照用 Desklib。其他结果只作描述。使用 PHX 与 CS 合并校准线。需要三个测试组（非量子 PHX、CS、LLMTrace）均有 100 份共同可比短原稿，每组 5% 档原稿报警至多 7.5%，相对对照至多多 2 个百分点。对 PHX 与 CS 的润色，及 LLMTrace 的混写，均要求至少 80 个正例，检出相对对照的 95% 配对区间经三项校正下界均为正。量子稿还需要本组达到同等独立数据量，不能从其他物理推断。条件不满足时保留原始读数，不提供无支持的新阈值。

## 39　实际稿件上的耗时与局部编辑一致性

**2026-12-24 01:23 UTC，实测前。** 本节是工程测试，不增加来源标签。用第 34 节长文组相同的 905 篇历史量子相关论文，按已有顺序全部运行。保留既有 Markdown 层级，使用自动格式、默认选项。正文来自公开 XML 的摘要与段落抽取。它不覆盖原始 TeX 宏包及 PDF 图片。对照直接加载 1.1.0 的六个固定文件，记录旧 `local`、旧 `local + review`、2.0 新缓存 `analyze`、压缩后结构复制以及插入一个词并复用缓存时的 `analyze`。计算引擎预热，按稿号散列交替运行两版。每份每项一次。每项按整篇记录耗时，按最近秩报告第 50、95 百分位与最大值。按 2.0 有效词数另列低于 2,000、2,000 至不足 4,000、4,000 至不足 8,000、8,000 及以上。不能推广为用户屏幕上的延迟。

编辑为在首个符合条件的非摘要科学正文句（至少六词）前加入一个固定副词和逗号。找不到时退回至少六词的首句，再无则保留缺失。复用缓存的分析结果与同样编辑、全新缓存的结果逐属性核对，仅排除耗时字段。如有失败，记录稿号散列与失配路径，不剔除该篇。把具有大量重复的合成输入、浏览器事件、设备计时和实稿的分析时间分开。只报告本机观察，后台有独立复现实验运行，不根据耗时或提示改动样本和参考线。

### 内文文献卷号边界 · 2026-12-24 02:04 UTC

重放第 29 节时，发现第 62 篇自然修订的斜体期刊名与加粗卷号被断成两句。另两篇受字体命令影响的旧稿提示也有差异。以第 62 篇为开发例。先前屏查过第 28 节的 13,957 篇论文首版本和期刊缩写频数。新测只取这 13,957 个标识下的第一份记录，每篇只看第一次“一个及以上首字母大写的带点缩写，后接可选大写字母和 1 至 4 位整数”。先擦去指定排版符号，保留原 UTF-16 坐标。按论文标识加固定前缀哈希排序，取前 120 篇供开发主会话阅读。只判断在指定缩写及后随卷号之前是否应断句。允许不明，预先冻结标签。没有外部读者，也没有重新标注 AI 来源。全部样本另作无标签的覆盖和差异审计。

对应标注的错误率以篇计。实验只在保持正文、全部词元原坐标、公式和引用位置，修复至少 15 例标注误断，且标注中没有新增错误、构造的真实句末和跨段反例没有误并时考虑采用。补查这一批中其余受影响的断句。若采用，重放冻结输入并另列当前程序的结果、已知差异、缺漏及统计对照，保留所有历史输入、结果和程序标识。不把恢复正确句界算成来源判别性能增益。

**审读于 02:05–02:06 UTC 完成。** 在 300 篇、359 次筛选中，前 120 篇只按标题片段及上下文判断。第 29 和 88 处是句末或列举项结尾。其余 118 处应保持在同一句内，其中有日期、版本、引文指针等不同情形。对应[标签](journal-labels.json)规范化对象的 SHA-256 为 `1864b0a50f57c4a75ae6aa86d866cadea1dc136e52ad72636ce9a277791ccad8`。先于程序输出，仍是内部审查。

### 41. 低误报区与校准抽样 · 2026-12-24 02:13 UTC

在本节区间和低误报统计计算前固定。属于**看过原有结果后的敏感性复核**。只问已有增益有多少来自排序，以及换一批原稿定线可能改变多少提示。不能作为独立确认，不据此选方法、版本、输入处理或产品阈值。

- 用第 21 节 GPABench2 量子与其他物理的主测和较晚组，各自预先选择的整篇生成、续写和润色。各任务内只用原稿与该变体同为可评估的论文。不跨任务合并。保留学科内校准，比较归档排名、措辞、排名加措辞、Desklib、Lukkinen，第一路为对照。主要关注量子主测的润色、排名加措辞与排名。
- 用第 3 节 IDMGSP 独立生成及原稿的引言开头 120 词，既定筛选的全部和 quant-ph 子组。原稿与生成来自不同论文，分别重采。保持原标准化参数，用 1,000 个一般原稿和 160 篇角色校准原稿分别定线再取较大值。比较正文对照与其措辞扩展。重点看全部组。
- 用第 6 节 DAGPap24 数字图号 120 词原格式切片。主要比较原有全组 600 篇中 Desklib 对正文对照。另列措辞扩展、Lukkinen 和解读线索子组 249 篇。保留既定图段专门校准。两臂是同篇的不同位置。不同任务、分组和学科的重叠不合并成总样本。
- 全程兼看 5% 和 1%，主读数为 5%。逐格复核入选数、原稿报警数和检出数与历史记录一致，不剔除重复用语、保留原来对截断和未配对的处理。校准参考保留原预案的次序统计量和严格大于。保持排除既往样本等既定筛选。公开记录无法验证训练时的全部重用。
- 每个面板 2,000 次非参数重采样。各方法共享论文索引，配对版本共同抽取，校准与测试分开抽取。只重抽校准组观察阈值变化，按严格大于规则记录测试原稿或变体的固定分数落在校准线［2.5%，97.5%］两端之间、因而提示不同的个数。再同时重抽校准和测试，给原稿报警率、检出率与相对于首个方法的差值区间。区间为两侧经验分位数，不重训，也不声称跨语料置信保证。原稿少或只有少量上尾记录时尤其不稳定。
- 比较相同实际原稿误报水平时，只回顾完整排序。按线性插值给出 5% 或 1% 位置的 ROC 纵坐标，以及自零至该位置的曲线下面积除以横轴宽度。按论文重采样给出区间。重分或不同样本难度不改变主测，平分按随机次序的期望处理。不得从测试集导出或部署阈值。这些区间用于描述，未校正多重比较。


### 43. 从全文复制一段，提示是否还相同 · 2026-12-24 02:52 UTC

在对照运行前确定。本节用于指导选区分析。使用已知数据和交付软件，不作为新增独立来源验证，不据此选阈值、修改窗口、调整特征或更新历史结果。

- 固定第 2 节 GEN 原始文件的 997 对生成摘要、195 对结构修改与 195 对语法修改。复用原稿、已发布变体、筛选规则和编号，完整保留跳过与含杂质的文稿。对同一字符串比较无额外标题的 `Auto · body`、手动 `Abstract`、加 `# Abstract` 后的自动模式。另看手动类型下的 `Rank + wording`。主要指标为 Physics 5% 档，在两臂都可比较且两种入口覆盖的原词、位置完全一致时，每稿至少一窗越线的配对变化。编辑流程不同，窗口数可以改变。另列类型识别和全输入按状态拆分。含前言等杂质剔除后复查，不替补。
- 重用第 14 节 60 篇光学、器件的真实来源及同会话起草。摘要、引言、图解读分别检查，不与 GEN 合并。前两类同上比较裸文本、指定类型和规范标题，图段比较裸文本、`Figure reading` 与带 `# Results` 标题。独立图解读的 `Standalone figure summary` 要求不产生阈值报警。标题仅加在头部，图解读和 Results 处理的概念并不相同。
- 再从第 39 节 905 篇原稿抽出第一个非空摘要和第一节非空引言（按程序识别），去掉真实标题且不修改正文。与原文的对应节逐字定位比较，另试指定类型、添加规范标题。未识别该节的论文计入缺失。不能把整篇数据和单节读数混为一谈。
- 只取默认物理 5% 这一档，使用相同自动格式。任何报警的差额附配对重采样区间，按论文抽 2,000 次。不跨组相加，不把同一稿件的窗口当作独立稿件。窗数差、缺失、改变角色或阈值的同词例和无法判断分别保留。结果只考查操作方式，没有评定自然文本真实作者。额外核验独立于原 272 步重建。

## 44. 显式检查当前小节的范围

在全量运行前确定。本节核对 VS Code 命令调用的本地选区函数。第 43 节已用同一批历史全文研究不同输入方式，这里只做发布软件的功能检验，不作为新的来源判别数据，不改变任何判定线。

- 从第 39 节同一 905 篇 JATS 恢复稿中，依次取程序能识别的第一个非空摘要、引言、结果、讨论小节。明确保留缺失。结果与讨论中另列对图有显式引用的子组。这个子组并不等同于真正解释图中数据的段落。
- 以中间词为光标，调用 `locate`。奇数序号用 CRLF，偶数序号用 LF，序号从 1 开始。不穿过标题、不含接下来的章节，保留被拒绝的小节。通过命令确定的类型和格式重新检查。先比对全部词元的 UTF-16 位置，再在 Physics 5% 和 1% 档核对每窗位置、文字指纹、类型、方法、原始读数、参考线和决策。没有合适阈值时应保持该状态。记录未能提取、无法比较、发生变化的全部计数。凡有错误须归因，存档首次核对，再复验。
- 仅核验主窗口，整篇论文的论证、图及引文关系、短语上下文、跨节校准、修订与篇级阅读本来就需要全文，不要求截取后具有相同的语义结论。与 272 步历史重建分开记录。实际扩展安装、Webview 消息和移动宽度的界面另行测试。

## 46　起草相似性用于编辑稿是否仍有参考价值

补充分析，事先已看过第 2、14、29、43 节的结果。以下范围于读取笔记起草对照在量子修订和 GEN 上的分数之前确定。只检查已交付的可选功能，不择优合并通道、拟合新参数或为测试样本重定阈值。

- 从第 29 节锁定的 115 篇量子摘要取回初稿和自然修订。前 60 篇同时有本主会话基于初稿完成的独立轻度编辑和结构重写。原样保留全部材料和无法打分的原因。主比较要求自然修订、轻改、重写均能由同一套三种程序评价。另列初稿与自然修订的变化，单独列出全部可评自然修订。
- 补充对照取第 43 节 GEN 原有的 997 对生成、195 对组织调整、195 对语法标点，及同题起草 60 对摘要。每组只比较双方都能评分的论文。后者用于核对接口和读数的一致性。不同组之间不合并。源文、同篇变体和同一主题均沿用原标识。以笔记功能开发样本和校准样本的全部三种角色为参照复核散列和连续 18 个英文字母词，报告交叉命中。保留原始全表，若有交叉命中另给剔除相关整篇后的结果。
- 用应用手动 Abstract 入口，Physics，5% 主档和 1% 补充档。主方法为 Compare with drafts from notes 的原值，对照为 Archive rank 和 Rank + phrasing。必须有唯一同一完整可比窗口，使用同一正文。保留 120–260 词边界，不能截长补短。在未筛选分母上同时给出各稿型的可用数，严格配对里报告越线数、原稿每千词报警、检出、AUC、与对照的配对差，以及对照未报但笔记功能越线的原稿与变体数。原有主提示不变。
- 率用 95% Wilson 区间，配对差与 AUC 以论文为单位有放回重采样 2,000 次，按组固定种子。差值是原校准线下的实测差。小组在相同目标下的实际误报可能差别很大，不给出最优方法。无跨比较显著性主张。没有新参与者，本主会话同时是开发样本与本次修订的起草者，可能识别特定写作者而非 AI 编辑。

### 第 46 节的失败与后续比较

原定三方主比较没有共同样本，仍按此报告。早先锁定的 60 份重写全部短于 120 词。事后独立列出在原 60 篇中只要求自然修订与轻改都合格的配对比较。原稿、初稿、措辞和阈值一律保留。该比较限于轻改。

## 47　另一组量子摘要的长度补测

第 46 节已知结果提示需要验证可选笔记对照的长度覆盖。以下补测在接触新增改写稿之前约定。采用第 29 节固定的 115 篇中的第 61–115 篇，全部进入。它们的公开版本已经用作自然修订对照，已知汇总效果。本节有新撰写的版本，没有新增独立写作者或新的盲测论文。后 55 篇与前 60 篇分别报告，不把第 46 节的空分母改为本节结果。全程禁用其他起草者、外部评审、网络投递和新模型训练。

1. 当前唯一开发主会话只阅读第一版，每篇独立完成一组局部语言修改和一份结构重写。轻改保留原叙述次序和实质内容，针对实际语言问题改动少量短语或分句，用唯一可定位的替换对保存。重写以物理读者更易读懂研究问题、物理机制、主要结果和边界为目的，保持来源给定的对象、数值、证据类型和适用条件，不凭空增加结果。
2. 重写目标约 125–170 个有效英文词。尽量与初稿长度接近。可在封存前仅核对句义、位置、替换合法性及正文词数，记录字数修订。信息不足以支持目标长度时保留较短稿，禁止补写空话、拼接原段或为越线调整。所有 110 份衍生文本先封存再打分，不按检测结果换稿或换题。数据留本地。原摘要不随包重复发布。
3. 主要比较以自然修订为对照，分别与轻改及重写配对。预设三稿共同口径，需三个终稿同时满足第 46 节的 120–260 词、唯一可比窗、正文与位置一致约束。比较笔记起草相似性、档案排名和排名加措辞，Physics 的 5% 档为主，1% 补充。另列只要求自然修订与重写可比的结果，以及两者有效长度绝对差不超过 10 词的子组。保留初稿不在 120–260 范围的样本并分列。先看各组原稿、两类编辑的越线与漏检计数、共同分母和跳过原因。区间与第 46 节相同。复核开发与校准材料的重复，不以结果改变应用规则。
4. 第 29 节的六种统计及两种本地分类器用法保持原样，原始版本和全部三种终稿均需为完整 80–360 词且没有截断。单列其共同分母及其与主比较的交集。这一比较沿用原来对修订稿校准的阈值，与普通 Physics 档分开。按前述试验报告配对差、区间、AUC 和改动幅度。新生成的文稿由原主会话撰写，不能用以推断其他模型或作者的实际写作来源。各来源和任务的比较都只作诊断。
5. 运用同一程序和阈值检查全部组，保留逐项读数、局限和失败。出现空分母时不返回 0% 检出率。对两个批次的差异只能描述，文本内容、初稿、目标长度与写作要求均有不同，无法单独归因。

## 48　同一段文字的读数会受其他窗口影响吗

第 47 节已观察到相同摘要在不同批次中的实数差异。本节在取得以下重新分批的读数前固定试验。两个本地分类器独立运行，模型和分界线不变。唯一研究问题是输入未变的位置会否出现新的分差、排名变化和越线翻转。覆盖全部预定输入，不按先验离界线的距离挑选强弱，不把重复运行当成新的准确率样本。

1. 从时间迁移研究中保留所有标为完整、未参与早先拟合且没有先前重用标志的输入。完整摘要限 80–360 词，引言和带图号的正文各取既定 60 或 120 词窗。早期 3,625 个位置，涉及 909 篇，部分参与既定阈值校准。较晚 2,051 个位置，涉及 466 篇。另取第 47 节 55 篇四种版本共 220 个输入，使用当前应用的排版结果。按研究来源分开，保留同文、相邻长度及同稿版本之间的关联。
2. 使用交付的分类器会话。新输入各单独作为请求，随后在每个来源内按原先顺序每 32 个位置成组。每组检查冷缓存、反序读取热缓存、从空缓存删除首项后重算、在保留原缓存时删除首项四种情况。末组照常取剩余位置。此组的顺序和删除操作用于数值压力测试，不能解释为同一篇真实论文发生了这些编辑。重新分组前另按固定散列重新排列整个来源，再以 32 个位置请求一次。所有未变文字均以分类器输入的 SHA-256 校验。
3. 以按原顺序的 32 个位置冷缓存分组为参考，逐项比较单独送检、重排、删除首项重算。复用缓存必须与原位置分数逐项完全相同。另按设备记录初始化和请求时间，只作本机吞吐参考。分别看未截断样本中边际原分数改变数、绝对变化中位数、95% 和最大值、参考百分位变化数与报警状态变化。所有档位按原 General 和 Physics 下 5% 与 1% 阈值，严格大于为越线。跳过值如实列出。按篇和位置列出翻转分母与两个方向，不合并重叠窗口。早期样本中距离阈值近的例子用来观察失败，不能作为部署频率。
4. 不根据结果修改主阈值或模型，不根据多次评分选择最低值。若发现不稳定，补充可重复检查和使用建议，不隐去原读数。每条路径的原始边际、通道数值和截断状况留作本地核验。

## 49　同一段文字得到两种结果时如何复核

**2026-12-24 05:23 UTC，计算联合分布之前。** 作者按两个检测器各自的设置复查，可能只在意任一项报警，也可能只相信共同报警。已知第 4、10 节的单项表现、同题稿四种方法的合计遗漏，因此这是历史条件复查。保留此前各单项的全部结果。没有使用独立新论文，不从中选择阈值或批准新规则。

1. 对 [transfer](results/transfer.json) 里严格筛查的 IDMGSP 改写原稿对，取 120 词引言开头和完整摘要，各列全部与 quant-ph 子组。CC 编辑标签按章节使用。另列 [AIGTxt](https://data.mendeley.com/datasets/y9bj7734vf/1) 的原文、重述、混合三种材料均合格的记录。中间 120 词可能来自引言、背景或文献回顾，记录不能恢复独立论文。重述和混合共用同一原稿，不合并。再照第 10 节复查已存档的 40 篇同题起草，即完整摘要及前 120 词的引言、图解读。按原有分组处理，不新筛掉重合或困难的样本。这里也不是重算第四种措辞信号。
2. 同一行分别取快速检查（摘要排名或正文对照）、Desklib、Lukkinen 的固定 Physics 阈值，两档均按严格大于计算。先独立核对每个单项、每个原稿和变体分母与对应存档一致。再列出每一臂的三位判定联合分布、两分类器都报 / 只有一款报 / 都没报。更换组件改变的分数不能相加，联合计数不用独立性假设。分歧和并集、交集仅描述看过两份意见后的复核量，不给它们分配新的概率或误报保证。
3. 另问快速检查没有报警时，两款组件能补回多少漏检，又会引入多少新报警。同时报告相对于同一完整队列的增量和在未报子组内的比例，后者分母为零时留空。在各自原稿与变体间核对是否指向同一篇对照。列出独有的提示、共同报警、仅变体报警、仅原稿报警和两款都不报，给出计数、Wilson 95% 区间、每千有效原词报警量和原稿至变体变化的成对差区间。不要把同题两篇稿解释为编辑前后。所有比较为事后描述。保留源文件指纹与分组对照，拒绝把缺失、截断、阈值不适用当成低分。

## 50　作者输入整节时，固定片段上的结论是否成立

**2026-12-24 05:30 UTC，重新送检前。** 第 4、5、10、43、44、48、49 节使用过部分相同语料、汇总和分数。在重新测试交付版的直接输入之前冻结这一项。测量对输入操作的敏感性，区分首窗、任一窗和整节参考。此次不是未见论文上的精度提升试验。不能用新的比较更换检测阈值或排除困难的例子。

1. 对本地存档 [IDMGSP](https://huggingface.co/datasets/tum-nlp/IDMGSP) 已配对的 4,000 篇原稿与 CC 稿，取标记为编辑的全部 3,000 对引言和 1,000 对摘要。每类保留完整来稿总数。主要比较仍用第 49 节已经固定的 2,712 对引言和 868 对摘要及其中 146 和 53 对 quant-ph。另查此前因篇幅未进入固定比较、有两版有效入口且未被原重复或重合筛查排除的记录。原重合论文也走检测程序并单列，不能混作新样本。按文献号整组核对。无句内来源标签。
2. 直接将原始字段按应用换行规则变为 LF，不粘贴人工标题，采用交付的 `auto` 文件格式和明确的 Abstract 或 Introduction 正文类型。取实际 `analyze`、`prepareLocal`、`inspect` 与应用的引言汇总函数。使用默认 Physics 快速、Desklib 和 Lukkinen。每篇每版分别组织请求，分类器保持加载但清空跨文缓存，禁止与相邻文章混为一批。两个预算共用同一读数。保留空输入、无参照、截断、不适用等状态。原文、完整分类请求只用于本地复核，发布记录仅含位置、标签、数值和指纹。用源文件哈希核对输入，并固定运行环境、分类器修订和调用路径。
3. 按每篇每版实际出现的第一个窗口检查，若该窗不符不顺延。主表只用事先配对且快速和两款分类器对相同主窗有可比读数、首窗属于预定角色的完整对，另列所有有可用窗口稿件的情况。对比旧固定片段、现在首窗与现在任一窗口。逐项分解原稿及改稿的提示数、增加、消失、两次都报及都未报。按首窗有效词、输入是否相同和分数差拆分。报告相同口径报警数、每千原稿可比词报警窗、可比词比例、初始与保留分母、截断和跳过、按论文计的配对差区间。单看引言时再固定满足实际组级参考的相同对，比整节与任一引言窗。组级阈值只对足够长的组启用，不能把未评估当成未报警。
4. 使用旧分数作对照时，保留旧批次的真实值。分数变化可能来自断句、格式、数值、批次和版本，不能全归于某一种原因。若两次输入相同且只做了数值变化对照，明确单列。统计时另看三种算法的联合分歧，不产生新联合阈值。报告两档 95% 区间、不同编辑任务和量子子组，用整篇原稿与改稿作为抽样单位。只说明当前样本与交付环境。

**05:33 UTC，输入复核补记。** 8,000 个字段中 31 个未形成任何可送检输入。1,000 对摘要论文也出现在 3,000 对引言之中，前述两组不能相加。已看输入覆盖和快速参照是否可用，尚未比较结果。另按相同论文号取两节的主分析交集。各算法分别报告摘要、引言和任一节有提示、两节都有提示的原稿与变体计数，分别比较引言任一窗和有资格时的引言组级判定。用共同分母，绝不把两次决策当作独立试验。两种类型共享的论文仅算一次。

**05:34 UTC，只见输入篇幅的后续诊断。** 全部引言的原稿、变体平均为 424.62 与 290.23 个有效词。窗口数量本身会影响“至少一处越线”。除完整分母外，按事先配对的两版是否有相同可比窗数分组。另作同篇的前 min(两版可比窗数) 个同序窗口均已通过可比性核对时的配对，对照整节任一，报告在末尾多出来的窗口才出现的提示。仅用该节的字数长短区分原稿和变体也可能得到高 AUC。将负有效词数作为唯一的篇幅参照，单列其 AUC 和配对区间，绝不把长短作为产品中的来源依据。

**05:38 UTC，字符和组批对照。** 观察到旧引言原稿的 2,712 个 120 词输入中，另 333 个新首窗仍为 120 词但送检字符串不同。全组快速检查提示数量已知，两款组件的逐稿结果仍在计算。追加拆分诊断，不替换主表。按第 49 节全部原对，逐一取旧的实际送检字符串与本次首窗的实际文本。两版均按源 SHA-256 核对。相同输入、仅末尾标点不同、其他同词数改变、不同词数改变、无合适首窗分别列出。只把本次 `signals.js` 明确列出的尾部标点作为这一类。逐条实际调用两款本地分类器，每个不同的输入在清空缓存后单独送检。同文复用同一个逐条分数。按每种判定实际阈值看以下相邻状态。

- A 为原研究旧输入及原得分。B 为同一旧输入在交付的本地组件下逐条的得分，同 A 阈值。改变硬件、数值或调用路径都有可能造成差异。
- C 为同一旧输入逐条得分，改用本次首窗的实际阈值。D 为本次新输入逐条得分与新阈值。E 为本次逐篇组批的首窗得分与新阈值。
- 逐项报告 A→B、B→C、C→D、D→E 和 A→E 的分数或判定变化、是否相互抵消与有几次属于多步改变。用当前稿件的主分析共同配对。任一版本缺少适用阈值、组件截断或首窗不一致时单列。若只有尾部标点发生变化，可说明在固定该对输入及运行条件下的实测差异。不能将分数差解释为作者身份或声称改标点能普遍改变判定。

**05:59 UTC，已见整节提示率后的排序补充。** 事后比较同一实测原稿提示率下的检出，不能作为预注册或独立验证。沿用主表原稿和 CC 稿的相同可比对。引言限两版都达到整节参考，另列两版可比窗口数量相同者。摘要限各版只有第 0 个窗可比且都是 `abstract0`。保留量子子组、原分母和排除数。取交付 `summarizeGroup` 已算的三类引言读数，即依原 5% 或 1% 窗口预算产生的标记词覆盖、所有可比词的平均参考百分位、最高四分之一可比词的平均参考百分位。摘要只取该窗原分。用生产代码复核排序输入。各算法入组论文须完全一致。

以原稿为参照，报告 AUC（并列计一半），原稿提示率为 5% 和 1% 时插值的变体提示率及各自从零至该点的平均值。留存交界并列的两组数量、对应的严格与宽松端点。特别标出不到一篇的误报预算。按同篇两版成对抽样，所有算法、汇总方式及档位共用 3,000 组有放回重采样，列点估计、95% 百分位区间、相对同汇总方式的快速读数、相对同引擎 5% 标记词覆盖的差。区间只反映测试论文波动，不含重新校准或跨学科外推。不给出从测试集反求的阈值，不改变产品设置。结合原稿、改稿的篇幅差异、离散并列和已观察结果来解释。

**06:02 UTC，已有参考线的转用检查。** 已见上项事后排序及第 5 节部分历史结果，不能视为独立测试。先读第 5 节构建的 `results/paper-summary.json` 内 physics1 的已有引言覆盖、均值和四分之一参考，核对与该时参考组和交付版覆盖阈值的一致性，不重设参数。对上项所有引言对，保持三法、两档、两种计数单位和严格大于不变，分别应用三条原有线，核对覆盖与默认整节判定逐篇一致。按两臂给出实际提示比例、Wilson 区间、切换方式的配对增减及差值区间。另从原始分数复查历史 physics2 和 strict 引言对照、短中长分层与来源重合情况。检查当前论文和历史校准的可核查论文 ID 关系、可能的筛选差异，注明未核对项。实测原稿报警超出名义预算时，无论事后排序表现如何，都不能以此宣称可安全替换。仅作已有指标的应用边界检查。

## 51. 在不同来源上复查引言均值和混写，2026-12-24 06:07 UTC

第 50 节 IDMGSP CC 的整节比较和同误报回看提示，Desklib 百分位均值可能比单窗标记覆盖更能识别整段改写。原稿等窗数分组出现反例。先前已见 AIGTxt 和年代数据的部分固定片段、IDMGSP 拼接版和一些历史误报数。此项在重新解析、计分和调取分组统计之前立项。属于跨任务压力测试，无独立前瞻或人类盲审。输入和原阈值锁定，不据此反推新阈值。

1. AIGTxt 全部 3,607 组的原稿、改写、混合版本按一组同时复查。第 49 节为居中片段。本次按应用的无标题引言入口，整份送入。原料还包含背景和相关工作，不假定都是引言或完整文章。保留 11 个原数据领域标签，另列天文和天体物理。按三版共同可评估、两版单独可评估、三版等窗数再查。另取 IDMGSP 没有标记引言编辑的 1,000 份原稿引言、另外 1,000 份独立起草引言。两者按不同论文抽样，严禁配对计算。它们与第 50 节 3,000 个引言论文号按来源内分开。
2. 时间试验较早和较晚的两组 PMC 量子主题论文，保留全部 913 与 466 份有完整缓存的文章。用第 44 节当前小节入口实际使用的 `locate`，取第一个有正文的引言小节。无合适正文、解析拒绝、不同文件格式、不可比时单列。只按原稿负对照查误报，不推断是否人写。核对与既有 physics1、physics2、strict 的 PMC ID 和可用 DOI。所有渠道按原重复规则，再排除与第 5 节校准全文或已知拟合和校准片段重合 18 个连续词的论文。采用原来掩码和分词方法。AIG 同组任一版重复则整组筛除。公布各步分母、截断并给出未筛结果。不能排除不同版本、翻译和训练来源重合。
3. 按第 50 节分窗，每稿独立组批，实际调用两款本地分类器，并用原始前端与独立计算交叉核对。只比较首窗可比、全部可比部分属于引言且三法在相同窗口能给出引言级读数的文本。至少 150 个可比词、至少两窗。按三个方法、两档，直接用第 5 节的三条历史线。另列任一窗。给出提示、检出、Wilson 区间、均值相对覆盖的增减与配对差，分开报告篇幅、按领域及跨年代的误报。AUC、相同实测误报率时的检出与差的区间按论文重抽 3,000 次，留存并列。不同来源绝不相加，分组较少时不主张低误报稳定性。
4. 首要比较为 Desklib 在 5% 档的固定均值与固定覆盖，先看整组原稿实测是否超过 5%，再看配对原稿代价、改写和混合稿检出变化。任何主要原稿组超预算，或者改写与混合稿不都具有正的配对检出差下界，都保留现有提示及已显示的描述性均值。即使全部满足，仍需独立证明误报控制和真实量子稿编辑效果后才可更改默认。其他读数作诊断。不能将实验结果解释为混写范围已准确定位。

**06:14 UTC，开始对完整材料打分，已看到窗口数量和重复筛查。** 按第 50 节把负有效词数单列为篇幅诊断。排序部分对 AIGTxt 共同三版及其等窗数、所有领域、双版可比、包含重复的全集，同时对 IDMGSP 的独立两组都做成对或分组抽样。给每种汇总排序相对 5% 单窗覆盖排序的差。较小分组尤其注意并列。三个主要原稿渠道为 AIGTxt 三版共同组、IDMGSP 原稿和两个 PMC 时段，后者分期判定。任一超出 5% 就未达到替换条件。不会用无法打分的样本补零。混写位置仍需要另外的逐词标签。

## 52. 跨版本同一完整输入对照

[同文对照方案](version-plan.md)于 2026-12-24 06:23 UTC 单独保存，随后对同一批原始输入运行旧版。用相同保留分母核对 1.1 和 2.0。比较时保留 1.1 的离散覆盖与连续排名、2.0 的实际整节高亮决策及平均百分位，分开报告实用设置与同误报回看。

## 53. 先找出可以核对的混写位置

2026-12-24 06:44 UTC。第 51 节的固定均值在混合任务上丢失了部分检出。已经看到组级结果，也粗查了三份材料按字母数字分词后，3,607 组中有 3,586 组的混合稿与另两稿分别至少有一个另一边没有的十词序列。该初查没有使用计分词边界，也没有划定位置。本节为已见材料的诊断，不作新校准或盲测。

1. 直接使用同一行 AIGTxt 的 A、B、C 三稿，按第 51 节实际解析器与每稿规范文本摘要核对。只比较原文中识别出的正文词，保留大小写，数字与字母逐一匹配，段落内连续十词为主设置，另用六词和十八词观察匹配长度的影响。每个词若落在任意合格串中就记为匹配。同段内允许跨句，关键标点、公式、负号、单位、引文与原始形式须另行查看。分别列只与 A 形成长串、只与 B 形成长串、两边都有或都没有。短于设置的片段、同义改写和不可见公式不能据此归属。
2. 主比较使用第 51 节 AIGTxt 三版均能计分且排重的 2,422 组。另列所有 3,607 组、等窗组、天体物理组。在每个目标稿只计一次每个正文词。对实际交付的提示窗与只匹配 B 的位置核对。只匹配 A 作另一类。共同和无法匹配的词分别计数并排除在精确率、召回率与 F1 的分母之外。先限制三法在混合稿共同有参考的词，再补充包括未检查位置时的召回。另列有两种位置的组数和提示窗同时覆盖两个位置的情形。把快速、Desklib、Lukkinen 的 5% 和 1% 档都保留。另按组内整节是否越线考察如果作者只回看整节越线稿会漏看多少位置。绝不把整节越线当成每词高亮。
3. 不向任何分类器提供 A 或 B 作为 C 的证据。相同设置下三种方法共用第 51 节的真实分窗与原分。检验找到的 B 独有词是否超过按相同复核字数在同一篇内均匀抽查的期望。这个差通过保留每篇的高亮词数并置换篇内可判位置来定义。另算三千次按论文重抽的区间。标注为文字复用代理任务。数据源没有标注每字作者，不能将此结果作真实人机边界、学术诚信或 AI 定源准确率。
4. 在线性扫描的实现之外，用独立的穷举短串方法验证所有位置、四类互斥性和原文坐标。对重复词串不能假装唯一出处。用人为可知的换序、跨段、含公式、符号反转、相同与重叠片段和完全无匹配测试。产品作为独立查证方式使用，需要作者提供三份文本，不能改变现有得分、阈值或原件。

## 54. 同一段文字交给两种分类器时，如何控制误报

[共同预算方案](shared-plan.md)于 2026-12-24 07:25 UTC 记录，先于共同预算计算。保留第 41、49 节的原始数据与设定，补充有限校准样本和等分预算的比较，先看实测误报和配对检出。既有样本上的后续诊断不充当新盲测。

## 55. 同一起点多选一个词

[选区方案](edge-plan.md)固定原稿与改写组、两种图段取法、四种长度边界、共同分母和 5,000 次论文重抽。筛选核对分词和原文位置。连续三步分别报告增加和消失。只在 89→90 词且两版都各有一窗时交换两套参照，另看整窗重新划分带来的移动。摘要的首次可评不能算翻转。已看过原文的整节实验，所有前缀结果均属回顾性稳定性分析。

[两稿位置方案](edge-location-plan.md)预先给出验证位置的已知对应关系以及导入报告的抽样。另将实际界面给出的长度解释与独立计算比对，说明何时无法评估、何时只换对照就会改变判断。这项软件校验沿用同一批读数，不能当作新的独立效果验证。

## 56. 两稿界面的对齐与提示负担

[整稿和句对方案](natural-plan.md)先固定 10 词主比较及 6、18 词的敏感性分析。按论文成组，5,000 次重抽。test 的错位和复合词问题触发[追加复核](ambiguity-plan.md)，另看 dev，同样公开无法核对的部分。两批资料均参与过研发。原有位置、CSV、检测结果和阈值保持不变，第二次只检查附加提示。
