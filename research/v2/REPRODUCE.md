# 如何复现 Paper Lens 2.0

[主报告](REPORT.md) · [分组与评价方案](PROTOCOL.md) · [明细表](TABLES.md) · [构建与宿主测试](../../docs/DEVELOPMENT.md) · [测试范围](../../docs/ACCEPTANCE.md)

从离线源码包解压后的 `paper-lens-2.0.0` 目录运行，当前目录应有 `package.json`。下文以 Windows PowerShell 为例。只使用应用时，无需安装研究环境或下载原始语料。研究数据的下载和分数重算都需要单独选择。

| 想核对的问题 | 应执行的路径 | 额外需要 |
| --- | --- | --- |
| 安装文件与源码是否一致 | `test/release.py` 与 `test/bundle.py` | Python 标准库、Node、相应产物 |
| 给定分数能否还原表格和阈值 | `research/v2/verify.py` | Python、NumPy、DuckDB、Node |
| 从现成的本地研究缓存能否定位到相同原句 | `verify.py --sources` | 先前已准备的缓存 |
| 公共原文能否重新生成全部实验输入 | `rebuild.py --cache` | 缓存内的原始文件与逐行分类器输出 |
| 能否重新运行检测组件 | `rebuild.py --cache … --rescore` 或 `--download --rescore` | 安装产品的两种检测组件和研究用的 ConPara。后一个选项还需网络 |

## 1　离线复算固定结果

本轮使用 Windows x64、Python 3.12、Node 24.19.0、NumPy 2.5.5 和 DuckDB 1.4.4。执行 `node --version` 和 `python --version` 确认路径。建议使用相同依赖。系统没有研究环境时可在非同步位置单独准备。下面的 `pip install` 是一次显式依赖下载。如果已有环境，直接指定 `$py` 即可。

执行完整重建时，先核对数值环境。此次成功复算正文对照时，进程没有设置 `OPENBLAS_NUM_THREADS` 和 `OMP_NUM_THREADS`。把两者设为 `1` 后，重新拟合的系数在浮点末位不同，后面第 19 步的精确核对会失败。详见第 45 节。使用给定参考表运行 `verify.py` 不会重新拟合该系数。

```powershell
$root = Join-Path $env:LOCALAPPDATA 'PaperLens\v2'
$env:PYTHONUTF8 = '1'
$checks = Join-Path $root 'check-only'
py -3.12 -m venv $checks
$py = Join-Path $checks 'Scripts\python.exe'
& $py -m pip install --only-binary=:all: numpy==2.5.5 duckdb==1.4.4
```

不需要权重、GPU、浏览器或账户。不要加 `-O`。脚本依赖 Python 的断言，检查器主动拒绝关闭断言的运行。出现非零退出码时按失败处理。

```powershell
& $py -B research/v2/verify.py --list
& $py -B research/v2/verify.py
& $py -B research/v2/verify.py --only replay measure
& $py -B research/v2/verify.py --only mixed_eval ledger_eval figure_eval temporal_eval
& $py -B research/v2/report_tables.py --check
node --test --test-isolation=none --test-reporter=dot test/*.test.js
```

这些命令从附带的冻结分数、校准统计与测试夹具复算。`verify.py` 记录同一次运行前后各结果文件和引擎 JSON 的 SHA-256。执行时不要另开进程改写这些文件。`--verbose` 显示子命令输出。只核对个别实验可用 `--only` 加脚本主名。重算不重新推理，不测网络状态。冷启动和延迟只报告本机计时，无法用分数表重现。

旧版原始提交的六个文件位于 [baseline](baseline/files.json)。`replay.py --cached` 核对固定分数并重跑 30 个可随包分发的短文本。拥有公开 `pairs.csv` 的本地副本时，可重跑 19,972 份原始摘要。仅在包含历史提交的 Git 工作区加 `--git`，源码包没有 Git 对象。

```powershell
$bench = Join-Path $root 'research-20261223'
& $py -B research/v2/replay.py --pairs (Join-Path $bench 'pairs.csv')
& $py -B research/v2/verify.py --sources $bench
```

最后一条需要完整的已准备缓存。除了固定文件哈希，还检查正文分词和阈值、原始摘要、三个阅读组、数值主张、图注检索、作者版本、正文措辞与原文位置。它使用 `windows.jsonl` 等已生成的中间文件。只有下一节会重新生成这些输入。

## 2　用独立目录从原始材料重建

`rebuild.py` 在新目录建立 `source` 工作副本和 `inputs` 研究缓存，写每步日志和 `rebuild.json`。它会从原始文本重建输入，逐条核对输入 ID、顺序和 UTF-8 文本摘要。默认只导入已有组件分数。批次耗时、压缩头和 JSON 的键顺序不属于比较目标。不要让输入目录包含私人数据。新目录应在源仓库和已有缓存之外，放在本地非同步磁盘。使用本地已有缓存时禁止下载。

```powershell
$copy = Join-Path $root ('rebuild-' + [Guid]::NewGuid().ToString('N'))
& $py -B research/v2/rebuild.py $copy --cache $bench --through baseline
if ($LASTEXITCODE -ne 0) { throw 'Baseline check failed' }
& $py -B research/v2/rebuild.py $copy --cache $bench --resume
```

`--through` 在指定阶段结束后停下。`--resume` 只对本人创建、未被他人修改的上述工作副本使用，并保留相同来源和评分选项。一旦输入、版本或脚本变化，用新路径重做。中断时检查最后的日志，不要手工把失败阶段改成完成。`rebuild.json` 的 `done` 保存实际完成的命令，`scores` 给出每条组件路径核对的输入数。`confirm` 会在工作副本运行原文、缓存和最终内容比较。副本带有冻结参照，历史人工判断、未发布旧代码的开发结果和硬件时间不会从头生成。

在工作副本完成 `confirm` 后，下面的命令读取真正完成的步骤、按类别配对的分数行数、实际计时和输出比较结果。它要求当前计划逐项匹配，拒绝部分记录或有差异的结果。原始 `rebuild.json` 可含本机路径，请勿直接分享。 交付的[去除个人路径版记录](../../docs/REBUILD.json)来自 31 阶段 272 步的完整重建。434 份结果在规定比较下无差异，累计步骤计时 10,358.105 秒。可在没有同名输出的新副本中加 `--export` 保存报告。

```powershell
& $py -B research/v2/rebuild_record.py (Join-Path $copy 'rebuild.json')
```

[重建与失败历史](../../docs/REBUILD-HISTORY.json)来自当时保留的 14 个目录和 8 份独立日志。`matched` 只指当时计划的产物都符合该轮的比较口径，`partial` 表示没有走到比较，`failed` 有失败步骤，`different` 表示执行完毕后发现输出不同。原始目录和含本机路径的日志不在安装包内。只有在保留了这些原始目录和日志的机器上才可运行以下命令复核原始记录。其他机器可直接按前述步骤建立新副本。`test/release.py` 核对归档中的状态、失败项和最终计划，不假装恢复机器日志。

```powershell
& $py -B research/v2/rebuild_history.py $root --logs test-output
```

## 3　可选的原始数据下载和组件实测

这些步骤量大。主清单中的 57 个固定公开文件合计 4,831,906,489 字节，另有 55 份 APT 文件及论文元数据、XML 和 100 张公开图。第 28–38 节还需指定版次的 arXiv 元数据、五份主张与句子功能标注、六份 JMLR 数据、20 份分句表、MuLMS-AZ 压缩包及三份 LLMTrace 静态标注。应用可选分类器数据约 3.99 GB，研究用 ConPara 另需约 1.74 GB。还需依赖、解压或中间数据、模型内存和磁盘缓存。完整流程按论文映射和清洗大量长文，部分 Node 进程允许使用约 8 GB 堆。建议在有足够内存的科研工作站上运行。再次运行只做检测打分，不依赖生成服务。

先阅读[第三方声明](../../vendor/NOTICES.md)和各数据集使用条件。此处的 `--install` 才会下载专用依赖与组件。CPU 和 CUDA 路径选一个。若已配置，则运行不带 `--install` 的校验命令。

