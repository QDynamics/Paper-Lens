# Paper Lens 2.1 中文使用指南

[2.1 新功能与限制](UPGRADE-2.1.md) · [2.1 实验报告](../research/v21/REPORT.md)

[下载与简介](../README.md) · [两稿与三稿对照](DRAFTS.md) · [数据与隐私](PRIVACY.md) · [离线交互对照](Benchmarks.html) · [性能实测](../research/v2/REPORT.md) · [技术说明](../research/METHOD.md) · [开发与测试](DEVELOPMENT.md)

适合英文物理和量子信息论文。**先核对原文和证据，再决定是否修改。** 不要为了减少提示而删掉误差、引用、机制、限定条件或必要的术语重复。使用 AI 辅助写作时，保留草稿与修订记录，按所在机构和期刊要求披露。

## 第一次使用

**从中文入口开始**　已在源码目录时，打开 [Start.html](Start.html)。若使用 `paper-lens-desktop-2.1.0.zip`，先完整解压，再打开顶层的 `Start.html`，保留同一目录内的子文件夹。图 2(a) 的例子展示怎样用原始数据核对上升或下降的说法。轻量包不含研究归档和模型权重。独立使用 VSIX 时，在命令面板进入，无需启动页。 本页的安装文件和校验文件链接针对解压后的完整源码包。研究报告中的源码、数据和测试链接也以完整源码包的目录结构为准。

![中文入口及三个测点的图解读练习](images/desktop-start.png)

- **浏览器**。把 [Paper Lens.html](../dist/Paper%20Lens.html) 下载到本地再打开。点击左侧文件名，选择 **Open file…** 读取 UTF-8 文本、Markdown 或 LaTeX，单文件上限 2,000,000 字节。也可从 **New draft** 开始。离开前用 **Copy** 或 **Download a copy**，网页没有自动保存。
- **VS Code 桌面版 1.100 或更高版本**。在扩展栏的省略号菜单选择 **Install from VSIX…**，选择 [本地安装包](../dist/paper-lens-2.1.0.vsix)。打开文稿，按 Ctrl+Shift+P，运行 **Paper Lens: AI Detector**。留空选择分析当前文件，选中一段则只分析这段。**Paper Lens: Check Scientific Evidence** 直接打开证据视图。
- **修改与复核**。先在面板内修改，等待重新分析。单文件可用 **Apply to VS Code** 写回原范围，再由编辑器保存或撤销。出现 **Source changed** 时先复制自己的改动，从更新后的源文件重新打开。已运行的本地分类器和网站分数不会沿用到新稿。报告失效后可用 **Find prior previews** 回看仍能定位的原摘录。
- **改稿**　有一份旧稿，打开[两稿变化](Drafts.html)，或运行 **Paper Lens: Compare Two or Three Drafts**，选择 **两稿变化**。A 放旧稿、C 放当前稿。两版各算一次，核对同一位置在前后文里的提示。 [点线](DRAFTS.md)表示完整写法不同或另有相同的六词片段。遇到功率单位、负号、测量条件和重复段落，请查看两处原文。
- **合稿**　有两份参考稿时，打开[三稿对照](Drafts.html)，或从 VS Code 运行 **Paper Lens: Compare Two or Three Drafts**。前者独立运行，后者能把当前稿里的选词定位回编辑器。

### 五分钟练习

1. 浏览器左上角菜单选 **Try a paper with a figure**。扩展用户打开 [manuscript.md](../examples/manuscript.md)。示例数字均为虚构。
2. **Science → Evidence**。从 “Across all four devices” 跳到 Results。四个误差中有一个为 3.6%，所以 “below 3 percent” 无法概括全部四个器件。先核实阈值与测量定义。若数值确实如此，可写 “Three of the four fitted errors were below 3%. The fourth was 3.6%.”
3. 找到 “rises” 并点击图注的数值。图 2(a) 的延迟从 1 ms 到 4 ms，可见度从 0.81 变为 0.43。点击 **Figure data → Example → Check data**，核对三个点和误差。修改 “rises” 后再撤销，观察证据提示重算。
4. **Science → Logic**。引言第一句的 “this ambiguity” 指什么？可以先交代光学增益变化和场涨落都能降低对比度，再说明为什么第二条参考条纹能区分两者。回到结论，检查增益在一对脉冲内保持稳定这个前提是否仍然成立。
5. **AI Detector → Inspect windows**。观察哪些正文可比较，哪些只显示原始分数。点击文字跳转。比较短句时保留完整上下文。打开 **Report → Preview text checklist**，先看值得回到原文复核的地方，再选 **Save text** 或 **Save JSON**。

![示例中正文和图注的比较](images/science.png)

继续试用[同一张图的两版英文稿](WALKTHROUGH.md)。修订稿纠正了分母和方向，摘要原始分却升高。跟着两份核查单逐条确认科学结论和仍然缺少的数据。

### 保存一张可读的核查单

看这份[由示例稿和三行数据生成的核查单](../examples/review-checklist.txt)。三个窗口都未超过参考线，独立的科学检查依然找到了五处待核对内容。`L3 C328` 表示第 3 行、第 328 列，定位到摘要的范围表述。`L15 C35` 定位到趋势词。`Series 1` 指向解析后的第一组数据。看到 `[ ]` 时先回到原文确认，不要根据检测分数删除物理条件或数值。

文本版按类别列出重点，限制较长列表。要保留各窗口的原始分数、参考组、句子分差、跳过原因和证据位置，用 **Save JSON**。两个版本都可能包含敏感的标题、术语、数字、文件名和输入指纹。关闭预览会清空预览内容。手动保存的文件由你管理。

命令行可在源码根目录读出相同结果。若省略 `--output`，结果输出到终端。文件名须是尚不存在的本地路径。

```powershell
node scripts/analyze.cjs examples/manuscript.md --data examples/figure.csv --text-report --output my-review.txt
```

## 读懂 AI Detector

<a id="same-draft"></a>
### 比较两份报告

[打开独立的同稿对照页](Compare.html)。页面自带[虚构稿](../examples/coincidence.md)。引言第一窗有 69 词，两份报告都给出 0.11213637 的原始分。通用阈值约为 0.071，物理阈值约为 0.727。两者显示的高亮覆盖是 69/256 和 0/256。**改变的是参考对象。** 读者仍须查清哪组测量能支持选用某一时间窗。

![同一段引言在两种参考中的原始分、报警阈值和百分位](images/same-draft.png)

1. 在 HTML 或 VS Code 打开同一份论文，保留原文、选区、格式和章节入口。每次改一个设置，例如从 **General** 改到 **Physics**，各用一次 **Report → Save JSON**。两份文件使用不同的名称。不要选窗口输入、分类器评分或纯文本核查单。
2. 在同稿对照页依次打开报告 A 和 B。先读 **判定不同**，再按引言、摘要或涉图窗口筛选。涉图窗口可能只引用了图号。只打开 A 也能查看分数、阈值和百分位。单个窗口的报警由未取整分数严格大于阈值决定。不同方法的数字不能直接相减。
3. **载入原文** 是可选操作。打开当时的 UTF-8 正文、原选区或项目展开文本。页面只在指纹、行和列相符时显示原句。跨版本修订请回到主应用的 **Versions**。本页要求正文相同，避免把边界变化误读成评分变化。
4. **未评估** 包括单方或双方没有参考的情况。**导出 CSV** 只导出当前筛选里的位置、类别和读数。行列从 1 开始。`window_id` 从 0 开始，`start_utf16` 与 `end_utf16` 使用左闭右开区间。报告里项目来源、短引文和实际段落不会写入这份 CSV。原报告仍可能含敏感内容。文件用完可点 **清空**。

