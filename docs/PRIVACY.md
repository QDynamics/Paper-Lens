# Where your writing goes

[Compare reports](Compare.html) · [Draft comparison](Drafts.html) · [Benchmarks](Benchmarks.html) · [Section comparison](Sections.html) · [Version comparison](DetectorVersions.html) · [Third-party notices](../vendor/NOTICES.md)

In the desktop kit open `Start.html` at the top level. The complete source archive also contains `docs/USAGE.md` and `docs/DEVELOPMENT.md`.

You can review the example, scan a draft, compare a reference and import an existing report offline. The app does not run a background detector service. It does not use your browser cookies to call Grammarly.

| Action | What happens |
| --- | --- |
| Open a file, review writing or compare a reference | Paper Lens processes the text in the local application. The reference does not retrain either model. |
| Check Current Section | A local parser reads the active document to locate the section and validate the boundaries. The review panel receives the extracted body, its role, display name with line numbers and format. The direct online connector is disabled. Applying an edit replaces only the reviewed range. |
| Combine LaTeX files | The project view resolves literal includes only from the supplied sources. In VS Code these are already open documents. It does not compile TeX. This view cannot send the combined file to the connector or write it back across sources. |
| Compare Two or Three Drafts | VS Code passes the selected text or the entire active document as C. Open additional text and report files one at a time. Comparing A and C omits B from the worker request. Switching the mode keeps manually entered drafts on the page until you clear it. This command has no write-back, remote connector or classifier process. |
| Science, Versions and Reader check | Evidence data, the displayed image, the earlier draft and reader responses stay in this panel. The app does not extract text or interpret pixels in an attached scientific figure. Clear responses between readers. |
| Run on device | After separate setup, the extension passes the eligible prose windows to the chosen local text classifier through a Python child process. The command-line analysis uses the same route. No API key or listening network service is needed. |
| Export windows | Creates a **plaintext copy of manuscript prose**, sometimes repeated in overlapping contexts. Anyone with the file can read it. The separate score file contains scores, runtime information and a fingerprint. |
| Report or command-line JSON | Includes input fingerprints, settings, offsets, section titles, terminology, scientific numbers, short quotations, citation keys, series names, metadata and possibly relative project filenames. It omits the complete drafts, raw point arrays, image bytes, reader responses and imported website report. Keep this file private too. |
| Text checklist | Preview is generated in memory from the same report. Saving writes a shorter file with fingerprints, locations, headings, limited examples, scores, evidence labels and values. Project filenames can appear. Close the preview to clear its contents. The app cannot remove a saved copy, a browser download, a synced file or terminal history. |
| Import text or a screenshot | The importer reads the selected file or pasted content. In the Windows extension, image data goes to the local Windows OCR engine through a PowerShell process. Review the extracted text before using it. |
| Copy or download | **Copy** puts the draft on the operating system clipboard. **Download a copy** writes a file through the browser. Your normal clipboard sync and file backup settings still apply. |
| Apply to VS Code | The extension replaces the reviewed range in the open document. Editor undo, autosave and filesystem sync operate normally. |
| Open Grammarly | Your browser visits the detector website. The link carries no draft content. Pasting or uploading there shares it with Grammarly. A signed-in scan may create a document in your account. |
| Check with Grammarly | The direct connector sends the panel draft to Grammarly after the VS Code confirmation. The request includes raw markup and comments. It excludes separate Style reference text, screenshots and import data. |

## Minimize what you share

For confidential research, use the local tools or import an existing report. Select just the relevant passage before opening the panel if you plan to use an online check. Review the entire panel for author names, comments and unpublished results. Check your organization's rules and Grammarly account settings before sharing. The editor's **Highlights** switch only affects display.

Paper Lens keeps its draft, reference, undo history and imported report in memory while the panel is open. It has no draft database or automatic telemetry. Closing the panel can discard unsaved edits. It does not remove original files, clipboard history, downloads, editor history or copies held by another service.

## Matching words across drafts

[Drafts.html](Drafts.html) uses a local worker. In three-draft mode A and B supply only matches. The current draft C gets its own score. In two-draft mode A and C each get an independent reading. You can use two saved reports from matching settings. Each report may contain excerpts and scientific data. The viewer checks the text and window locations before using the reported readings. This cannot authenticate an imported classifier result. The table export includes offsets, categories and numeric results without manuscript text or filenames. It can still reveal the location of edits. The browser uses a file download, while the VS Code command copies the table only after an explicit request. Your operating system may synchronize that clipboard.

Clearing a comparison discards the visible drafts, the worker and active links to the editor. This is not a secure erase operation. Changes to a file chosen through a dialog do not reload that copy. Explicitly select a changed version again. For C opened from VS Code, changing the original editor document disables navigation from the old comparison.

## Comparing saved reports

[Compare.html](Compare.html) reads only the files you choose. It checks the declared text fingerprint and main window locations. It cannot authenticate a report. Optional source text is shown only after a local fingerprint and location check. The CSV download omits manuscript text, embedded notes, filenames and the draft fingerprint. Its locations and scores can still identify parts of a paper. Clear closes the in-memory comparison. It leaves your exported files and browser download history alone.