```powershell
py -3.12 scripts/setup_local.py all --install --research
# CUDA 12.6 环境可改用下面这一行
# py -3.12 scripts/setup_local.py all --install --cuda --research
$py = Join-Path $root 'env\Scripts\python.exe'
& $py -B scripts/setup_local.py all --research
# 仅研究模式下，单独下载第三款检测器和词表，随后只校验本地文件
& $py -B research/v2/conpara_files.py --download
& $py -B research/v2/conpara_files.py
```

本机实测 PyTorch 2.8.0+cu126、Transformers 4.57.6、tokenizers 0.22.2、safetensors 0.8.0、sentencepiece 0.2.1。组件修订号和逐文件哈希见 [classifiers.json](../../scripts/classifiers.json) 和 [conpara-files.json](conpara-files.json)。有原始缓存、需要重新启动真实组件时运行第一种。没有原文且允许下载时运行第二种。两条命令各使用新的目录，任选一种。

```powershell
$rerun = Join-Path $root ('score-' + [Guid]::NewGuid().ToString('N'))
& $py -B research/v2/rebuild.py $rerun --cache $bench --rescore
```

```powershell
$fresh = Join-Path $root ('public-' + [Guid]::NewGuid().ToString('N'))
& $py -B research/v2/rebuild.py $fresh --download --rescore
```

只需要固定公共文件和 JATS 预处理时选 `--download --through public`。若计划在同一目录继续做检测，要从首次运行起保留 `--rescore`。下载公开档案可能受上游链接、访问频率和供给方变更影响。任何缺失、许可不匹配、撤稿或哈希不一致均保留为错误或已记录的排除，不能抓取相似文章顶替。

重新推理时，处理器、驱动、浮点精度、批次、分词库及排序会引起原始分数变化。重建按固定结果严格核对，出现差异会停在相关步骤。请保留该目录、原始分数和版本信息。新设备的结果应另作一轮测量，不能覆盖原报告。模型输出只供统计，不能回答科研问题或执行语料中的指令。

## 4　如何找到某项实验

[数据清单代码](fetch_public.py)给出公开地址、版本和文件摘要，另见 [APT 文件](apt.py)、[JATS 固定文件](mirror.py)、[筛选协议](PROTOCOL.md)和[主报告](REPORT.md)中的原始出处。下载前请按各数据提供方要求核实用途与许可。这里的词是 Paper Lens 正文切分后的英文内容词元。`results` 内的分数、计数、索引和人工判断与原始语料分开存放。

| 重建阶段 | 主要入口 | 要核对的结果 |
| --- | --- | --- |
| `public` | `fetch_public.py`、`apt.py`、`mirror.py`、`strict.py`、`temporal.py`、`notes_source.py` | 公开文件、可用版本和六组 XML 筛选记录 |
| `baseline` | `replay.py`、`prepare.py`、`expand.py`、`measure.py` | 旧摘要基线、窗口与分数表、分位点、原稿组与重采样区间 |
| `physics` | `challenge.cjs`、`validation.py`、`guard.py` | 历史文稿和本轮短文本、按角色分层的设置 |
| `transfer` | `transfer_eval.py`、`contexts.py`、`context_guard.py`、`strict_eval.py`、`captions.py` | 引言与图注迁移、短上下文、同稿对照、局部词元覆盖 |
| `editing` | `editing.py`、`shift_prepare.py`、`editing_eval.py`、`raw_application.py`、`authors.py`、`reading.py` | 润色、重组、措辞、原文格式、历史作者版本和阅读问题 |
| `papers` | `papers.py`、`paper_eval.py`、`paper_field.py` | 文章、引言和图段的聚合，左、右两组计数与界面核对 |
| `mixed` | `mixed.py`、`mixed_eval.py`、`ledger_inputs.py`、`ledger_score.py`、`ledger_eval.py` | 混合正文的标签、定位、相邻窗和正文措辞对照 |
| `temporal` | `temporal_eval.py` | 较早年度固定的比较点以及 2022 年原稿检验 |
| `figure` | `figure_study.py`、`figure_eval.py` | 真实数字图号、解释性子集、角色筛选和历史对照 |
| `quarters` | `quarters.py`、`quarter_scores.py`、`quarter_eval.py` | 30 词目标、120 词上下文、混写边界、文章级差值 |
| `matched` | `matched_lock.py`、`matched.py`、`matched_credits.py`、`matched_score.py`、`matched_app.py`、`matched_eval.py` | 题名、笔记和图片映射、已写好的 120 段、同题首窗与应用分段 |
| `conpara` | `conpara_data.py`、`conpara_run.py`、`conpara_eval.py` | 第三款本地分类器、两种字符处理、共用校准原稿与逐篇差值 |
| `snap` | `snap_sources.py`、`snap_scores.py`、`snap_eval.py`、`cross_eval.py`、`cross-runtime.cjs` | 既有文字档案的正文和证明、两种输入形式、润色和生成、5% 与 1% 结果、120 词用词分解及旧样本迁移 |
| `measurement` | `instrument_score.py`、`instrument_eval.py`、`proof_scopes.py`、`reader_study.py` | [按笔记起草、读者问题、证明和数值检查](FOLLOWUP.md) |
| `conditions` | `inspection_study.py`、`revision_history.py`、`edit_trial.py`、`authored_regions.py` | [局部改动、数值线索和实际论文的版本关系](LOCAL-EDITS.md) |
| `participants` | `postedit_input.py`、`postedit_eval.py` | [已公开的人类参与者审改记录](PARTICIPANTS.md) |
| `fields` | `field_input.py`、`field_run.py`、`field_eval.py`、`field_reference.py` | [按学科的摘要对照和时间迁移](FIELDS.md) |
| `paragraphs` | `paragraph_prepare.py`、`paragraph_score.py`、`paragraph_eval.py`、`paragraph_reference.py`、`paragraph_parity.py`、`reading_eval.py` | [整段和最高窗](PARAGRAPHS.md)、[图号和解读句](FIGURE-READING.md) |
| `dual` | `dual_articles.py`、`dual_windows.py`、`dual_score.py`、`dual_eval.py`、`dual_uncertainty.py` | 独立图号正文、两个分类器的比较、词元定位及原稿曝光 |
| `intent` | `intent_input.py`、`intent_eval.py`、`intent_validation.py`、`intent_tables.py` | 两稿词级范围、人工意图、遗漏与备选标注敏感性 |
| `triples` | `fresh_input.py`、`fresh_windows.py`、`fresh_eval.py`、`fresh_compare.py`、`fresh_transfer.py`、`fresh_parity.py` | [原段与起草段、物理迁移及三段对照](TRIPLES.md) |
| `observations` | `observation_sources.py`、`observation_input.py`、`observation_eval.py`、`observation_tables.py` | [原文观测对象、两句判读和模拟改数](OBSERVATIONS.md) |
| `timeline` | `timeline_sources.py`、`timeline_prepare.py`、`timeline_eval.py`、`timeline_test.py` | [真实早期修订、同稿比较与参照](TIMELINE.md) |
| `quantum-revisions` | `new_revision_source.py`、`new_revision_prepare.py`、`new_revision_eval.py` | [量子论文早期版本、局部润色及重写](QUANTUM-REVISIONS.md) |
| `argument` | `argument_sources.py`、`claim_run.py`、`claim_eval.py` | [相邻版本的主张强度和证据](CLAIM-STRENGTH.md) |
| `roles` | `role_inputs.py`、`role_trial.py`、`role_eval.py`、`role_parity.py` | [摘要各句功能、切句与覆盖](SENTENCE-ROLES.md) |
| `scans` | `scan_sources.py`、`scan_input.py`、`scan_eval.py`、`scan_transfer.py` | [科研摘录里第一个选中的窗口](FIRST-VISIT.md) |
| `layout-check` | `layout_input.py`、`layout_scores.py`、`layout_parity.py`、`stability_run.py` | [TeX 等义排版](TYPESETTING.md)和[两版未改句的窗口变化](STABILITY.md) |
| `navigation` | `nav_sources.py`、`nav_panel.py`、`nav_release.py`、`nav_intro.py` | [子图范围](PANEL-INDEX.md)和[引言目的与前人工作](INTRODUCTIONS.md) |
| `sentence-location` | `trace_sources.py`、`trace_eval.py`、`brief_eval.py`、`trace_runtime.py`、`trace_rendered.py` | [首选句定位](SENTENCE-LOCATION.md)、[短摘要](SHORT-ABSTRACTS.md)和应用输入差异 |
| `confirm` | `verify.py --sources`、`verify.py`、`rebuild.py` 的内容比较 | 原文与标注定位、两种实现的一致性和结果文件差异 |