**复查的代价**　先看 [两款检测器的逐项分歧](../research/v2/SECOND-READ.md)。同样在 Physics 5% 档，146 对量子引言上，Desklib 单独检出 96 份改写、标记 3 份原稿。两款中有一款越线就复核，能多找到 10 份改写，也会多提示 10 份原稿。只看共同提示会漏掉 121 份改写。建议用同稿对照找出分歧的具体句段，回到文本查证，保留两项读数。

**两款都提示才复核，还是有一款就复核？** 两款各用 5% 不代表两款一起看仍然是 5%。同一组 146 份量子引言原稿，Desklib 报 3 份，Lukkinen 报 12 份，任一越线会报 13 份。另一次试验用同一个目标，各分一半。原稿报 7 份，但找到的改写也从 106 份降到 82 份。应用让你查明哪份报告标出哪一处，保留各自的原分。[共同预算实测](../research/v2/SHARED-BUDGET.md)给出摘要、引言和图段的完整对照。

### 为什么加一个词会整段变色

用 **AI Detector** 打开[虚构的 90 词引言](../examples/selection-c.md)，保留 **Physics** 和 **5% budget**。在概览里看 **Same text, different flag**。长稿可以在 **Inspect windows** 中查看相关小节的末窗。

![同一份 90 词原文分别使用两组参考，只有在用的那一行决定提示](images/reference-change.png)

- **In use** 表示实际参照。第 90 词让这一窗改用 120 词参考。快速分 0.3627，超过 0.2848，因此 90 个词一起着色。
- **Trial** 保持文字不变，套用相邻长度的参照。换成 60 词参考后，快速分变成 0.3140，低于 0.7266。这个结果不会写入报告，也不计入覆盖率。
- 要判断是哪种变化起作用，先在[两稿变化](DRAFTS.md)中对照 A 和 C。这个示例的两个版本都只在长参照下越线，不能凭此给新增的 `background` 判来源。

**什么时候会看到提示。** 以同一章节内连续、同一类型的有效正文计算。正文 44 或 45 词、摘要 79 或 80 词时，说明何时才有可比结果。摘要超过 360 词会失去整篇摘要参照。正文尾部 89 或 90 词可以在默认统计和两个本地检测器下作同文换组试算。快速检查要重算统计量，本地检测器只换参考线，不额外调用分类器。149 和 150 词、178 到 180 词提示重新划窗，不能把两个不同输入的读数都归因于单个新增词。更长正文前部完整的 120 词窗保留，长度提示只解释尾部。

**实测有多常见。** 在[2,803 对引言](../research/v2/SELECTIONS.md)上，89→90 词时，Physics 5% 快速检查新增 65 份原稿、401 份改写的提示。其中 59 和 375 份在两份文字上都只随比较规则改变。若你遇到这种情况，先到[两稿变化](Drafts.html)用 A、C 各自的实际行和试算行核对，再固定同一小节检查全文。不要为了改变颜色而删去必要的物理条件。

**如何撤销。** 两次整篇替换、替换选区和随后键入的内容各自占一步。按 `Ctrl+Z` 回到上一步，`Ctrl+Y` 重做。连续在相邻位置键入同类字符或删除时，相隔不超过 750 毫秒的输入可合并为一步。浏览器关闭后不保留这份历史。

### 刚好跨线时如何复核

已经安装可选分类器时，可在源码目录执行下列命令。只复核正文主窗口，每个不同输入在另一进程里单独送检一次。处理时间会增加。把保存的 JSON 作为报告 A 打开，看到 **附逐条复算** 后选择 **复算翻转**。这一步不需要报告 B。

```powershell
node scripts/analyze.cjs examples/coincidence.md --engine desklib --check-batches --output desklib-review.json
```

`research.batchReview` 保留原序和逐条的分数、百分位、原始通道、阈值与位置。`added` 表示逐条复算后新增，`lost` 表示原来报警而逐条未报。只改变批次搭配也可能造成差异。一次复算没有翻转仍不能保证换设备或再次重排时不变。请同时保留原始判断。见[实测的两例摘要和引言](../research/v2/REPORT.md)第 48 节以及[所有发生翻转的位置](../research/v2/BATCH.md)。

### 从提示跳到原文

打开[虚构的光子符合实验稿](../examples/coincidence.md)，选 **General**、**5% budget**，点 **Review 1 flagged passage**。此设置是为了演示跳转。原稿的 256 个有效词分为四窗。引言第一窗有 69 词，Body contrast 为 0.112，参考界线约 0.071。高亮占可比正文 27%。**这 27% 只回答哪些位置进入了提示窗。** 面板下方旧版入口旁的 Archive rank 67.4 是单独的一项统计。两者都不能估算 AI 写了多少字。换回默认 Physics 档时，此例没有越线窗。

![从引言提示跳到 69 词的完整区间](images/review-passages.png)

有多处提示时可按章节筛选，前后箭头只在有提示的窗口之间移动。**Inspect windows** 则逐个查看所有窗口，包括低分和没有适用参照的范围。同一篇稿子不宜反复挑选最合意的阈值。先确定论文类型、算法和误报预算，再查看两稿差异。

### 只检查当前小节

1. 在 VS Code 中打开[示例稿](../examples/manuscript.md)。把光标放在摘要里，按 Ctrl+Shift+P，运行 **Paper Lens: Check Current Section**。命令会识别显式的摘要、引言、结果或讨论标题。面板显示来源行号和正文类型，标题留在文件里。
2. 选择一小段运行此命令，会检查该小节的全部正文。如果只想检查所选几句，请改用 **Paper Lens: AI Detector**。遇到多个光标、跨标题、没有可识别的标题或无法安全分离的小节时，命令会提示重新选择。遇到子标题时，以子标题划分的小节为单位。
3. **Apply to VS Code** 只替换这一段原始范围。要检查摘要和结果是否一致、图注能否支持解读，回到编辑器，取消选择，运行整稿检测。检查当前小节时无法直接发送到 Grammarly。

浏览器中直接全选并替换首页示例，未经手动指定的示例类型会重置为自动。打开无标题的新稿后，面板有 **Abstract** 和 **Introduction** 快捷入口。选择前先确定文字的实际用途。切换会重新评分，已载入的其他分类器结果会失效。普通编辑保留所选类型。

![无标题材料的类型提示和快捷入口](images/entry-hint.png)

