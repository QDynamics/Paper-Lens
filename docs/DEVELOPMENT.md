# Building and testing Paper Lens

[Project overview](../README.md) · [Model reproduction](../research/METHOD.md) · [Data handling](PRIVACY.md)

## Build from a checkout

Use Python 3.10 or later and Node.js 22 or later. Run the following commands from the repository root. The standard build uses the Python standard library, the checked-in models and the bundled MCP client. It makes no network requests.

```sh
git clone https://github.com/QDynamics/Paper-Lens.git
cd Paper-Lens
python scripts/build.py
node --test test/core.test.js
python test/release.py
```

The build writes `dist/Paper Lens.html`, a versioned VSIX and `dist/SHA256SUMS`. The checksum file uses filenames relative to `dist`. On a system with GNU coreutils, run `sha256sum -c SHA256SUMS` there. On Windows, run `Get-FileHash -Algorithm SHA256 -LiteralPath 'Paper Lens.html','paper-lens-1.1.0.vsix'` there and compare the values with the file.

The Node tests exercise LaTeX masking, segmentation, report alignment, edits, stale documents and the connector. OAuth tests use mock server responses and a real loopback listener. No Grammarly account or external detector request is needed. The Python release check verifies document links, package contents, the HTML script hash and both download checksums.

## Project layout

| Path | Responsibility |
| --- | --- |
| `extension.js` | Commands, the editor snapshot, version checks, quick fixes and the confirmation prompt for online checks |
| `ui/` | Shared webview and standalone application |
| `lib/prose.js`, `lib/review.js` | Markup masking, offsets, editorial rules and the abstract model |
| `lib/passages.js`, `lib/detect.js` | Passage partitioning, local ranks, highlights and mapping connector results |
| `lib/report.js`, `lib/ocr.js`, `scripts/report-ocr.ps1` | Text import, preview alignment and Windows screenshot recognition |
| `lib/grammarly.js`, `vendor/` | Opt-in desktop OAuth and MCP client |
| `research/` | Public training inputs, fitting protocol and validation results |
| `examples/` | Fictional input and a simulated detector report for offline testing |

The build joins the UI modules, CSS and models into one HTML document and computes the content security policy hash over the embedded script. Edit source files and rebuild. Hand-editing the generated script invalidates its hash. Offsets refer to UTF-16 code units. Text masking preserves their positions.

## Browser tests and README image

The optional browser suite needs Playwright and Chromium or an existing Edge installation. From a clean checkout, one way to isolate the test dependency in PowerShell is

```powershell
npm install --prefix test-output/browser --no-audit --no-fund --save-exact playwright@1.62.1
$env:NODE_PATH = (Resolve-Path 'test-output/browser/node_modules').Path
node test-output/browser/node_modules/playwright/cli.js install chromium
node test/browser.cjs test-output/screens
```

If you already have a compatible Chromium browser, set `EDGE_EXE` to its executable path and skip the Chromium installation. The test uses the fictional files under `examples/`, verifies all three imported previews and exercises edits, undo, navigation, responsive layouts and a simulated VS Code host. It blocks and records outgoing HTTP requests from the standalone page. To update the README image, inspect `test-output/screens/report-demo.png` and copy it to `docs/images/report-demo.png`.

## VS Code

To install the package, use **Install from VSIX…** or run `code --install-extension ./dist/paper-lens-1.1.0.vsix`. For an isolated test on Windows, run the following from the project root with VS Code on your PATH.

```powershell
$root = (Get-Location).Path
$env:PAPER_LENS_TEST_LOG = Join-Path $root 'test-output/host.json'
New-Item -ItemType Directory -Path 'test-output' -Force | Out-Null
code --new-window --disable-extensions --user-data-dir "$root/test-output/profile" --extensions-dir "$root/test-output/extensions" --extensionDevelopmentPath="$root" --extensionTestsPath="$root/test/host.cjs"
```

The runner creates a temporary TeX editor and checks activation, diagnostics, a quick fix, undo and the detector panel handshake. Look for `"passed": true` in the test log after the window closes. An optional `PAPER_LENS_EXAMPLE_IMAGE` environment variable names a local English detector screenshot. Use a synthetic image with a percentage, counts and a visible card. The test logs aggregate OCR results. Leave this variable unset to skip OCR.

The manual `test/live.cjs` script is separate from the suites. It opens browser authorization and can submit one fictional example against an eligible account's allowance. It is unnecessary for a normal build. Never commit browser callback URLs, credentials, user reports or private manuscripts.

## Refreshing dependencies or models

The MCP client is prebuilt. To reproduce the client from the lockfile, run

```sh
npm ci --prefix scripts/connector-deps --ignore-scripts --no-audit --no-fund
node scripts/connector.cjs scripts/connector-deps
python scripts/build.py
```

Review both the generated client and [third-party notices](../vendor/NOTICES.md). Model training is optional. The [methods document](../research/METHOD.md) gives public data links, hashes and fitting commands.

When publishing a new version, update the package version, download links, the VSIX entry in `.gitignore` and the connector client version. Rebuild both artifacts, run the suites above and review the staged file list. Use fictional data for examples and screenshots.