The benchmark, section and detector version pages contain fixed counts for groups of previously analyzed papers. They have no draft input and request no network connection. The separate research replays for whole sections and nested selections retain identifiers, numeric readings, positions, labels, lengths and hashes. They omit each passage and the strings that went to the local classifiers. Article identifiers, hashes and location patterns can still link records to their source. No private draft is needed for these experiments.

The optional CLI setting `--check-batches` scores each distinct eligible main window in a fresh local process after the normal check. Both readings appear in the same private JSON report. The second pass does not send text to a service or change the primary score.

## Optional local classification

The default quick scan uses only packaged code and statistics. Running setup with the explicit install flag contacts package registries, the PyTorch wheel host and public classifier file hosts. Installation is separate from manuscript scoring. It creates an isolated environment and local weight files under `%LOCALAPPDATA%\PaperLens\v2` on Windows or `~/.local/share/PaperLens/v2` on other systems by default. This directory can also contain separately downloaded public research materials. Keep it under your own control. No installation is started by opening a manuscript.

The packaged runner verifies the pinned classifier files, disables network use by the model loader and loads local weights. Each extension panel can keep a worker and scores in memory between requests. Close the panel to dispose of that process. Removing the VS Code extension alone does not remove the separately installed environment or exported data. Running the offline score utility with the same input creates another file. Store both files outside synced folders and remove them when the work is done, subject to your retention requirements.

The input fingerprint checks whether the windows supplied to a classifier match the displayed revision. It does not authenticate the person who supplied an imported file. Local JSON marks such scores as `imported-unverified`. The draft fingerprint and the evidence fingerprint may allow two reports to be linked. Do not treat hashed inputs or offset-only reports as anonymous.

The local research scripts are independent of the application. Fetchers download public datasets for verification. Use a dedicated cache and never place manuscripts, personal reports or credentials in the benchmark directories. The offline release contains derived measurements, synthetic fixtures and links to source datasets. Real reader responses were not collected as part of the software checks.

## Direct connector

The extension requests the `grammarly:mcp:all` scope and calls only `check_ai_generated`. The [connector code](../lib/grammarly.js) uses OAuth with PKCE, checks a random state value on the loopback callback and limits its outgoing requests to the Grammarly API and authorization hosts. The VS Code extension host keeps the client registration and tokens in SecretStorage. The webview receives detector results and progress messages.

Choose **Cancel** to stop further work. Requests already sent may have been processed. **Paper Lens: Disconnect Grammarly** deletes the extension's saved connection details. Provider-side authorization and existing website documents are separate. Consult [Grammarly's MCP documentation](https://developer.grammarly.com/grammarly-mcp-server.html) for account limits and data handling.

If reporting a problem, reproduce it with [the fictional example](../examples/abstract.txt). Remove private manuscript text, sign-in URLs, tokens and personal details from any screenshots or logs.

## Optional comparisons and earlier versions

The subject, drafting-session and three-paragraph views use local counts, weights and comparison tables. A term from an eligible paragraph can appear in the JSON report with a signed score and a location. Even when a report omits the complete manuscript, short excerpts, file names, linked measurements and their combination can disclose unpublished work. Keep it beside the draft and use the same access controls.

The full-paragraph Desklib option adds entire eligible, masked paragraphs to the local input as well as the standard windows. An exported score request can reconstruct most prose. Delete exported inputs and generated score files yourself when no longer needed. Avoid shared or automatically synchronized locations for sensitive research.

The earlier version stays in memory for the active comparison. Linked changes and their offsets can reveal a previous claim. The numerical review can include multiple locations per finding, with both original numbers and information about their context. The app does not upload either version, a figure image or a reader response when these local checks run. A user who chooses a separate online connector is authorizing a different operation.

The optional research reconstruction is separate from the application. Its network mode downloads public data and can request public paper identifiers. No research command requires a manuscript or a browser session. Do not mix public caches with personal drafts. Respect the source-specific conditions in [third-party notices](../vendor/NOTICES.md).

The optional **Compare historical wording** control runs on device. When active, a saved report includes identifying word pairs, term weights, positions and counts for both drafts. The earlier document does not go to the local classifier. The score uses the embedded historical table. Removing a draft cannot delete copies you already exported. The research bundle includes links to public arXiv records, developer-written experimental text and aggregates from the reported human revision studies. No user draft or actual user sign-in result was used to construct these resources.

## Sentence and panel links

Opening **Sentence & wording** in the quick scan temporarily leaves each eligible sentence out of a local copy of the scored text. The original remains in the editor. Exporting with the table open adds the baseline, remaining scores, word counts and source ranges for this window. The quick CLI can include all such ranges with `--sentence-effects`. These fields can reveal the lengths and layout of unpublished work. Neither action makes a classifier or connector request.

**Compare sentence changes** uses the selected installed classifier only after a local run or explicit file exchange. Its extra inputs contain copies of the visible prose with one complete sentence omitted per input. Keep the input file private and delete it when finished. The original batch is scored separately. The export includes raw component values and source ranges for all requested windows, including skip reasons. A selected phrase or individual word is never sent for separate local inference. The file check verifies text order and request boundaries. An imported score source remains unverified. No connector is involved.

The panel index and unchanged-sentence check keep source offsets in both documents where applicable. No image pixels are sent to a recognition service. **Read before** and **Read after** move the selection in the current manuscript. A source link indicates which text to inspect, independent of the truth of the claim.