在 880 篇有可比较摘要的历史论文中，按正文检查和按摘要检查分别有 67 和 63 篇提示。虽然只差 4 篇，有 112 篇的提示状态发生变化。选错类型会改变参考分布，还可能改变分窗。详见[第 43、44 节](../research/v2/REPORT.md)。

### 引言要检查开头还是整节

**先用整节定位，再看原句及上下文。** 只检查最前面的 120 词，会忽略研究缺口或贡献出现在后文的情况。整节中的某一窗有提示时，先看这一窗。若整节可比字数足够，另看 **How many alerts are unusual?** 里引言高亮占比相对于整节参考的位置。**Sections & coverage** 会列出各节可比词数和提示窗数。只要一窗触发和整节高亮超过参考线回答不同的问题。

适用时，**Introduction** 那行末尾的 **Mean window percentile** 是各窗参考百分位按可比词数加权的平均值。例如一个 120 词窗为 80，另一个 60 词窗为 20，平均值就是 60。它保留了阈值以下的差异，不会改变高亮。不要把 60 写成“有 60% 的文字由 AI 起草”。在 **Report → Save JSON** 导出的 `research.groups` 中，找 `role` 为 `introduction` 的条目可查 `mean`、`fraction`、`words` 和 `blocks`。若 `state` 不是 `experimental`，本次没有可用的整节结论。另见[固定线实测](../research/v2/WHOLE-FIXED.md)与[相同误报水平下的回看](../research/v2/WHOLE-ORDER.md)。

[切换检查范围和检测方法](Sections.html)。以量子引言和 Desklib 为例，146 对中，单看应用第一窗提示 3 份原稿，检出 96 份改写。看遍引言的所有窗口后，提示原稿 8 份，检出 117 份改写。这组论文中的原稿通常更长。该结果只适用于此处的改写材料。另有 40 份根据论文材料重新起草的引言，两款本地分类器共同漏掉 38 份。

**混写时要回到局部。** [另外一组 2,422 份混合稿](../research/v2/INTRO-TRANSFER.md)用 Desklib 的整节覆盖提示找到 882 份。若改用均值阈值只找到 754 份，同时原稿提示从 114 增到 219。写作时只改动一段，就从原稿、当前段落与前后句开始核对。即使整节均值偏低，也有必要检查具体改动。[两代快速检查](../research/v2/VERSION-SECTIONS.md)的同文实测也区分了排序和实际提示。

### 从旧版升级，实际差多少

打开[同一篇论文，两代检测器](DetectorVersions.html)。页面自带两张统计表，不需要加载你的稿件。先用默认的 141 对量子物理引言试一次。

1. **按现有设置**。1.1 旧分析线下，原稿提示 31 份、改写稿检出 72 份。2.0 快速检查按物理 5% 档为 1 份和 28 份。下面的两张小表说明变化来自哪些稿件。旧版报、现在不报的原稿有 31 份，另有 1 份只在新版提示。
2. 点击 **Desklib**。原稿提示 7 份，改写稿检出 115 份，漏掉 26 份。数字来自该组实测。要在自己的稿件上用这个分类器仍需另外安装。
3. 切回 **2.0 快速**，选择 **按误报率比排序**。选连续排名和平均百分位。固定两者实测原稿提示率均为 5%，改写检出分别为 15.6% 和 56.0%。这是插值读数。平均百分位不会直接触发整节提示。
4. 再选择 **量子物理引言 · 两稿等窗数**。只剩 36 对，差值的区间包含零。选择单窗摘要时只能按原分排序。只有原稿的 PMC 材料没有检出率。页面底部可另存全部 CSV。

![两代检测器的实际原稿提示、改写检出和同稿变化](images/detector-versions.png)

![量子引言按相同论文对照，首窗与整节各有多少原稿和改写触发提示](images/sections.png)

**粘贴前看一眼图注边界。** 从 PDF 或网页复制一节时，若图注和之后的正文粘在同一段中，程序可能把整个段落看成图注。先在副本中还原实际段落边界，保留完整内容和原始文档。若扫描后没有可比窗口，请先看 **Inspect windows**。不能把空结果记成零风险。

### 按正在写的部分选入口

| 手上有什么 | 入口 | 先看什么 |
| --- | --- | --- |
| 一段无标题的量子摘要 | **Abstract**，保留 **Physics**，在 **Abstract field comparison** 选 **Quantum physics** | 正文词数是否在 80–360 之间。原方法和子领域校准的提示可能不同 |
| 已有摘要和引言 | **Science → Outline**，再看 **Logic** | 研究问题、研究缺口、物理机制、方法和主要结论能否指到明确句子 |
| 含有图号的结果段 | **Science → Evidence → Read figure interpretations** | 先看候选解读句和图号，再核对图注、面板、单位、比较对象和数据 |
| 只有一份独立图像摘要 | 类型选 **Standalone figure summary** | 只读原始分数。缺少与任务匹配的原文分布，不给阈值或高亮占比 |
| 同一研究的两稿 | **Science → Versions** | 两稿分别有哪些增删，符号、条件、证据性质和数字有没有变化 |
| 想抽查某段是否有起草痕迹 | **Compare three paragraphs · CS papers** | 只以计算机科学论文为参照。主检测分和科学判断都保持原样 |


**Research scan** 是 2.0 的研究正文检测入口。正文和摘要各有参考集。默认 **Auto · body** 将无标题选段按正文处理。粘贴单个摘要时手选 **Abstract**，引言选 **Introduction**，单独的看图讨论段选 **Figure reading**，孤立图注选 **Caption**。带标题的全文尽量保留标题、图注、标签和段落分隔。

| 读数 | 含义及使用方法 |
| --- | --- |
| Raw | 本次信号的连续值。不同算法的尺度不同，不能直接相减，也不能读成作者概率。 |
| Percentile | 在所示参考原稿中的近似排名。查看参考规模、文本角色和长度。接近阈值时，少量改动或设备精度就可能改变提示。 |
| Flag coverage | 落在提示窗口中的词数除以有可比参考的总词数。一篇短摘要如果只有一个窗口，一个提示就会覆盖 100%。不能据此判断 AI 参与的比例。 |
| Analyzed | 有效正文中能得到读数的比例，包含缺少匹配阈值的部分。没有合适参考时，覆盖率与越线窗口数显示横线。 |
| Above cutoff | 统计原始值严格高于阈值的可比较窗口。覆盖率按这些窗口中的正文词数除以全部可比较词数计算。 |
| 可评分、可比较、跳过 | 有些段落可以取得原始分数，却缺少合适的阈值。被跳过、截断或缺参考的文本保持未判定。拟比较两稿时先核对各自分母。 |
| 连续归档排名 | 在 **Open legacy highlighter** 入口旁单独显示。各窗口的旧版连续排名按有效词数加权。即使用了本地分类器，这一归档对照仍来自旧算法。 |
| Physics / General | Physics 对有资料的摘要、引言和讨论图的窗口取通用阈值与物理阈值中较严的一项。其余使用通用参考。General 只用通用参考。 |
| 5% / 1% budget | 在参考原文上设定的误报目标。它不能保证一篇新论文或所有学科都达到这个比例。降低预算常会漏掉更多改写。 |

