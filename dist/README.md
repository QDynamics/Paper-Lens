# Paper Lens 2.1.0

[中文使用指南](../docs/USAGE.md) · [2.1 实验报告](../research/v21/REPORT.md) · [2.0 验收记录](../docs/ACCEPTANCE.md) · [English README](../README.md)

| 用途 | 下载 | 使用方法 |
| --- | --- | --- |
| 日常写作 | [桌面轻量包](paper-lens-desktop-2.1.0.zip) | 完整解压后打开顶层 `Start.html` |
| VS Code | [Paper Lens 2.1.0 扩展](paper-lens-2.1.0.vsix) | 从命令面板运行 **Extensions: Install from VSIX...**，安装后运行 **Paper Lens: AI Detector** |
| 单文件编辑 | [独立 HTML](Paper%20Lens.html) | 在 GitHub 文件页下载原文件，用浏览器在本地打开 |

核对 [HTML 和 VSIX 校验值](SHA256SUMS)及[轻量包校验值](paper-lens-desktop-2.1.0.zip.sha256)。快速检查可以离线运行。可选分类器权重需另行安装。检测提示供写作复核使用，无法确定作者身份。

## Rebuild the full offline archive

The repository contains the inputs listed in the offline manifest, including the experiment records, [report](../research/v2/REPORT.md), [manual](../docs/USAGE.md) and [reproduction instructions](../research/v2/REPRODUCE.md). The 278 MB duplicate ZIP is generated locally. The acceptance notes describe testing before the Git publication.

Use Python 3.12.10 with zlib 1.3.1 to reproduce the archive bytes. From a clean 2.1.0 checkout, run the following commands in the repository root. Save the expected checksum first because the packager writes a new checksum alongside the generated ZIP.

```powershell
$expected = (Get-Content -LiteralPath 'dist/paper-lens-offline-2.1.0.zip.sha256' -Raw).Split(' ')[0]
python -B scripts/bundle.py
if ($LASTEXITCODE) { throw 'Archive build failed' }
$actual = (Get-FileHash -Algorithm SHA256 -LiteralPath 'dist/paper-lens-offline-2.1.0.zip').Hash
if ($actual -ne $expected) { throw 'Archive differs from the tested build' }
```

The [recorded digest](paper-lens-offline-2.1.0.zip.sha256) refers to the package created by the release script. GitHub creates its own source ZIP with a different directory layout. For details on the Python and Node.js environment see the [build guide](../docs/DEVELOPMENT.md).
