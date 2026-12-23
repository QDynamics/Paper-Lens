# Using Paper Lens

[Overview and downloads](../README.md) · [Privacy](PRIVACY.md) · [How scores work](../research/METHOD.md)

## Choose the text to review

**VS Code desktop.** Select a section before opening the tool or leave the selection empty to load the entire active file. Press **Ctrl+Shift+P** on Windows or Linux, or **Cmd+Shift+P** on macOS. Run **Paper Lens: AI Detector**. For a multi-file LaTeX project, open the source file that contains the prose. Paper Lens does not follow `\input` or `\include`.

**Browser.** Open the downloaded HTML file. The filename menu lets you open a UTF-8 text, Markdown or LaTeX file up to 2,000,000 bytes. You can also choose **New draft** and paste a passage. The built-in abstract matches [examples/abstract.txt](../examples/abstract.txt).

The initial result is a local style scan. It needs 30 English prose tokens after masking. Equations, citations, comments and code can reduce the count. Decimal values and hyphenated words may count as more than one token.

## Bring in a website report

If you already have a report, start with step 2. To practice without sharing text, use the [fictional report](../examples/report.txt) with the example abstract.

1. For a new analysis, choose **Copy** and then **Open Grammarly**. Paste the text you want to share on [Grammarly's website](https://www.grammarly.com/ai-detector) and run its detector. Use the same revision and selection in both places.
2. Return to **AI Detector → Import report**. Paste the English summary and the passage previews, or open a UTF-8 text report. In VS Code on Windows, you can also paste an image with **Ctrl+V** or open a PNG or JPEG.
3. Verify the percentage, counts and strength labels. A screenshot can misread digits, words or mathematical symbols. For a long list, append more screenshots from the same scan. Choose **Clear** before starting a different report.
4. Choose **Use report**. The bar shows the imported percentage. Counts refer to the entire report. The matched preview count tells you how many excerpts the app found in this draft.
5. Click a strength to filter matches. Click the same strength again to see all matches. Use the arrows to move through them. **Go to passage** scrolls to the highlighted text and **Select text** selects it for editing.

### Text report format

```text
Possible AI text detected 34%
3 passages, 1 strong, 1 moderate and 1 weak

Weak | We performed an analysis of 600 trials at each separation.
Moderate | These results highlight the importance of spatial correlations in the design of quantum sensors.
Strong | Our method offers a significant improvement over conventional measurements and paves the way for applications in imaging.
```

The percentage and labels in this example are invented. A strength on a separate line above its preview also works. Use one summary per report. A percentage alone displays the reported score. Highlighting requires an excerpt. You can import up to 1,000 previews and 500,000 characters per report. Text files have a 500,000-byte size limit.

### Understanding a partial match

Paper Lens searches for a unique run of letters and digits. It ignores case, spaces and punctuation. A **Partial match** marks the portion it could locate. Repeated or overlapping excerpts may be skipped. Mathematical expressions that differ only by a sign can look identical to this search. Inspect the original formulas before editing. The app does not infer an unseen passage boundary from a cropped card.

Windows screenshot recognition runs locally using Windows PowerShell and the Windows OCR engine. Use an English sidebar with legible text, ideally cropped to the summary and cards. Keep each image at or below 12 MB and 36 million pixels. If your system does not have a compatible recognizer or cannot run the script, paste the report as text.

## Review, edit and save

| Tool | When to use it |
| --- | --- |
| **View local** | Compare a report with the offline model on the same text. The two percentages use different methods. |
| **Review** | Inspect an edit for concision, support for a claim or sentence flow. Check that a proposed edit keeps conditions and uncertainty intact. |
| **Style** | Paste a similar reference passage to compare sentence length, repeated phrasing and reporting conventions. The reference stays separate from the draft. |
| **Model** | Select 90–250 prose words from an English abstract. The number ranks the passage against an archive. It is a different measure from the detector percentage. |

After an edit, the previous score is cleared. **Find prior previews** locates remaining excerpts from the last text or screenshot import. Run another check for a current score. The reference lasts only in the open panel.

For LaTeX, write a literal percent as `\%`. The local parser treats an unescaped percent as a comment in LaTeX mode. The parser cannot understand every macro or a selection beginning inside math. The web report and optional connector may include raw LaTeX.

- **VS Code** — Choose **Apply to VS Code** and save in the source editor. The panel checks that the original document version and range still match. If you see **Source changed**, copy the panel draft somewhere safe, reopen the source and reconcile the two versions.
- **Browser** — Use **Copy** or the filename menu's **Download a copy** before closing. The app has no autosave.

### Editor commands

| Command Palette entry | Effect |
| --- | --- |
| `Paper Lens: AI Detector` | Open the detector for the selection or active file. |
| `Paper Lens: Review Writing` | Open the same panel on the Review tab. |
| `Paper Lens: Toggle Inline Suggestions` | Turn local editorial diagnostics on or off for the active file. Use **Ctrl+.** or **Cmd+.** to see available fixes. |
| `Paper Lens: Disconnect Grammarly` | Clear the optional connector's locally stored credentials. |

## Optional direct check in VS Code

Choose **Check with Grammarly**. Review the source name, character count and request count in the confirmation prompt. The text includes all comments, equations and other content in the panel. Each part needs at least 30 whitespace-separated words. Longer drafts may use multiple requests. If you proceed, complete the browser authorization when asked.

The [Grammarly MCP server](https://developer.grammarly.com/grammarly-mcp-server.html) supplies a score and binary flags. For several parts the displayed score is an average weighted by the length of each part. The bar in this view describes the word coverage of returned passages. The screen also shows the individual part scores.

| Symptom | Next step |
| --- | --- |
| The site says MCP is unavailable, or sign-in times out | Choose **Cancel**. Use **Open Grammarly** and **Import report**. The web editor can work even when the direct connection is unavailable. |
| An account limit is reported | Wait for the account limit to reset. The local scan and import still work. |
| The score appears but nothing is highlighted | Include the previews in the report, check the draft revision and look for OCR errors or repeated wording. |
| Counts disagree | Compare each number with the original. The three strength counts must add up to the reported total. |
| The VS Code command is missing | Confirm that the extension is installed and enabled in the current profile. Save your work and run **Developer: Reload Window**. |
