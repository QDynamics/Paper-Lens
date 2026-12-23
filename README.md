# Paper Lens

Review AI detector results alongside the English manuscript you are editing. Paper Lens maps Grammarly report previews back to LaTeX, Markdown or plain text. You can jump to a passage, check the scientific claim and revise it without losing your place.

[VS Code extension 1.1.0](dist/paper-lens-1.1.0.vsix) · [Standalone HTML app](dist/Paper%20Lens.html) · [User guide](docs/USAGE.md) · [Privacy](docs/PRIVACY.md) · [Build and test](docs/DEVELOPMENT.md)

![Paper Lens showing a fictional quantum sensor abstract with three matched previews and the imported report alongside it](docs/images/report-demo.png)

*The example uses fictional measurements and a simulated 34% report. You can reproduce this view offline.*

## Get started

| Choose | Install | Open a draft |
| --- | --- | --- |
| VS Code desktop 1.100 or later | Download the [VSIX](dist/paper-lens-1.1.0.vsix). In Extensions, choose **… → Install from VSIX…**. | Open a file, then run **Paper Lens: AI Detector** from the Command Palette. A selection limits the review to that text. An empty selection loads the entire active file. |
| Browser | Download [Paper Lens.html](dist/Paper%20Lens.html) with **Download raw file** and open the saved file locally. | Start with the built-in example or use the filename menu to open a UTF-8 file. |

The prebuilt files need no package installation, API key or local server. [SHA-256 checksums](dist/SHA256SUMS) are provided for both downloads.

## Try it offline

1. Open the browser app with its example abstract. In VS Code, open [the same abstract](examples/abstract.txt) and run **Paper Lens: AI Detector**.
2. Choose **Import report** and open [the sample report](examples/report.txt). You can also paste its contents.
3. Choose **Use report**. Expect **34%** and **3 of 3 previews located**. Select **Strong** to find the claim about conventional measurements. Which measurements were compared?
4. Edit the claim. Paper Lens clears the old score. **Find prior previews** lets you revisit matching excerpts while you revise.

In VS Code, **Apply to VS Code** makes an undoable edit. In the browser, **Copy** or **Download a copy** preserves your changes before you close the tab.

## Where the score comes from

| View | What you see | Where the text goes |
| --- | --- | --- |
| **Grammarly · Imported** | The percentage and counts from an existing report. Only uniquely matched excerpts are highlighted. | Import runs locally. Paste text in either app or use screenshot recognition in VS Code on Windows. |
| **Local style scan · Experimental** | The share of prose words in passages flagged by a model trained on archived RAID results. | The model runs on your device. |
| **Grammarly · Official connector** | A score and binary passage flags from the optional [Grammarly MCP server](https://developer.grammarly.com/grammarly-mcp-server.html). | Desktop VS Code sends the panel draft after confirmation. Account eligibility and separate authorization are required. |

For a fresh website result, choose **Open Grammarly**, paste only text you want to share and run the scan there. Return to Paper Lens and choose **Import report**. Opening the site never transfers your draft automatically. The direct connector has been tested with simulated responses. Live authorization remains unverified.

**Use these results as reading prompts.** The local scan can disagree sharply with the website. On one fictional paragraph, the web detector reported 99% and the local scan flagged 0%. A single comparison cannot measure overall accuracy. No detector result establishes authorship.

## More tools

- **Review** highlights wordy phrases, broad claims and sentence flow. **Paper Lens: Toggle Inline Suggestions** makes available edits accessible from the editor.
- **Style** compares a draft with reference writing you supply.
- **Model** shows a separate archive rank for English abstracts of 90–250 prose words.

See the [report format and troubleshooting guide](docs/USAGE.md), [data handling notes](docs/PRIVACY.md), [model methods and validation](research/METHOD.md) and [developer guide](docs/DEVELOPMENT.md).

Paper Lens is independent of Grammarly and RAID. [Third-party notices](vendor/NOTICES.md) cover the bundled connector dependencies.