核心窗口互不重叠，正文按章节和类型分开。少于 30 个有效词的片段不成窗。一般正文 45–89 词参照 60 词样本，90–149 词参照 120 词样本，非标准长度属于迁移使用。完整摘要需要 80–360 词才能使用摘要参考。图注暂不设来源报警阈值。有效词数经过标记遮蔽和分词，可能与编辑器不同。非英语、公式密集、宏复杂、仅有标题或节选从数学环境中间开始时需格外谨慎。

**先读章节，再定位措辞。** 点击区段或窗口色带，选择 **Select wording** 或原文片段。快速扫描的句子、分句、单词以及 **Test my selection** 显示暂时省略相关文字后分数怎样变化。这一步不会编辑正文。换用独立分类器后，不会把快速算法的词语解释冒充为分类器解释。

打开[含图示例](../examples/manuscript.md)，选择摘要第一窗，展开 **Sentence & wording**。上表保持原句顺序。每行从左至右是句子编号、有效词数、暂不计入这句话时的变化条、剩余原始分、与完整窗的差值。条长只在当前窗口内可比。负号表示忽略该句后分数更低。点 **S1** 定位原文。排名从 26.398 降到 12.747，但这个问句交代了要测的物理量。删掉它会让读者难以理解研究目的。

![首句对整窗分数的影响和原文位置](images/sentence-effects.png)

