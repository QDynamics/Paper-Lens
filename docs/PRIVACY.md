# Where your writing goes

[Overview](../README.md) · [User guide](USAGE.md) · [Implementation notes](DEVELOPMENT.md)

You can review the example, scan a draft, compare a reference and import an existing report offline. The app does not run a background detector service. It does not use your browser cookies to call Grammarly.

| Action | What happens |
| --- | --- |
| Open a file, review writing or compare a reference | Paper Lens processes the text in the local application. The reference does not retrain either model. |
| Import text or a screenshot | The importer reads the selected file or pasted content. In the Windows extension, image data goes to the local Windows OCR engine through a PowerShell process. Review the extracted text before using it. |
| Copy or download | **Copy** puts the draft on the operating system clipboard. **Download a copy** writes a file through the browser. Your normal clipboard sync and file backup settings still apply. |
| Apply to VS Code | The extension replaces the reviewed range in the open document. Editor undo, autosave and filesystem sync operate normally. |
| Open Grammarly | Your browser visits the detector website. The link carries no draft content. Pasting or uploading there shares it with Grammarly. A signed-in scan may create a document in your account. |
| Check with Grammarly | The direct connector sends the panel draft to Grammarly after the VS Code confirmation. The request includes raw markup and comments. It excludes separate Style reference text, screenshots and import data. |

## Minimize what you share

For confidential research, use the local tools or import an existing report. Select just the relevant passage before opening the panel if you plan to use an online check. Review the entire panel for author names, comments and unpublished results. Check your organization's rules and Grammarly account settings before sharing. The editor's **Highlights** switch only affects display.

Paper Lens keeps its draft, reference, undo history and imported report in memory while the panel is open. It has no draft database or automatic telemetry. Closing the panel can discard unsaved edits. It does not remove original files, clipboard history, downloads, editor history or copies held by another service.

## Direct connector

The extension requests the `grammarly:mcp:all` scope and calls only `check_ai_generated`. The [connector code](../lib/grammarly.js) uses OAuth with PKCE, checks a random state value on the loopback callback and limits its outgoing requests to the Grammarly API and authorization hosts. The VS Code extension host keeps the client registration and tokens in SecretStorage. The webview receives detector results and progress messages.

Choose **Cancel** to stop further work. Requests already sent may have been processed. **Paper Lens: Disconnect Grammarly** deletes the extension's saved connection details. Provider-side authorization and existing website documents are separate. Consult [Grammarly's MCP documentation](https://developer.grammarly.com/grammarly-mcp-server.html) for account limits and data handling.

If reporting a problem, reproduce it with [the fictional example](../examples/abstract.txt). Remove private manuscript text, sign-in URLs, tokens and personal details from any screenshots or logs.