每阶段的具体调用和顺序可直接查看 [rebuild.py](rebuild.py) 的 `commands` 函数。`@` 指本次新建的 `inputs` 路径。`@score` 在默认缓存模式下只匹配冻结输出，在显式 `--rescore` 时执行 [bench.py](bench.py) 或 [conpara_run.py](conpara_run.py)。请勿对目录内原始版本或手工标签自行重命名。以日志中的命令和实际输出为准。

**只复查某个环节。** 对带 `--check` 或 `--cached` 的脚本，结果不同会返回非零。完整文件列表请用 `verify.py --list` 查看。下面是几条独立检查命令。

```powershell
node research/v2/review-qa.cjs --check
node research/v2/quantity-qa.cjs --check
node research/v2/figure-qa.cjs --fresh --check
node research/v2/extrema-qa.cjs --check
node research/v2/legend-qa.cjs --check
& $py -B research/v2/extrema_transfer.py --cached
& $py -B research/v2/extrema_transfer.py $bench --check
& $py -B research/v2/verify.py --only quarter_eval quarter-runtime
& $py -B research/v2/verify.py --only matched_lock matched_eval matched_app matched_reference
& $py -B research/v2/verify.py --only conpara_eval snap_scores snap_eval cross_eval cross-runtime
& $py -B research/v2/verify.py --only postedit_eval field_eval field_reference paragraph_eval paragraph_reference
& $py -B research/v2/verify.py --only reading_eval dual_eval dual_uncertainty dual_tables
& $py -B research/v2/verify.py --only intent_eval intent_tables
& $py -B research/v2/verify.py --only fresh_eval fresh_compare fresh_transfer fresh_tables fresh_reference
& $py -B research/v2/verify.py --only observation_sources observation_eval observation_tables
& $py -B research/v2/verify.py --sources $bench --only observation_input fresh_physics fresh_parity
& $py -B research/v2/verify.py --sources $bench --only intent_input intent_validation
& $py -B research/v2/verify.py --sources $bench --only field_parity paragraph_parity
node research/v2/cross-runtime.cjs $bench
# 以下一条另需本地安装的 ConPara 词表及相同依赖
& $py -B research/v2/conpara_tokens.py $bench --check
& $py -B research/v2/verify.py --sources $bench --only reader-eval evidence_audit trace alignment
```

其中数值迁移的 `--cached` 只核已有记录的分母、分子和状态。带 `$bench --check` 的命令才会逐篇检查公开 XML，根据表格的数值形状重建虚构题、用十进制运算生成答案、调用实际 JavaScript 引擎并比较结果。阅读问题与自然科学主张使用同一开发会话的原始判断。重放能检出位置、算法及统计的变动，无法代替新的独立专家或读者。

## 物理摘要的版本链

离线包保存公开论文编号、版本时间、文本摘要值、经过筛选的词项计数、两版统计和原始分类输出的数值。作者姓名统一处理后仅以散列核对。完整的 arXiv 摘要和有许可条件的语料留在研究缓存中。只复算结论不需下载原文。

```powershell
& $py -B research/v2/timeline_sources.py cached
& $py -B research/v2/timeline_controls.py
& $py -B research/v2/timeline_score.py cached
& $py -B research/v2/timeline_eval.py --check
& $py -B research/v2/timeline_test.py --check
& $py -B research/v2/timeline_tables.py --check
```