窗口只包含一部分、句子少于 6 个有效词或移除后不足 30 词时，表内标出原因。可在下方逐句查看，选择 **Clause** 或展开单词，再检查自己的选区。越短的文本越容易受局部措辞和长度影响。展开此表时导出的 **Report** 只给当前窗追加 `sentenceEffects`。对全部窗口导出，可在源码目录运行 `node scripts/analyze.cjs examples/manuscript.md --sentence-effects`。外接检测器需另勾选 [Compare sentence changes](#local-sentences) 才会运行逐句对照。

- **Offline abstract score** 默认 Archive rank。可试 Rank + phrasing，或只看 Phrasing。**Inspect local patterns in abstracts** 在摘要内增加相互重叠的 60 词上下文，用独立校准的最大值阈值，**Full context** 展开实际输入。定位短区间只用于导航。需要在运行分类器之前决定是否开启。
- **Offline body score** 默认 Body contrast。实验选项 Contrast + phrasing 利用同篇论文中改写、摘要化与保留片段的用词差异。点击带符号的词回到正文。高贡献词可能只是学科术语。切换后不会套用原算法的整篇阈值。
- **Revision wording · 120 words** 是另一个可选正文算法。它单独计算摘要改写、正文释义和归纳的用词信号。只有刚好 120 个有效词的正文窗口使用这种算法，其他长度仍用 Body contrast。窗口数显示在选项下方。不同算法的分数不可相加。短窗、整篇摘要和整篇论文均不套用这项新阈值。
- **PDF extract or proof** 适用于从论文页面提取的文字或证明。勾选后只看原始值，停用该稿的研究扫描阈值、辅助定位报警和旧归档高亮。原文、结构、数值核对仍可查看。若只标记了部分 LaTeX 证明环境或 Proof 标题，普通窗口保留研究对照，覆盖证明的窗口留空。旧版高亮因可能跨界对整稿停用。应用无法自行确定一段粘贴文本是否来自 PDF。
- **整篇和章节**。整篇至少 5 个可比窗口、600 词，引言或图解读组至少 2 个、150 词。满足方法和参考要求时才提供组级覆盖率对照。分组是对同一批窗口的不同观察，不能相加。长文只要检查得多，碰到一个误报就很常见。
- **邻窗分析**。Desklib 有至少 5 个未截断的 90–149 词正文窗时，可另看相同章节和类型中紧邻窗口的辅助结果。它在某些混写语料中改善召回，也会把相邻原文带入提示。不改变主分数。
- **Show 30-word targets**。默认关闭。勾选后，按 30 词标出可比正文范围。至少要有五个恰好 120 词的合格正文窗。用滑块、箭头、Next above 和原文引句跳转。点 W4 +30 等标签可查看参与评分的 120 个词。数字 ×1 或 ×3 是该上下文的权重。这个选项始终在本机用正文对照加措辞，独立于主检测器和 Physics 档。关闭后回到原有高亮。
- **2022 check**。对 Physics 主阈值已报警、长度符合历史样本的摘要、引言和图解读，展开查看同一分数在较严阈值下是否仍会报警。另列 2022 年 1–10 月原稿报警数和已知改写检出数。两边变化可能都很大。Same cutoff 表明附加参考没有提高阈值。主结果、原文高亮和全文分母保持不变。没有可比改写样本时不显示检出率。
- **How often did figure rewrites trigger an alert?** 在 Physics 下，本窗正好 120 词并含明确数字图号时，可展开看 600 篇多学科论文中同一方法和阈值的表现。列出的原稿和机器释义来自同篇论文的不同段落，另有收紧标点空格后的变化。这里评估语言模式。核查曲线和图中数字请使用 **Science**。
- **Drafts from research notes**。在 Physics 里，整摘要、120 词的引言开头和带数字图号的 120 词图段可查看同题起草实验。展开会同时显示 40 篇早年原文和同题新稿各有几篇超过当前方法的门限。试验者只看题名、一段笔记、图和图注，另写英文科研稿。以引言为例，5% 档下四种方法合计只找到 2 篇新稿。即使没有高亮，也应逐条检查论证和证据。数字不表示你这段话的来源概率。

![展开同题起草对照，检查早年原稿报警和新稿检出](images/matched.png)

### 量子摘要与笔记起草

切换 **Abstract field comparison** 的子学科只改变额外面板的比较依据。它固定使用排名加措辞，和主检测器的选择独立。只对一个可完整解析的摘要给出对照。不要挑选最满意的阈值。量子主测第一个 5% 档中，1,027 篇原文有 25 篇触发原有 Physics 线，分领域后有 51 篇。相同的 1,015 篇润色稿分别找出 676 和 792 篇。参见[分领域、年份及提示语](../research/v2/FIELDS.md)。

![第二种标尺与原标尺并列显示](images/subject.png)

另可打开[笔记起草示例](../examples/note-drafts.md)，保持 **Physics**，勾选 **Compare with drafts from notes**。使用明确标为 Abstract 的完整 120–260 词摘要，或明确标为 Introduction 的连续开头 120 词。标头无法识别或上下文中断时会保留原因。点击词项回到原词。正负值说明它对这项统计量的作用。缺少某种形式也会影响分数。60 篇复核使用同一个开发会话起草，不能据此判断其他写手或工具。图解对照误报越过预设上限，所以该面板没有给它设置通过线。

![对照同会话起草习惯，查看具体词项](images/note-drafts.png)

**篇幅不足时保留未评估。** 在[补充实验](../research/v2/NOTES-TRANSFER.md)中，第一批重写为 88–117 词。它们可以使用部分其他读数，但没有一个符合笔记相似性要求。另 55 篇在长度核对后有 34 篇能同时比较三种终稿。5% 档提示了 23 篇重写和 2 篇局部润色，也提示了 3 篇自然修订。重写均由同一开发会话完成。

若用 **Rank + phrasing** 再看一次，两项各自提示 3 篇不同的自然修订，取并集会报出 6/34。请把这个选项用于理解本次写作中常见的措辞，保留修改记录。请勿为了达到篇幅要求拼接无关句子。

### 手动对照相邻三段

打开[长文示例](../examples/long-form.md)。展开 **Compare three paragraphs · CS papers**，输入 **2** 并点 **Compare**。也可把光标放在引言第一段，选 **Use cursor**。P2 至 P4 是这份稿件的三段引言。编号按全文可解析的段落从 1 计，包含摘要。每段需要 45–360 词，不能跨节、包含图注、证明或摘要。开启只读原始分数时不可用。

每段按相同的词项表独立计分，用这三段中的最高分和 504 组原稿的最高分比较。点 P2 跳到整段，点 **through** 查看词在句中的作用。这里的正负贡献假定长度和其他特征不变，不能据此推算删词后的实际变化。改稿后自动清空。比较会写入当前 JSON 报告的 `research.three`，不改变主窗口。

![示例的三段引言与可跳转的词项](images/three.png)

[保留测试](../research/v2/TRIPLES.md)的 348 篇会议论文里，标出了 137 个起草段，漏了 211 个。纯原稿按每篇比较一组误报 20 篇，重复检查 1,306 组后同一批论文有 46 篇至少一次越线。物理图解小样本中只找到 3/29。不要把每篇扫描很多组后的最高读数与单次校准混用。

### 试用完整 120 词的修订用词检查

打开[虚构谐振腔测量](../examples/revision-wording.md)，选择 **AI Detector → Offline body score → Revision wording · 120 words**。进入 **Inspect windows**，展开用词贡献，点选短语核对原位置。正负贡献都可能来自正常用词。此例没有超过门限，仍可用 **Figure data** 导入[对应测点](../examples/legend.csv)复核趋势和单位。命令行可运行 `node scripts/analyze.cjs examples/revision-wording.md --body cross --data examples/legend.csv`。加 `--raw-only` 可关闭门限，不能同时使用 `--targets` 或 `--contexts`。

![带数字图号的完整 120 词正文与各词的有符号贡献](images/revision-wording.png)

### 用一篇实测漏检稿读懂定位

导入[虚构腔体实验稿](../examples/long-form.md)。选择 5% 档并打开 **Show 30-word targets**。这里的 833 词是合格正文窗口中的词数，其中五个恰好 120 词的窗口可以定位，共 600 词，分成 20 个目标。选择第八个目标会看到它所在的四个上下文，分别有自己的起点和权重。界面上的 W4 +60 表示从第 4 个窗口开头向后 60 个词起读。点标签看上下文，再点引句回到 30 词范围。

这篇虚构稿由本轮主会话生成。实测没有目标高于 5% 档的阈值，读作 **0/20**。不能把结果解释成全部人写。相反，长文中只高亮一处也很常见。请同时看 **Evidence and limits** 中单次抽查与全稿逐处检查的不同历史误报率。

![在正文和四个上下文间跳转](images/body-targets.png)

![实验性用词贡献和量子引言历史误报提醒](images/body-phrasing.png)

**Archive highlights** 切回原有分段高亮。**Model** 是旧版 90–250 词摘要对照。**Review** 提供编辑建议，**Style** 按你另外粘贴的参考段落比较风格。**Paper Lens: Review Writing** 与 **Paper Lens: Toggle Inline Suggestions** 分别打开建议面板和原文编辑提示。旧版高亮、网站分数、2.0 研究窗口和科学问题各自独立。

<a id="local"></a>
## 怎样判断某个方法值得用

打开[离线交互对照](Benchmarks.html)，无需输入文稿。这里的数字来自固定实验，选择分组不会更改写作软件的设置。

1. 选 **历史语料 → 摘要 → 量子物理 · 主测 → 润色 → 5%**。点击 **排名加措辞**。1,015 篇原稿有 51 篇报警，同组润色稿有 792 篇检出。对比档案排名，按两种原校准线的检出差是 22.96 个百分点。
2. 再看 **排序诊断**。把原稿误报率都取到 5%，两者检出率差为 22.17 个百分点。该值由测试曲线插值得到。实际使用时仍然按校准集定线。如果差值区间含零，保留不确定性。
3. 选 **查看新稿测试**。两稿词表只检出 58 篇轻改中的 3 篇，却提示了 8 篇自然修订。切换 **引言** 能看到同题新稿有 38/40 份被四种方法共同漏掉。测试组的起草方式和文本来源不同，历史表现不能替代这组结果。
4. 选 **图解读** 时注意区分同题起草和历史局部改写。历史图段的对照位于同一篇论文不同位置。是否有数字图号、是否同时出现解读线索会影响样本。该实验不判断物理结论是否成立。
5. 用 **导出本组** 保存按原记录精度保留区间的 CSV，展开页底的分组标识查看原始文件和字段说明。两列图形量程不同。打印时留下当前分组、校准目标、所选方法和说明。

## 可选的本地检测器

已有设备安装完成后，无需重复下载。安装工具需要源码包中的 `scripts` 目录和 Python 3.11 或 3.12。进入源码根目录，先看是否已就绪。无 `--install` 的检查只核对环境和文件。

```powershell
python scripts/setup_local.py all
```

若缺失，按需选择下面**一条**安装命令。安装将联网下载 PyTorch、依赖和固定版本权重。Desklib 约 1.75 GB，luca 约 2.24 GB，均不含环境。磁盘和内存需要额外余量。可用 `--cuda` 选择 CUDA 12.6 的 PyTorch 包，已有匹配环境时不要随意更换后端。

```powershell
python scripts/setup_local.py desklib --install
python scripts/setup_local.py luca --install
python scripts/setup_local.py all --install --cuda
```

- **VS Code**。选择 **Local detector**，选 Desklib Academic 或 lucadagati · DeBERTa，按 **Run on device**。初次验证权重和加载可能较慢。可 **Cancel**。更改稿件后重新运行，或用 **Return to quick scan**。
- **单文件 HTML**。选 **Local detector → Export windows**。此文件含正文。在本地运行下列命令，把路径替换为实际输入。回到同一稿件和窗口设置，用 **Load scores** 选择新生成的 `.paper-lens-scores.json`。旧结果与输入不一致时应重新导出。不可将 **Report** 生成的审计文件用作检测器输入。
- **如何选**。针对与已测语料相近的引言和正文，可优先试 Desklib。对摘要局部润色另看 Lukkinen 的上下文结果，核对误报。两者各有明显漏检。不要取所有方法的最大值再沿用单方法的误报预算。具体实测见[对照表](../research/v2/TABLES.md)。

```powershell
python scripts/score_file.py desklib "draft.paper-lens-input.json"
python scripts/score_file.py luca "draft.paper-lens-input.json" --cpu
```

<a id="local-sentences"></a>
### 长稿需要等多久

先跑快速检查，确认选区和可分析词数，再按需要运行本地分类器。一次实际命令行测试中，8,397 词的公开物理论文约需 0.58 秒快速分析。装有 RTX 2080 Ti 的这台机器从启动到完整本地分类报告约需 22 至 23 秒，使用 CPU 约需 49 至 52 秒。另一次在已启动的评分进程中向第一句正文前插入一个词，76 窗中只重算 8 窗。这部分 GPU 约用 60 至 104 毫秒，CPU 约用 3.4 至 3.7 秒。启动、重新解析全文和绘制界面另计，不能用这个时间估计首次完整检查。多次单独运行命令行或评分文件，每次都重启组件。

同一稿件做逐句检查，额外产生 337 个评分输入。某句话横跨两个窗口时，两边可能都无法独立比较。报告中的跳过条目不能当作没有写作信号。独立 HTML 只能通过用户导出、另行本地评分和导回结果使用外接组件。操作途中改动输入或切换检测器会使旧分数失效。[时间、逐句覆盖与两种硬件的比较](../research/v2/REPORT.md)见第 42 节。

### 用本地检测器实测省略一句的影响

默认只计算原窗口。若已经安装组件，先打开[虚构的含图示例](../examples/manuscript.md)，选择 **Local detector → Desklib Academic → Compare sentence changes**。面板会显示额外输入数。若同时打开了摘要的相邻窗口检查，示例会显示 6 个原输入和 17 个额外输入。VS Code 选择 **Run on device**。使用 HTML 时按上面的步骤重新导出、打分、读回，组件和勾选项都要与导出时一致。

再次打开 **Inspect windows → Sentence & wording**。程序先保留通常的整窗、相邻文本和选中的整段读数，再让同一个组件对每个合格的省略版本打分。下图是一次真实的本机读数。第一窗完整时为 −1.209，暂时去掉第一问后为 −1.129，变化约 +0.080。快速统计对同一问题给出的变化方向相反。两种统计关心的特征不同，且省略一句会改变长度和上下句关系。请按它在论文中的作用决定是否保留。这里的首句有助于读者理解为什么要改变驱动相位。

![本地组件实测，省略首句后其余 74 词的结果](images/local-sentences.png)

表内只有合格的完整句能得到分差。跳过残句、短句、剩余过短或截断的读数。点击下方分句或词语仍然可以定位，分类器没有给这些词单独打分。报告包含全部申请的句子对照、原始通道和缺失原因。所有变体均不参与原有高亮和阈值。单次至多 1,200 个输入，并受字节上限约束。超限时建议选择单个章节，或关闭逐句对照。[逐句定位的实测局限](../research/v2/SENTENCE-LOCATION.md)和[实现核对](../research/v2/local-check/report.json)分别记录。

```powershell
node scripts/analyze.cjs examples/manuscript.md --engine desklib --contexts --sentence-effects
node scripts/analyze.cjs examples/paragraphs.md --engine luca --sentence-effects
```

### 让 Desklib 读完一段

打开[段落示例](../examples/paragraphs.md)。在 **Local detector** 中选 Desklib 并勾选 **Compare whole paragraphs**。需要重新评分。独立 HTML 需重新导出输入再导入相应分数。段落比较针对 90–360 词的英文正文，摘要、图注及越界段落没有这个比较。选一段读整段、最突出窗口和相应的门槛。两个分数不会相加。

![整段和窗内最高值的不同结论](images/paragraphs.png)

在[共用可评集](../research/v2/PARAGRAPHS.md)中，单篇一题有 26/592 篇原稿报警，两种方法均相同。8,875 个变体的提示从 2,898 增到 3,511。大部分增益来自校准差异。1% 档和短段有退步，不能把任意窗口与整段中较高的一个当作最终结论。

## 图、表与主张

### 从面板找回图注、描述和上下文

打开[子图示例](../examples/panels.md)，进入 **Science → Evidence → Find a figure or panel**。选 **Fig. 2(b)**。正文里单独的 “Panel B” 没写图号，点 **Check number** 可以回到提供图号的前一句。点 **Reference** 查看当前引用，点 **Caption** 对照 2(b) 的文字说明。**Read after** 可看到本底计数描述。查看相邻句不会自动认定它在解释这张图。

切到 **Fig. 3(b)**。正文中的 3(a–c) 涉及三个面板，面板 b 的图注只描述其中一幅。只引用整张图且没有面板信息时，不应自动认定某一个子图支持这句话。见[外部标注检验和漏连例](../research/v2/PANEL-INDEX.md)。

![按面板查看引用、来源、图注和上下句](images/panel-index.png)

### 图号、解释句和数据分别核对

在 Evidence 里清除只看某一状态的筛选，展开 **Read figure interpretations**。选图号附近的候选句，先判断作者是在描述装置、读出趋势、作定量比较，还是解释机制。核对图号和面板。仅有图片时手动核对坐标与图例，工具没有从像素读数。多图同句、跨段指代和遗漏图号仍可能误配。留出组 44 个实际解读段有 35 个被找到，18 个设定或提及段中误报 4 个。首选句只有 23/44 与开发者标出的结论一致。[图解实验和明细](../research/v2/FIGURE-READING.md)

![图解读句、线索和图注](images/figure-reading.png)

### 两个数字说的是同一件事吗

打开[虚构的激光器例子](../examples/observation.md)。摘要中改型激光器的效率为 14%，正文只说激光器效率为 23%。两处数字不同。**Compare context** 会定位到 modified。展开 **Why a possible conflict was set aside**，在两句之间核对对象。展开 **Compare both statements** 对照读数和邻近条件。只有确认对象和口径一致后，才有依据核查是否写错。单击词语即可定位，不会替换数据。

![点击改型条件，查看为何保留判断](images/observation.png)

[164 对实测](../research/v2/OBSERVATIONS.md)中，初步报警 39 次，核对后有 23 对转为材料不足。剩余 16 次也都未能确认矛盾。57 对只改一处数字的模拟检验中，命中从 31 降到 27。该功能适合帮助定位，不足以裁决实验真假。


**Evidence** 中的 Supported 表示当前可见材料与所检查的局部关系一致。Possible conflict 需要复核同一对象、单位、范围和条件。Insufficient 表示现有证据不能完成判断。Review 是供作者考虑的问题。原始数据、图注和正文可能分别出错。即使数字一致，也不能推出因果关系、新颖性或实验已经实施。

**Figure data** 接受 [CSV 模板](../examples/figure.csv)、TSV 或 JSON。先选文件或粘贴，再点击 **Check data**。一次提供要合并检查的全部系列。**Remove evidence** 可移除。图表可点击打开对应系列和点。**Open image** 另附一张标注图号的 PNG/JPEG，最多 8 MB，供你人工读图。软件没有从像素自动提取曲线、坐标或误差棒。

```csv
figure,panel,series,x,y,error,xLabel,xUnit,yLabel,yUnit,xScale,yScale
2,a,echo,1,0.81,0.02,delay,ms,visibility,,linear,linear
2,a,echo,2,0.62,0.02,delay,ms,visibility,,linear,linear
2,a,echo,4,0.43,0.02,delay,ms,visibility,,linear,linear
```

```json
[{"figure":"2","panel":"a","series":"echo","xLabel":"delay","xUnit":"ms","yLabel":"visibility","points":[[1,0.81,0.02],[2,0.62,0.02],[4,0.43,0.02]]}]
```

- 表头区分大小写，必需 `figure,x,y`。图号可写数字或原标签，表格请明确写 `Table 2`。多图例用不同的 `series`。还可以带 `source` 和 `condition`。同一图号、面板、系列的元数据须一致。请检查图注对应哪个样本与哪个对照。
- 双纵轴可加 `yAxis`（left 或 right）。还可分别提供 `color`、`marker` 和 `lineStyle`。例如 `blue,circle,solid` 或 `red,square,dashed`。标记可用 circle、square、triangle、diamond、star、cross、plus、none，线型可用 solid、dashed、dotted、dash-dotted。未知的字段留空，使用 `none` 会明确声明没有标记。支持的颜色名可看[字段列表](../lib/legend.js)。预览逐条绘制，按原图一侧显示纵轴。预览颜色会为对比度作调整，原图以所附文件为准。
- 可同时导入[双轴虚构稿](../examples/legend.md)和[测点文件](../examples/legend.csv)。电压在 2–3 ms 从 27 mV 降到 26 mV，之后回升。检查「单调上升」提示的两个测点，核对左轴、右轴和图注中的红色圆点。图例和原始测点能够交叉核查。图注与表格不一致时，仍需回看原始图和作图脚本。
- 同一系列至少两点，不能重复 x，重复实验应分系列。输入有限数，`error` 是非负的 y 方向误差。工具无法获知 SD、SEM 或置信区间的含义。按原始坐标输入，对数轴只接受正值，尺度为 `linear`、`log`、`log10` 或 `ln`。最多 400 个系列、50,000 个点，文件上限 4,000,000 字节。
- 只有图注时只能核对图注可读出的关系。两条曲线、单位换算和误差区间不明确时，先检查图例、横轴、条件及是否有匹配点。没有外部文献全文时，引用提示只检查稿内可见关系。
- 对单条曲线可以核对采样点的最大值和最小值，包括明确指定两个端点的区间。例如 `Between 4 and 8 ms, the voltage in Fig. 16(b) peaks at 6 ms.` 若文中位置有测量记录但另一个点更高，可分别打开两行读数。须有至少三个测点。遇到并列峰、误差重叠、缺少指定测点、局部峰、拟合峰或一个句子中有多条走势时，留给作者核查。测点中的最大值无法确定连续曲线的真正峰位。

![两条系列的原始点对照](images/two-series.png)

![谐振腔图例中的红色方块、虚线和右侧纵轴，表中列出各测点](images/legend.png)

**亲自检查一个假峰。** 导入[五点电压示例](../examples/sampled-peak.csv)，在 Results 下输入这句英文。

> In Fig. 16b, the voltage reaches a maximum of 5 mV at 8 ms.

点开 Science 中的峰值提示。原文 `8 ms` 对应的读数确实是 5 mV。再点另一条记录，3 ms 处达到 8 mV，因此末点并非这五个点中的最大值。换成前述 4 至 8 ms 的局部区间再检查，该区间三个测点中最高的是 6 ms 处的 6 mV。请保留端点和采样范围。

![在五个测点里跳转到数值最高的一行](images/sampled-maximum.png)

## 文章、版本和读者

在 **Science → Outline** 查看研究问题、机制、方法、结果和条件的候选句。展开 **Trace a paragraph across sections**，从摘要或引言跳到另一节的相似段落。共享词和显式引用用于检索，匹配后仍需确认同一变量和实验条件。**Reader check** 可以进行[五题读者测试](READERS.md)，需要实际读者作答和人工计分。

![跨章节定位和证据候选](images/trace.png)

### 逐句读摘要

在 **Outline → Abstract** 下展开 **Sentence roles**。每一格对应一句，按原文顺序排列。选中一格可以查看第二种读法，再点引文回到原句。展开 **Why these roles?** 可以点击贡献较大的措辞。正数支持首选，负数支持备选。分差小于 0.5985 时显示 **Open**。这些值来自语料计数，没有概率含义。若未自动识别摘要，可将独立摘要设为 **Abstract**。支持 3–16 句，单句上限 2,000 个 UTF-16 单位。

![句子功能与定位](images/roles.png)

尤其要核对同时含方法和发现的句子。参考语料来自计算机科学，在 52 篇量子物理初稿中，交付版识别出 294 句，显示 216 个判断。一个新句合并了两个旧片段，因此对应 295 个原标注位置中的 217 个，137 个与本次开发主会话的预标记一致。它不能判断物理机制是否正确，也不能给句子判作者。[实测与错误](../research/v2/SENTENCE-ROLES.md)

### 比较稿件

**看同一句的提示为何有变。** 在 [Drafts.html](Drafts.html) 点 **两稿变化**。示例将 `noise` 改为 `background noise`，同一组物理参考下的两套长度基准给出相反结果。选 **进入提示窗**，在右侧展开两窗，核对分界和参考线。选 **未对齐** 可检查新增和缺少唯一对应的词。有两份本地分类器报告时，各自载入原稿和对应报告。详见[实际读数和适用范围](DRAFTS.md)。

**三份稿件同时查看。** 运行 **Compare Two or Three Drafts**，A 和 B 分别放两份旧稿，C 放当前选区或全文。点“核对三稿”。底色表示匹配，红色下划线表示 C 中越过检测参考线的整窗。点一个词可回看 A、B 的具体句段和词间字符差异。试着找出虚构例文中小于号变成大于号的地方。可在 C 载入同一份输入的本地 JSON 报告。[逐步示例和位置规则](DRAFTS.md) · [混合稿上的实测](../research/v2/MIX-LOCATION.md)

![可见度对应句子里的两个相反符号](images/drafts.png)

**Science → Versions** 粘贴或打开旧稿，点 **Compare drafts**。检查数值、限定语、段落移动、句子拆分或合并。匹配可能失败，特别是两版都改了结构时。有原稿才能直接看修改。即使能证明一段被改动，也不知道是谁改的。**Clear** 清除旧稿。点击 **Report** 保存当前研究扫描，报告不保存完整稿件、图像和原始表格，仍包含可能敏感的术语、短摘录和数字。

### 原话没改，为什么被标出来了

沿用上面的 [coincidence.md](../examples/coincidence.md) 与 **General**、**5% budget**。在 **Versions** 打开[早期稿](../examples/coincidence-before.md)，点击 **Compare drafts**。展开 **Window alerts changed around 3 unchanged sentences**。这两份稿子只改了引言首句。后面的三句逐字未变，却有 56 个词一起进入了越线窗口。全篇 14 句原样保留，其中有 243 个可比词。

**Earlier** 和 **Now** 分别选中两侧实际打分的窗口，**Locate** 定位当前句受影响的词。程序只比较两稿各自唯一、分词可对齐、方法和参照都相同的原句。有重复句、角色改变、只有一稿得到外部检测分数或只看原始分时，结果可能无法比较。详见[两稿稳定性检查](../research/v2/STABILITY.md)。

![原样保留的三句与变动的窗口分数](images/same-context.png)

### 两稿的主张强度

打开[改稿](../examples/strength-after.md)，在 **Science → Versions** 中载入[旧稿](../examples/strength-before.md)，展开 **Check claim strength**。试着依次点 **associated** 和 **causes**。一处选中旧稿措辞，另一处选中新稿。由相关性推进到原因需要能排除其他解释的依据。第二处请检查近零失谐下到底比较了哪些脉冲，只有一个基线时要说明比较范围。

![前后稿的因果措辞及差异位置](images/claim-strength.png)

这项实验按改动句找回匹配旧句，分别检查排名、范围、优先权、证明、实验状态、连续变化、因果关系及限定语。有些范围变化仅在公式中体现，补入的整句也可能无旧稿可配。抽查 60 篇自然修订时，46 条提示中仅 12 条与开发者预先记录的类别和措辞位置一致。不能用它替代逐项阅读。[分项核对与漏检记录](../research/v2/CLAIM-STRENGTH.md)

### 两稿的历史措辞对照

先打开[后稿](../examples/physics-revised.md)，再用 Versions 里的 **Open file** 打开[初稿](../examples/physics-initial.md)。两个例子都由本次主会话为操作演示撰写。同一篇物理论文的两份摘要，各 80–360 个可见英文正文词，使用 **Physics** 且关闭 **Raw only**。有标题时可加载整篇，只有摘要内容时两稿都用 **Abstract**。检查两段对应的确是同一件工作。软件不核验署名。

勾选 **Compare historical wording**。第一块先说明跨材料测试失效。点 **Which words affected the score?**，分别点 Earlier 和 Current 下的词。正负数只表示这个词对组合算式的贡献。出现多次只取第一次，词对有两个独立位置，跳转会避开中间的公式。**How the comparison works** 给出改动幅度、校准样本和两套阈值。修改旧稿后需要再次点击 **Compare drafts**。点 **Clear** 即清空。

![在物理摘要两稿之间核对历史词项和实测局限](images/versions.png)

**这项比较不能用于认定 AI 润色。** 5% 档在旧存档上检出 584/598，但在[新的量子物理测试](../research/v2/QUANTUM-REVISIONS.md)中轻改与重写各仅检出 3/58，自然修订报警 8/58。两稿法和只看末稿的词表都在这里表现不佳。命令行需显式添加 `--version-check --prior examples/physics-initial.md`。报告中 `research.versions.transfer` 和历史表同时保存。全篇、章节和段落的主判断不读取这个值。

若出现 **aligned changes · both drafts**，展开后点击 **Earlier** 和 **Now** 下的字词，会分别定位到旧稿与当前稿。纯删除只有旧稿位置。短小的否定词、限定词和单位很容易影响结论，不能只按改动字数决定复核顺序。同一位置可能有多条同样合理的对齐方式。给定句对时[双侧词元 F1 为 0.935](../research/v2/INTENT.md)，把自动分句和配对失败也计入保守检查时是 0.788。两份文稿只能说明文字改过，不能据此判定修改者。

![对照删去和新增的原文字词](images/revision-pair.png)

## LaTeX 评分和原文位置

在[单文件示例](../examples/spacing.tex)中，文字有颜色、局部强调和引文。打开 **Inspect windows**，查看 **TeX spacing** 说明。着色参数不应当成英文词计分，引用遮蔽不应在标点前多加一个空格。选中文字会回到保留反斜杠、命令和大括号的原稿。自定义宏、跨行图题、缩写和斜杠两侧仍可能切错。[排版实验](../research/v2/TYPESETTING.md)保留了未处理好的情况。

正文中的 `Phys. Rev. Lett. 120, 012345` 等引文可能跨越多个句点。程序只在同一段内、期刊缩写后能找到卷号和页码或年份等线索时尝试合并。导出 JSON 的 `inputs.typesetting.journalStops` 在发生合并时列出原文句点的位置，按 UTF-16 从 0 起算。屏幕里的行列从 1 起算。缩写不熟悉、缺卷号或遇到日期时仍可能断错，复核两稿时请点回原文。

## 多文件 LaTeX

用 [main.tex](../examples/project/main.tex)、[summary.tex](../examples/project/summary.tex)、[results.tex](../examples/project/results.tex) 和 [plots.tex](../examples/project/plots.tex) 试用。VS Code 先打开所需文件，再激活主文件，运行 **Paper Lens: Review Open LaTeX Project**。浏览器用 **Open LaTeX files…** 一次选择全部文件，须唯一主文件及互不重复的文件名。最多 120 个文件，合并文本最多 200 万字符。浏览器选择的文件合计也受文件大小限制。

只解析显式提供、位于主目录内的字面 `\input{...}` 和 `\include{...}`，不运行 TeX，不自动读硬盘。重复引用、循环或缺少文件时需先核对列表。使用 `\%` 表示百分号。复杂宏、条件编译、补充材料编号和自定义环境可能识别不全。

![多个源文件组合后定位到原文件](images/project.png)

检查原始版本时能看到文件位置，VS Code 用 **Show in editor** 定位。合并稿只供本地复核，不会批量写回或提交给在线连接器。面板编辑后映射可能失效。撤销回原稿或重新打开项目。在源文件里修改后请刷新分析。

## 导入已有的 Grammarly 报告

打开[示例摘要](../examples/abstract.txt)，选择 **Import report**，粘贴[虚构报告](../examples/report.txt)或打开对应文本文件，再点 **Use report**。预期为 34% 和 3 条匹配。点击 Strong、Moderate 或 Weak 过滤，再点一次取消。**Go to passage** 或 **Select text** 跳到原文。格式如下。

```text
Possible AI text detected 34%
3 passages, 1 strong, 1 moderate and 1 weak

Weak | We performed an analysis of 600 trials at each separation.
Moderate | These results highlight the importance of spatial correlations in the design of quantum sensors.
Strong | Our method offers a significant improvement over conventional measurements and paves the way for applications in imaging.
```

每份报告使用一个摘要、最多 1,000 个预览和 500,000 字符，文本文件最多 500,000 字节。只有百分比时无法定位。重复或相互覆盖的摘录可能跳过。Partial match 只定位可见片段。匹配会忽略大小写、空格和标点，务必手工核对正负号。Windows 扩展保留系统 OCR 导入已有报告截图的可选功能，限 12 MB 和 3,600 万像素，需要可用的英文识别组件。图片识别结果需核对。此次 2.0 验收未调用模型式 OCR。

**Open Grammarly** 仅打开网页，在网站主动粘贴或上传才会向网站提供内容。**Check with Grammarly** 是桌面扩展的独立选项，确认后会把面板原文连同注释和公式提交到外部服务。需要单独授权，每个分块至少 30 个空白分隔的词，多段可能消耗多次请求。多段得分按分块长度加权，覆盖率只看返回的片段。登录超时或服务不可用时可取消并改用本地功能。**Paper Lens: Disconnect Grammarly** 清除扩展保存的连接信息。本次没有成功的在线连接实测，不宣称与网站等价。
