# What Paper Lens measures

## Three sources of detector results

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