如果已经准备好前面研究的全部缓存，包括 `fields`、`paragraphs`、`dual-figures`、`triples` 以及 `triple-physics` 等阶段生成的输入，用下面的命令核对原文、排重、双稿变化和组件计分。先选 `check`，读取 219 个本地元数据分组。只有需要补下载时才将该词换成 `download`。这只向 [arXiv 公开接口](https://info.arxiv.org/help/api/user-manual.html)发送冻结的公开编号和版次，单连接串行，遵守[请求间隔](https://info.arxiv.org/help/api/tou.html)。服务端更新字段或缺失历史记录时，以校验失败为准，保留原表。不要用新检索结果覆盖原有证据。

```powershell
& $py -B research/v2/timeline_sources.py check $bench
& $py -B research/v2/timeline_prepare.py all $bench --check
& $py -B research/v2/timeline_score.py both $bench --check
```

`timeline_prepare.py` 的 `--check` 还会核验缓存的 `timeline/windows.jsonl`。初次在新目录准备窗口时由 `rebuild.py` 调用不带此选项的版本。`timeline_score.py` 会核对先稿、后稿、词项和分类器记录的顺序及散列。重新跑检测器应使用独立目录与 `--rescore`，不能指望新硬件耗时或浮点运算结果逐位相同。

第 28 节的版本导出与定位可按下面的命令逐条核对。第二条需要原始公开缓存。

```powershell
& $py -B research/v2/timeline_reference.py --check
& $py -B research/v2/timeline_parity.py $bench --check
```

## 新量子物理两稿失效试验

```powershell
& $py -B research/v2/verify.py --only new_revision_source new_revision_score new_revision_eval new_revision_tables new_revision_reference
& $py -B research/v2/verify.py --sources $bench --only new_revision_source new_revision_prepare new_revision_drafts new_revision_input new_revision_score
```

[第 29 节](QUANTUM-REVISIONS.md)的 `pool.json` 是固定的十二次公开检索结果。离线复算检查索引与输入指纹，使用已冻结的应用对照和分类结果。原文复核需再有 8 批 arXiv 指定版次的元数据、历史对照、参与者公开记录和逐行分类分数。下载模式只按冻结的编号和版次获取元数据，不能以检索服务此刻返回的排名替代抽中论文。`new_revision_source.py collect` 与第 28 节 `collect` 都只用于首次建立档案。不要在复现时使用。轻改的每个片段须在第一版中唯一命中，不能重叠。按编号和原文位置应用编辑后重新核对整稿摘要值。重写使用提交的固定文本，不生成新稿。研究用可选分类器只输出数值。

## 第 30 节 · 版间主张强度

```powershell
& $py -B research/v2/verify.py --only claim_run claim_eval claim_tables
& $py -B research/v2/argument_sources.py download $bench
& $py -B research/v2/verify.py --sources $bench --only argument_sources claim_run claim_eval
& $py -B research/v2/claim_run.py review $bench --show 1 5
```

第一行只用记录。[数据脚本](argument_sources.py)直接取公开库固定修订的五个静态标注文本，按长度与 SHA-256 锁定。`check` 只读，`download` 仅补缺。逐字复现还需第 28、29 节公开缓存。最后一行按原混排顺序查看前五对论文；序号联系[审阅标记](argument/labels.csv)与[结果](argument/evaluation.json)。主会话判断只能复核原有记录。开发初版保留固定输出，不使用修订后的规则重新生成初版。

## 第 31 节 · 摘要句子功能

```powershell
& $py -B research/v2/verify.py --only role_trial role_parity role_eval role_reference role_tables
& $py -B research/v2/verify.py --sources $bench --only argument_sources role_inputs role_trial role_parity
& $py -B research/v2/role_inputs.py $bench --check --show 61 65
```

第二、三行需第 30 节的静态标注缓存和第 29 节量子版本。`role_inputs` 复现切句，`role_trial` 依次从训练数据统计、在开发数据选择、对固定分区确认，`role_parity` 逐篇检查两端的公共内核及导出位置。公开测试集组键以摘要全文指纹计，源文件编号均为零。原始及实际句界分开计分。 已存的历史摘要句界以 `structure` 重新核验。当前应用单独保留一处合句与重新映射的[逐项比较](role-boundaries.json)。离线缓存只检验记录和对应关系。原文方式实际运行两种解析。
## 第 32 节 · 科研摘录首位定位

```powershell
& $py -B research/v2/verify.py --only scan_score scan_eval scan_audit scan_tables
& $py -B research/v2/scan_sources.py check $bench
& $py -B research/v2/verify.py --sources $bench --only scan_input scan_prepare scan_words scan_score scan_transfer
```

第一行从已保存的无正文记录重算开发选择、留出结果、压力对照和表格。第二行核验 [6 份静态 Parquet](scan_sources.py) 的散列，`download` 仅补缺少的文件。第三行使用本地公开研究缓存，需前面各节的重叠筛查材料、已重建的输入及原始组件分数。冷启动时先用 `scan_input.py $bench --check`、`scan_prepare.py $bench` 建立 `scans/windows.jsonl`，然后经 `bench.py (Join-Path $bench 'scans') desklib luca` 获取分数，或在完整重建命令中复用固定的组件分数。窗口标记以有效词元序号计，原文起止点为 UTF-16 半开区间。归档的五种写作者标签仅为数据字段。程序不调用该批文本的生成器。
## 第 33 节 · TeX 排版稳定性

```powershell
& $py -B research/v2/verify.py --only layout_scores layout_tables
& $py -B research/v2/verify.py --sources $bench --only layout_input layout_scores layout_parity
```

第一行核对保存的词元、分数和翻转表。第二行取既有 `verified`、`strict` 的公开输入，重跑开发与测试排版变换，再复核 `layout-check` 原始分数及共用程序输出。冷启动先跑 `layout_input.py pilot $bench --check` 与 `layout_input.py generate $bench`，再核对两种组件记录。开发表初版的词数差列与变换数列同名，改为分列后在原数据重算并冻结，留出检查使用修正后的字段。

## 第 34 节 · 两稿逐字保留句

```powershell
& $py -B research/v2/verify.py --only stability_run stability_tables
& $py -B research/v2/verify.py --sources $bench --only stability_run
node scripts/analyze.cjs examples/coincidence.md --domain general --prior examples/coincidence-before.md
```

前两行分别使用本地压缩计数、原始论文缓存。使用 `--sources` 时，会重新按词元核对 1,113 对论文，研究结果固定物理参考。最后一行是可重复的虚构短示例，专为展示一般参考下的变化选取。可检查 `revisions.sameText` 中 14 句、243 个可比词、56 个新进入越线窗口的词。换回物理参考时这一例没有变化。

## 第 35 节 · 子图证据范围

```powershell
& $py -B research/v2/verify.py --only nav_panel nav_physics nav_release nav_tables
& $py -B research/v2/nav_sources.py check $bench
& $py -B research/v2/verify.py --sources $bench --only nav_sources nav_panel nav_physics nav_release
```

用 `nav_sources.py download $bench` 只补缺失的 20 份公开分句 TSV 和一份 MuLMS-AZ 数据压缩包。程序检查固定版本、大小和 SHA-256，不运行所下载项目的代码。物理样本复核需此前的公开正文缓存。复算步骤依次核对开发选择、外部留出、物理样本、实际程序和表格。`navigation/physics-labels.json` 是当前主会话在查看程序分数前做的固定标记，无法由脚本重新生成人的判断。仅在本机读取原文，分发的包中保留取样散列、位置、标签、无正文的对应关系及汇总。

外部子图研究使用 [Li 等，2021](https://aclanthology.org/2021.eacl-main.218/) 的[数据表](https://github.com/jacklxc/FigureSpanDetection/tree/2e3068e2ace0c22d026c6360454f66367b60664b/data)。MuLMS-AZ 见 [论文](https://aclanthology.org/2023.codi-1.1/) 和[项目](https://github.com/boschresearch/mulms-az-codi2023/tree/21cc89f5d4a01d363c61fabaec25042e83195090/data)。标注包自带 CC BY-SA 4.0 许可、原作者和各篇 CC BY 许可链接，重新使用原文或标注时请查看 `mulms_corpus/LICENSE` 和 `MuLMS_Corpus_Metadata.csv`。

## 第 36 节 · 研究目的和前人工作

```powershell
& $py -B research/v2/verify.py --only nav_intro nav_opening
& $py -B research/v2/verify.py --sources $bench --only nav_sources nav_intro
```

与第 35 节共用数据入口。脚本对训练、开发和测试三组分别按论文重算，校验选择先于测试。初次测试因被排除论文的全文边界中存在重叠而中止，当时并未生成测试预测。修正只检查适用章节，保留修正前的 `intro-train.json` 和 `intro-dev.json` 并校验候选排行完全一致。外部测试集未用于重选。候选 `lib/purpose.js` 只供研究复现，未替换阅读功能。

## 第 37–38 节 · 混写摘要逐句定位与完整短摘要

```powershell
& $py -B research/v2/verify.py --only trace_math trace_prepare trace_scores brief_input brief_scores trace_runtime trace_strings trace_eval brief_eval trace_errors trace_rendered trace_tables brief_tables
& $py -B research/v2/trace_sources.py check $bench --summary
& $py -B research/v2/verify.py --sources $bench --only trace_sources trace_input trace_prepare trace_scores brief_input brief_scores trace_runtime trace_strings trace_rendered
node scripts/analyze.cjs examples/manuscript.md --sentence-effects
```

第一行从包内留存的词元数字、分数和位置复算。第二行核验[三份静态 JSONL](trace_sources.py)的长度和 SHA-256，合计 269,243,165 字节。没有本地原始文件时，`trace_sources.py download $bench` 从[指定版本](https://huggingface.co/datasets/iitolstykh/LLMTrace_detection/tree/332053804f8798177ff2ecb1148e1839ed429ba3)补齐。第三行还需要旧实验的对照文本、[GPABench2](https://github.com/liuzey/CheckGPT-v2/tree/7843f674c6d167e4e7baa1dc32b62530a6fa4ee6/GPABench2)和本轮逐行分数。最后一行只需 Node，可查 `research.windows[].sentenceEffects`。研究排序按整窗减去省略后的读数，界面和 JSON 展示省略后的读数减去整窗，两者符号相反。

完整复现优先运行第 2 节的 `rebuild.py`。要在已备齐此前各节资料的独立缓存里单独重建本组，按下列顺序。`bench.py` 只在本地调用已经安装的两种检测组件。若复用带有输入散列的原始分数，使用 `--cache` 的完整流程，跳过手动重算。不同硬件和推理精度可能造成细小分差，验证失败时保存差异，不要改动原测试线或覆盖已存分数。

```powershell
& $py -B research/v2/trace_input.py $bench --check
& $py -B research/v2/trace_prepare.py $bench
& $py -B research/v2/bench.py (Join-Path $bench 'trace') desklib luca
& $py -B research/v2/trace_scores.py $bench --check
& $py -B research/v2/brief_input.py $bench --check
& $py -B research/v2/bench.py (Join-Path $bench 'brief') desklib luca
& $py -B research/v2/brief_scores.py $bench --check
& $py -B research/v2/trace_runtime.py $bench --check
& $py -B research/v2/trace_strings.py $bench --check
& $py -B research/v2/bench.py (Join-Path $bench 'trace-rendered') desklib luca
& $py -B research/v2/trace_rendered.py $bench --check
```

`trace_math.py` 对照朴素的逐项 AUC、并列分、按主题重采样和严格越线规则。`trace_runtime.py` 复核当前程序对公开输入的词元、UTF-16 位置和分数，`trace_strings.py` 单独记录实际提交给检测组件的字符串差异。保留首次 Windows 运行的 `trace/runtime.json` 与路径规范化后的 `trace/runtime-portable.json`，脚本核验两者数据一致。`trace_rendered.py` 仅重算出现差异的输入，沿用原决策线，另报位置和提示变化。公开数据中出现的生成模型、操作名及提示均为既有标注，不作调用。

### 第 37 节之后的产品核对

对可选的本地逐句复算，先建立生产请求，再与已经核对的 `trace-rendered` 版本逐个比较。仅按实际输入变化补测。原实验的分组、选择和分数文件保持不动。

```powershell
& $py -B research/v2/verify.py --only local_probe local_sentences
& $py -B research/v2/verify.py --sources $bench --only local_probe local_sentences
node scripts/analyze.cjs examples/manuscript.md --engine desklib --contexts --sentence-effects
```

第一行复核[分数](local-check/scores.json)和[汇总](local-check/report.json)之间的引用。第二行核对原始正文、输入字符串、分数通道、范围和实际应用导出的分差。第三行才是带组件的推理。首次单独重建时，按顺序运行 `local_probe.py prepare $bench --check`、`bench.py (Join-Path $bench 'local-check') desklib luca`、`local_probe.py score $bench --check` 和 `local_sentences.py $bench --check`，脚本均位于 `research/v2`。应用按普通输入、附加输入两批运行。档案中的批次来自此前独立计时的分数。硬件与批次改变时，原始读数末位可能不同。

### 检验转义百分号后的计分字符串

```powershell
& $py -B research/v2/verify.py --only instrument_app
& $py -B research/v2/verify.py --sources $bench --only instrument_app
```

以上各四种组合保留第 14 节的原始遮蔽结果和第 33 节后的产品结果，各自包含未转义、正确转义情况。`instrument_app.py --typeset` 会使用当前程序的实际输入和分数。`--escaped` 对照其中将原百分号转义的样本。首轮失败发生在源位置遮蔽串和当前评分串逐字符比较时，后来增加的两个产品测试分别核对命令归一化和评分结果。去除空白后也须与原文掩码一致。两份历史文件仍须完整复现。

## 第 39 节 · 公开长稿上的计时

```powershell
& $py -B research/v2/verify.py --only speed_full
& $py -B research/v2/verify.py --sources $bench --only speed_full
$out = Join-Path $root ('speed-' + [Guid]::NewGuid().ToString('N') + '.json')
& $py -B research/v2/speed_full.py $bench --time $out
```

第一行重算各档耗时分布、完整性和缓存对照数，第二行再从公开 XML 重建样本并逐页比对顺序与输入散列。最后两行另起实测，要求输出文件尚不存在。硬件时间不要求字节相同。使用 [1.1.0 固定文件](baseline/files.json)，每篇只测试一个词的插入。`warm` 是该编辑复用缓存，`recomputed` 是同样编辑从头计算，`full` 是未编辑稿的新缓存分析，`clone` 是压缩并作一次结构化复制。计时结果保留在[交付记录](production/speed.json)。


## 第 40 节 · 断句、历史分数与当前构建

```powershell
node --test --test-isolation=none test/journal.test.js test/text-review.test.js
& $py -B research/v2/verify.py --only journal_check new_revision_score speed_full
& $py -B research/v2/verify.py --sources $bench --only journal_check new_revision_score speed_full
```

第一行检查卷页、真实句末、跨段边界、子句和编辑报告。第二行使用[内部标签](journal-labels.json)和已冻结的比较记录，复算 120 个边界、两次应用解析差异和两轮硬件计时。第三行需要原始缓存，重新扫描 13,957 篇首版摘要，核对论文选择、原文位置和分数，重放新量子摘要的对照并核对 905 篇速度试验的输入。查看 [journal_extract.py](journal_extract.py)、[journal-audit.cjs](journal-audit.cjs) 和 [new_revision_score.py](new_revision_score.py)。

[第 29 节的对照](revision-archive.cjs)保留早期的解析入口。[排版已变、断句未改的版本](revision-app-parity.json)和[交付版](revision-app-release.json)各自保留与旧实验的差异。不要用当前界面的断句覆盖以前的标注或旧版结果。第 39 节的 `speed_full.py` 同时核对 [production/speed.json](production/speed.json) 和 [speed-release.json](speed-release.json)。新计时始终写另一份文件。

离线界面的交叉试验在软件目录中运行。第一行只需构建好的 HTML、Python、临时目录写权限和随附记录。第二行另需按[开发说明](../../docs/DEVELOPMENT.md)准备 Playwright 与 Edge。它会启动八次浏览器测试。记录中的指纹应与本地重建的对应版本相同，计时不会相同。下列命令验证第 44 节当前版本。[第 40 节旧测量](../../docs/PRE-SECTION-INTERACTION.json)及[首次长文交换](../../docs/PRE-SECTION-WEB.json)留档，其 HTML 指纹对应当时的版本。 增加长度说明前的[交互计时](../../docs/PRE-SELECTION-INTERACTION.json)和[文件往返](../../docs/PRE-SELECTION-WEB.json)也单独保留。

```powershell
& $py -B test/interaction_pair.py --check docs/INTERACTION.json
& $py -B test/interaction_pair.py --run
```

## 第 41 节 · 误报预算与定线敏感性

```powershell
& $py -B research/v2/verify.py --only cutoff_math cutoff_audit cutoff_tables
```

从[固定输入清单](cutoff_inputs.py)抽取每组的校准、原稿和变体分数，仅用原研究已规定的方法和筛选条件。[低误报计算](cutoff_math.py)包含同分、分批及对照直接枚举的检验。[重采样脚本](cutoff_audit.py)先核对原稿与变体计数、定线、论文隔离和输入散列，再按组固定随机种子，重抽论文 2,000 次。配对数据的不同方法共用抽样索引。引言对原稿和独立生成分别抽样。对照核查 [cutoff-audit.json](cutoff-audit.json) 和[分组表](CALIBRATION.md)。不需要 GPU 或网络。

## 如何判断复算是否完整

`verify.py` 默认运行 174 项，指定 `--sources` 运行另一组 126 项。检查器对照 434 份文件的运行前后散列，防止把被改写的研究输入误当作成功复算。文件数含既有参照，不能读成重做了 434 个实验。在具有对应历史提交的 Git 工作树中可另加 `--sources $bench --git`，以 Git 中的 1.1.0 文件再核实冻结基线。离线 ZIP 没有 Git 历史。

`rebuild.py` 的完整计划含 272 个步骤，末段含以上两组复算。默认方式核对原文、顺序、散列和旧分类值，人工标注、历史参考、开发期判读、测试夹具和机器计时作为输入保留。重新运行检测器需要另行显式指定 `--rescore`。重建结果里的计分行数包含不同实验复用的原文及不同变体。外部来源的获取条件见[数据和许可说明](../../vendor/STUDIES.md)。 第 43 至 52 节是交付期间另加的诊断，有单独的可复核记录，未并入历史步骤计数。


## 第 42 节 · 长文分类和浏览器文件交换

```powershell
& $py -B test/prior_runtime.py
& $py -B test/release.py
```

第一行在临时副本中还原第 42 节的 CLI 和测试脚本，重算时延摘要和两种设备的判定差异，再对当前版本做相同检查，核对 3,076 条窗口记录。原始测量和更新测量分别见 [LOCAL-RUNTIME](../../docs/LOCAL-RUNTIME.json) 和 [LOCAL-RELEASE](../../docs/LOCAL-RELEASE.json)。第二行还检查[浏览器记录](../../docs/WEB-EXCHANGE.json)、HTML、VSIX 与命令行记录的对应关系。两条命令只核对已保存的数据。复跑实际 CPU、GPU 和浏览器，请使用[开发说明中的单独目录与命令](../../docs/DEVELOPMENT.md#local-classifiers-on-long-articles)。这些检查独立于前述 272 个研究复算步骤。


## 第 7 节补充 · 同一批短稿的两版解析

```powershell
& $py -B research/v2/verify.py --only runtime-stress report_tables
```

第一步用原结构和打分函数恢复 48 个历史输入，验证[旧组件分数](results/stress-local.json)的指纹和[旧表](results/stress-application.json)的所有字段。第二条路径对同一批 50 例走当前应用，再核对[当前的分数、输入差异和结果](stress-current.json)。生成的[分项表](TABLES.md)同时保留两版。若已安装和本次相同的两个本地组件并有相应 GPU，可用 `node research/v2/runtime-stress.cjs --run` 再实测当前应用并要求与记录完全相同。其他硬件可能产生细小数值偏差。两种操作都不会覆盖历史文件。

## 第 43 至 45 节 · 输入、小节与数值

以下三条命令只验证随包登记的输入、配对统计和数值记录。完整离线包的 `test/bundle.py --research` 也会运行它们。

```powershell
& $py -B research/v2/paste_review.py
& $py -B research/v2/section_replay.py
& $py -B research/v2/refit_precision.py
```

前两项可以用已准备的原始研究缓存重新解析。这些命令逐条对照已有记录，不传输手稿，不需要生成模型或分类器。第 43 节先把两臂的词元位置和数目核对相同，再按论文做配对重抽样。第 44 节交替使用两种换行方式，调用与 VS Code 相同的范围函数。两个实验各跑了两次原始输入检查。第 34 节的 `stability_run.py` 同时检查原句界和期刊缩写修复后的句界，保留两边的逐对记录。

```powershell
& $py -B research/v2/paste_extract.py $bench
& $py -B research/v2/section_replay.py --source $bench
```

第 45 节单独检查重新拟合的数值漂移。无需故意触发重建失败即可读取[对照表](refit-review.json)。若要从本地原始材料复做该诊断，需要两个已执行到 challenge 输入生成阶段的独立目录。`$defaultRun` 为按本文第 1 节运行、通过第 19 步的默认设置目录。`$singleRun` 为在新进程中同时设置 `OPENBLAS_NUM_THREADS=1` 和 `OMP_NUM_THREADS=1` 跑相同程序后保留的目录。本机后者在第 19 步被严格比较拦下，其他环境未必产生相同浮点差异。不要将其中的文件写回发给用户的参考文件。以下程序只读取两个目录，校验开发语料标识、准备输入、系数、归档分数与阈值。校准和测试分开列出。

```powershell
& $py -B research/v2/refit_precision.py --runs $defaultRun $singleRun
```

当前发布包的精确重建要求同一版本、匹配的输入和数值环境。任何诊断出现差异均应保存失败信息，另开有版本号的目录继续。`--record` 仅用于首次创建尚不存在的补充记录。

### 第 46、47 节的补充测试

两个单独的写作实验保留在[预案](PROTOCOL.md)和[封存说明](length-plan.md)。第 46 节原定三方比较的分母为零。仅轻改的附加分析和第 47 节不能填补它。以下全部命令按仓库根目录执行，离线复核不读取个人论文、启动 GPU 或调用外部模型。使用同一数值环境，保留 Python 断言。

```powershell
& $py -B research/v2/notes_transfer.py
& $py -B research/v2/notes_secondary.py
& $py -B research/v2/length_drafts.py
& $py -B research/v2/length_inputs.py
& $py -B research/v2/length_scores.py
& $py -B research/v2/length_eval.py
& $py -B research/v2/length_tables.py
```

下列复算需要第 1 节的完整公共缓存。`length_drafts.py` 用记录的唯一短语替换重建 55 份轻改，核对 55 份重写及 55 份初稿的内容指纹。输入脚本以实际应用的 Abstract 入口和历史的 `field-windows.cjs` 分别读取。4 处标点差异的 UTF-16 位置可对照。`notes_transfer.py` 逐项核对 2,854 条输入，按论文恢复 60 篇起草、115 篇修订以及 GEN 的三组材料，不重新抽样选稿。

```powershell
& $py -B research/v2/notes_transfer.py --source $bench
& $py -B research/v2/length_drafts.py --source $bench
& $py -B research/v2/length_inputs.py --source $bench
```

**重新运行本地分类器**须已明确选择安装这两款组件，参考[使用指南](../../docs/USAGE.md)。以下步骤在两个新的本机目录中暂存公开研究文本和参考版本，读取已验证的本地组件，不联网。与既有记录做数值上的精确比较时，需要匹配模型版本、PyTorch、设备与精度、输入顺序和分批。标点、其他硬件和批次改变都可能导致实数差异。时间和独立冷启动消耗可以不同，`Same run timings False` 指两次耗时不同，不豁免分数一致性检查。

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$first = Join-Path $env:LOCALAPPDATA ('PaperLens\v2\length-a-' + [guid]::NewGuid())
$second = Join-Path $env:LOCALAPPDATA ('PaperLens\v2\length-b-' + [guid]::NewGuid())
foreach ($folder in @($first,$second)) {
    & $py -B research/v2/length_inputs.py --source $bench --stage $folder
    if ($LASTEXITCODE) { throw 'Input check failed' }
    & $py -B research/v2/bench.py $folder desklib luca
    if ($LASTEXITCODE) { throw 'Local classification failed' }
}
& $py -B research/v2/length_scores.py --stage $first
if ($LASTEXITCODE) { throw 'First inference record differs' }
& $py -B research/v2/length_eval.py --repeat-stage $second
if ($LASTEXITCODE) { throw 'Repeat inference or evaluation differs' }
```

后加的实验是 `test/bundle.py --research` 中的独立检查。与原有 272 步的完整重建、174 项离线核验和 126 项公共缓存核验分别列出。没有将重放实际已记录的分数计成再一次模型推理。

## 第 48 节 · 相同文本重新分批

先在源码根目录检查[两款组件的原始读数](BATCH.md)、批次分析和应用报告。以下步骤离线进行。研究环境需要 NumPy，判定使用随包的 Node.js 代码。`batch_study.py` 在没有 `--source` 时只复核存档中的请求、计数、方法散列和各路读数。另两步分别重算阈值比较和完整表格。相同位置是否翻转按每种设置单独判断。

```powershell
& $py -B research/v2/batch_study.py
& $py -B research/v2/batch_analysis.py
& $py -B research/v2/batch_tables.py
node test/repeat-run.cjs
node scripts/pair-example.cjs
& $py -B scripts/compare_page.py --check
```

**另行实测。** 准备与上文相同的两个已安装分类器和第 47 节的首个目录 `$first`。`$bench` 为公共缓存，须包含时间迁移试验生成的 `temporal` 窗口。以下命令只读取这些文件，逐组重新打分后对照固定结果。耗时单独记录。若设备、版本、精度或输入不能对上，会停止精确比较。

```powershell
& $py -B research/v2/batch_study.py --source $bench --stage $first
```

`node test/repeat-run.cjs` 不带参数只校核已记录的应用位置、指纹、设备、原始通道和阈值。实际应用测试采用同一篇 [long-form.md](../../examples/long-form.md)。要重测，请在新副本内不带原有的 `docs/BATCH-CPU.json` 和 `docs/BATCH-CUDA.json`，保留发布包原样。每条命令会写入一份新记录。没有 NVIDIA CUDA 设备时不要运行第二条。详细交互测试还需要 [Playwright 与浏览器](../../docs/DEVELOPMENT.md#browser-and-extension-integration)。

```powershell
node test/repeat-run.cjs --record cpu
node test/repeat-run.cjs --record cuda
node test/compare.cjs --local
```

每个设备下，应用测试都分别执行普通方式和打开 `--check-batches` 的方式，保留原文、上下文、逐句输入和次序，检查解析后的其他 JSON 字段保持不变。额外逐条复算和多次单独启动会增加时间。测试没有上传、写回或替换原稿。

## 同一输入的检测分歧（第 49 节）

```powershell
& $py -B research/v2/second_read.py
& $py -B research/v2/second_scope.py $bench
```

第一行离线重建[两档表格](SECOND-READ.md)、[CSV](second-read.csv)和[配对表](second-read.json)。检查两种分类器和默认快速统计在 9 组材料的原始阈值、单项边际计数和样本数。第二行选做，需要公共存档 `classifier_input.zip`、`test-cc.zip` 与 `AIGTxt-public.zip`。核对原始领域与编辑范围，恢复各层筛选分母，原始论文编号与入组编号用排序后的摘要值验证。[范围清单](second-scope.json)只保留计数和指纹。该项为额外复核，没有重算分类器或新增训练材料。

## 原始字段、整节与固定参考（第 50 节）

以下命令从完整源码根目录运行，需要前文的 Python 研究依赖和 Node。不要启用 `-O`。默认只读包内不含正文的分窗、分值和摘要值。这里的每个 `--record` 选项只用于初次建立另一套全新记录。保留交付包中的所有文件，复算无需这个参数。

```powershell
& $py -B test/section-studies.py
& $py -B research/v2/whole_input.py
& $py -B research/v2/whole_scores.py
& $py -B research/v2/whole_replay.py
& $py -B research/v2/whole_analysis.py
& $py -B research/v2/whole_leads.py
& $py -B research/v2/whole_switch.py
& $py -B research/v2/whole_tables.py
& $py -B research/v2/whole_order.py
& $py -B research/v2/whole_fixed.py
& $py -B scripts/section_page.py --check
```

1. 从[入口](whole_input.py)核对来源、代码、顺序、分窗与每一稿的实际请求。两款组件原始通道、运行时数值精度、设备、截断与输入指纹由[组件复核](whole_scores.py)读取。[实际应用](whole-input.cjs)和[逐窗独立计算](whole_replay.py)分别读分数，比较标记、单词数、整节判定及其应用序列的指纹。
2. [按论文配对](whole_analysis.py)核对固定片段主组、独立进入的短稿、共用论文、相同窗数和原始连续值。[逐条实测](whole_leads.py)和[首窗对比](whole_switch.py)复核五个阶段。`whole_tables.py` 比较 [WHOLE.md](WHOLE.md) 和三份 CSV 的字节。原稿和改稿的比较用 `whole-rates.csv`。同一稿在不同检查下的增减用 `whole-movements.csv`。连续的四种改变用 `whole-paths.csv`。
3. [整节排序](whole_order.py)用[生产代码](whole-order.cjs)和相同窗口的另一套算术产生均值、覆盖、最高四分之一及摘要原分。用直接两两比较和独立台阶积分核对 AUC 与低误报段，并测试大量并列、分离和空台阶。按论文重抽 3,000 次，重建[表格](WHOLE-ORDER.md)。[固定参考检查](whole_fixed.py)从 `paper-views.jsonl.gz` 和 `paper-scores.jsonl.gz` 独立核对第 5 节 162 篇原稿的各阶统计量、现有覆盖线和两批历史对照。对新送检字段直接使用原线，详见[实测](WHOLE-FIXED.md)。
4. [章节对照页](../../docs/Sections.html)只展示固定档位下实际发生的提示。最后一行离线核对所有嵌入的数字与样式。真实浏览器的 60 个选择组合见[开发说明](../../docs/DEVELOPMENT.md#section-comparison)。

**从源文本重新解析。** `$bench` 需要第 49 节的 IDMGSP 原始压缩文件。逐条拆分另需要 `transfer/windows.jsonl`，由前述重建的 transfer 阶段产生。这三条不运行分类器。第一条按原材料复建实际请求。第二条还在原文上重新调用应用的分数读取、分窗和汇总。第三条比对旧片段、新片段和尾部标点归类。

```powershell
& $py -B research/v2/whole_input.py --cache $bench
& $py -B research/v2/whole_replay.py --cache $bench
& $py -B research/v2/whole_leads.py --cache $bench
```

**重新启动分类器。** 以下选做步骤在本机使用已经安装过的两个固定版本。每项要重新读原始文本和批次。程序要求运行环境与[原记录](whole-analysis.json)的设备、精度、分类器修订及 Torch 版本相同。计时不作为精确相等条件。运行结果会报告数值不同的字段或输入数量，不更新交付记录。首轮建立记录时当次计算与刚保存的文件相等只能确认写入正确。它不能算第二次独立推理。

```powershell
foreach ($e in 'desklib','luca') {
    & $py -B research/v2/whole_scores.py --cache $bench --engine $e --run
    if ($LASTEXITCODE) { throw 'Section scoring failed' }
    & $py -B research/v2/whole_leads.py --cache $bench --run $e
    if ($LASTEXITCODE) { throw 'Single-input scoring failed' }
}
```

## 跨材料的引言、改写和混合段（第 51 节）

在完整源码目录中用以下命令核对[原始分母](intro-coverage.csv)、[固定线](intro-rates.csv)、[各排序及差值](intro-curves.csv)和[更换判据](intro-decision.json)。默认用交付包中的无正文的索引、文本指纹与原始分值，不需要原论文或已安装的分类器。论文编号有时能和公开来源关联，处理方式见[隐私说明](../../docs/PRIVACY.md)。

```powershell
& $py -B research/v2/intro_inputs.py
& $py -B research/v2/intro_scores.py
& $py -B research/v2/intro_review.py
& $py -B research/v2/intro_metrics.py
& $py -B research/v2/intro_tables.py
```

[输入复核](intro_inputs.py)用 `intro-prep.cjs` 调用应用的小节定位和重复词检查，再使用第 50 节原始入口。第 2 步检查两套本地原始分的指纹、截断、设备、精度与通道计算。第 3 步重放窗口判定和合格的整节读数，对照生产代码和独立算术。第 4 步重新抽样并核对第 3 步。第 5 步复算[专题报告](INTRO-TRANSFER.md)与所有输出，包括哪些必要条件没有达到。第 50 和 51 节的所有 `--record` 选项均只用于空白输出的首次建立，不适合覆盖已有结果。

**有完整公共缓存时的检查。** 需要第 49 节三份压缩包、`academic_text.parquet`、`development.json`、`windows.jsonl` 和 `verified`、`temporal` 的源文件及索引。缓存必须来自对应版本的重建，程序验证原始输入和程序摘要。两条命令会从原始字段独立运行。第二条还会给实际原文重新关联包内分数，逐窗确认标记及整节统计。均不需要 GPU。

```powershell
& $py -B research/v2/intro_inputs.py --cache $bench
& $py -B research/v2/intro_review.py --cache $bench
```

实际重新推理需要相同的两款分类器、运行库、硬件和精度。下面的 `both` 依次执行两款，每次只对一稿做请求，完整载入每款组件一次。改为 `desklib` 或 `luca` 只运行其中一款。仅重新比较，不改原文件。核对输出中数值不同的字段数，计时会变化。

```powershell
& $py -B research/v2/intro_scores.py --cache $bench --run both
```

## 两个版本对照（第 52 节）

[离线交互版](../../docs/DetectorVersions.html)使用本节两张 CSV。`& $py -B scripts/version_page.py --check` 核对两份表的指纹和页面内容。`node test/version-page.cjs` 另用本节 JSON 核对显示与图上位置，须使用[开发说明](../../docs/DEVELOPMENT.md)中的 Edge 和 Playwright。

[预先记录的同文规则](version-plan.md)固定使用第 50 节 8,000 份与第 51 节 14,200 份字段。在 `version_scans.py` 中核对旧版文件、输入摘要值、原版有效词、片段数和高亮词比例。在 `version_results.py` 中复算两项补充实验的各自共同组，分开保留两版的可比词数和实际阈值判定，按论文重抽计算排序差。`version_tables.py` 从独立生成的不同表中核实交集样本的点估计和并列计数，检查[同文对照](VERSION-SECTIONS.md)及两份 CSV。

```powershell
& $py -B research/v2/version_scans.py
& $py -B research/v2/version_results.py
& $py -B research/v2/version_tables.py
```

`& $py -B research/v2/version_scans.py --cache $bench` 另从第 50、51 节所用公开缓存重建原始文本。核对规范化字符摘要值后，在固化的 1.1 文件夹内运行与第 1 节相同的 JavaScript，核验每个输入的五项历史读数。无需重新调用外接分类器。1.1 缺失读数的条件与 2.0 各自保留。没有把空文赋零或以阈值以下代替不可评估。

`test/bundle.py --research` 在解包后运行 174 项主检查，另有 50 个补充研究命令和五套构造测试。`test/section-studies.py` 有 14 项，`test/mix-studies.py` 与 `test/shared-study.py` 各有 8 项，`test/edge-study.py` 有 9 项，`test/natural-study.py` 有 10 项。补充命令中有些会重放前序计算，不能累加为互相独立的实验。历史重建只统计规定的 272 个步骤，补充实验始终单列。

## 保持第二节的摘要处理可复核

`raw_application.py` 对应当时的正文遮蔽方式。第 33 节为减少 LaTeX 的排版干扰，把靠近被遮蔽区域的标点放回英文词旁。曾有一次用更新的程序重放旧实验，导致 434 个比较项中 2 个不同。分别是 `raw-scores.jsonl.gz` 和 `raw-application.json`。新旧视图均有独立的检查路径，原始存档不变。运行下面第一条核对存档、输入摘要值变化和两个误报档的判定。第二条还会重新解析原始的公开材料，逐个比较两版，原文不写入结果。

```powershell
& $py -B research/v2/raw_release.py
& $py -B research/v2/raw_release.py --cache $bench
```

[比较记录](raw-release.json)保留 2,537 个输入中 169 个改变的视图指纹，其中仅空白变化 168 个。另一个来自公式和引文都被隐去的摘要，末尾缩写和引文后的句点在新版中都保留。词序列都相同，2,508 条有判定的输入中，历史排名、措辞值和两者组合逐个相同。其余 29 条两版均未判定。生成组常规样本中，相对另一份清洗后文本，历史视图有 143 个输入不同，新版有 270 个输入不同。只看分数会漏掉这类变化。此比较的范围限于快速检查，不代表外接分类器对空格和标点不敏感。

## 混合稿的文字位置与现有高亮（第 53 节）

用[第 51 节](INTRO-TRANSFER.md)同一批实际计分的输入。第一条读入压缩的四类位置标签。第二条复核三法的判定，按既有组别和各自的可评估分母重抽统计。第三条核对[正文位置报告](MIX-LOCATION.md)与[216 组比较](mix-local.csv)。另有独立的分母与标注测试。

```powershell
& $py -B research/v2/mix_positions.py
& $py -B research/v2/mix_metrics.py
& $py -B research/v2/mix_tables.py
& $py -B test/mix-studies.py
```

另有完整公共缓存时，执行 `& $py -B research/v2/mix_positions.py --cache $bench`。只需要其中的 `AIGTxt-public.zip`。从同一工作表的三列按固定顺序重建文档，核对规范化的原始字符串指纹、应用的有效词数与每词的 UTF-16 起止。逐个长度比较 JavaScript 的词组索引与 Python 穷举的原文词元组。两边使用相同的正文解析边界。位置记录只保存掩码和计数，不保存词片段或参考原文。与压缩包内检测分数的对照是复算，不需要再安装分类器。

## 同一个误报预算分给两款分类器（第 54 节）

[预定规则](shared-plan.md)只取论文配对和原始检测读数均能还原的 23 组。第一条复核第 41 和 49 节的分母、哈希、参考线和既有联合计数。第二条独立检查严格排序、并列、有限样本、矩阵、区间程序及共同阈值不可评估状态。第三条重算计数、所有配对区间、排序和核对 37 份来源。第四条复查表格和说明。使用现有离线输入，不重新推理。

```powershell
& $py -B research/v2/shared_inputs.py
& $py -B test/shared-study.py
& $py -B research/v2/shared_eval.py
& $py -B research/v2/shared_tables.py
```

[完整记录](shared-budget.json)中分组编号与两个原研究相同。四行四列交叉表的行是原稿、列是变体，顺序为两款都未报、仅 Lukkinen、仅 Desklib、两款都报。`shared-rates.csv` 共有 552 行，包括明确保留的 18 个未评估栏。`shared-order.csv` 有 207 行。`published` 是既有阈值，`finite` 计入有限样本，`shared` 每款使用一半目标。`rawD`、`rawL` 和 `minTail` 分别使用原分和两路较小上尾比例的相反数。`--record` 只在目标文件不存在时创建记录。前 53 节的重建与第 54 节分别留痕。

## 选区、参考线与高亮位置（第 55 节）

[输入规则](edge-plan.md)与[位置规则](edge-location-plan.md)各自固定分母。以下命令用交付的数字记录和散列复核，不需要下载来源文稿或权重。使用前面的 Python 环境，保留断言，启用 Node。完整逐词材料不在压缩包内。

```powershell
& $py -B research/v2/edge_inputs.py
& $py -B research/v2/edge_scores.py
& $py -B research/v2/edge_replay.py
& $py -B research/v2/edge_metrics.py
& $py -B research/v2/edge_location.py
& $py -B research/v2/edge_location.py --reports
& $py -B research/v2/edge_position_tables.py
& $py -B research/v2/edge_tables.py
& $py -B research/v2/edge_guide.py
& $py -B test/edge-study.py
```

`edge_replay.py` 把三种方法、两档误报目标的原始输入统计和读数交给正式判定程序，并与独立的 Python 计算逐项比对，保留未评估。`edge_metrics.py` 重抽论文，`edge_position_tables.py` 复算[位置计数](edge-positions.csv)，`edge_tables.py` 复算[三步变化](edge-changes.csv)、[两套规则的十六格计数](edge-grid.csv)和[解释](SELECTIONS.md)。`edge_guide.py` 默认只重算数字。

如已有第 50 节的公开缓存和图段研究的 `figure-study/windows.jsonl`，下面四步可以逐次重新解析同一原文、用两稿工具对准坐标、重建报告、执行工作台实际采用的长度提示逻辑。两款分类器的读数来自记录。此处直接调用软件模块，界面点击另见应用测试。

```powershell
& $py -B research/v2/edge_inputs.py --cache $bench
& $py -B research/v2/edge_location.py --cache $bench
& $py -B research/v2/edge_location.py --cache $bench --reports
& $py -B research/v2/edge_guide.py --cache $bench
```

只有在本地已部署并授权使用两款分类器时，才用 `& $py -B research/v2/edge_scores.py --cache $bench --run --engine both` 另跑全部请求。每款 75,272 次，各含一或两窗，共 104,360 窗。复跑会逐窗检查原分，设备和数值精度差异可能引起不一致。该步骤独立于历史的整节重建。

从空白结果生成时，在隔离副本按第一组命令顺序做，前两步换成带缓存的输入重建和实际打分，两条位置命令和长度命令换成带缓存的版本。每个生成步骤追加 `--record`，不对 `test/edge-study.py` 追加参数。目标文件必须不存在，保留原始基线与研究索引。

## 相邻版本的坐标和提示负担（第 56 节）

先用完整源码包检查 408 对初查、加上 dev 后 721 对复查，共用的 test 记录只是一份样本。两个任务和不同匹配长度不能合并计算检出率。下面五条命令不用网络或检测器权重。

```powershell
& $py -B research/v2/natural_collect.py
& $py -B research/v2/natural_tables.py
& $py -B research/v2/ambiguity.py
& $py -B research/v2/ambiguity_tables.py
& $py -B test/natural-study.py
```

要实际运行应用的两稿程序和独立的 Python 位置检查，用前面已经核对哈希的 arXivEdits 缓存。程序以匿名散列、词位、计数和导出指纹核对结果。正文只用于本地复算。原始两稿的导出和加入点线后的导出逐字节一致。命令不需要外接分类器。

```powershell
& $py -B research/v2/natural_collect.py --cache $bench
& $py -B research/v2/ambiguity.py --cache $bench
```

若要建立新记录，只在新的隔离副本和不存在的目标文件上给两条缓存命令追加 `--record`，首条生成 `natural-pairs.jsonl.gz` 后才运行复查。给各自的表格命令添加同名选项可在空的输出位置生成 [171 行比例](natural-rates.csv)、[507 项计数](natural-counts.csv)、[72 行提示比例](ambiguity-rates.csv)与[22 项偏移](ambiguity-cases.csv)。文件行数均不含表头。偏移包含三档重复出现的位置。`test/release.py` 会检查这些表与记录、区间、有效抽样数和 VSIX 内的表格一致。
