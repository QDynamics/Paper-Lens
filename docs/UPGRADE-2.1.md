# Paper Lens 2.1 科研正文检查

在 VS Code 里运行 **Paper Lens: AI Detector**，或用浏览器打开单文件 **Paper Lens.html**。研究页保留原来的窗口高亮。以下功能在本机完成，不向 Grammarly 发送稿件。

1. 只有引言正文、没有章节标题时，先选 **Introduction**。使用 **Physics** 和 5% 档作为起点。自动识别会把无标题文本当普通正文。在多章文稿中，请保留标题。
2. **Reference sensitivity** 在原分不变时比较正文和引言两套参考线。点开窗口看原文。箭头标出会改变提示的窗口。百分比是超过线的可比词数占比。片段太短、证明、截断、图解专用窗口或缺少匹配参照时会跳过。General 和 Raw scores only 不使用物理引言比较。
3. **Introduction** 的单独读数把每个可比窗口在引言原稿中的百分位按词数加权。原始窗口覆盖率仍单独显示。这项实验适用于至少两窗、150 个可比词的引言，使用默认快速模式或本地分类器，首窗须可比。严格超线才提示。两项指标相关，不可当成独立投票。5% 和 1% 是参照档位，实际原稿提示率因样本而异。
4. 在 **Argument & context** 用左右箭头浏览自然段。点击论证线索、共享词和公式回到源文。检查引用后是否交代尚待解决的问题，例子如何支持一般结论，改进与哪条基线比较。关键词相同无法证明推理成立。**Scored text** 展示屏蔽数学环境后的实际英文输入，可能缺少物理对象。请回到原文核对。
5. 使用已安装的本机分类器时，勾选 **Score paragraphs, sentence groups and transitions**。附加评分使用完整段落、按句切分的组和段界两侧各至多两句。少于 30 词、超过 360 词、过长或不合语言要求时不评分。截断时不报告该分数。支持脱机输入文件及分数回读。原始分数随模型和长度变化，不设作者标签。主窗口单独成批。额外输入可能改变其他辅助检查的浮点数值。
6. 通过 **Report** 保存 JSON。新增的 `research.sectionReview` 与 `research.flow` 提供阈值、位置和未评分原因。报告含词级证据及稿件指纹，应按私人材料保存。命令行用 `node scripts/analyze.cjs paper.tex --profile introduction --engine desklib --flow`。省略分类器选项可用快速模式。
7. 对图解请将正文、图注和数据表放在一起，用 Science 页复核量纲、方向和不确定度。脱离原图的摘要只看原始分数。轻度编辑、混写和高度数学化的论文可能漏检。写作来源需要版本记录和作者说明。

## 与已有的 Grammarly 结果对照

本地保存相同版本的源文件、Paper Lens JSON 报告、Grammarly 英文侧栏汇总和可选预览文字。运行 `node scripts/compare-grammarly.cjs source.tex review.json sidebar.txt`。脚本校验源文件与 Paper Lens 的指纹，返回预览相交的窗口，不记录原文。侧栏没有稿件指纹，需人工确认两端选区和版本一致。分母不同，不要把两种百分比相减当作误差。

[2.1 实验报告](../research/v21/REPORT.md) · [基础操作](USAGE.md)
