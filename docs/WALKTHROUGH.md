# 用同一张图检查两版英文稿

**先看结果。** 原稿和修订稿在默认写作检查中都没有高亮。原稿仍有两处能直接用数字判定的矛盾。修订稿解决了这两处，但其中一句关于图 2(b) 的描述仍然缺少数据。下面用一篇虚构的自旋回波研究演示怎样作决定。两稿都用于演示，两者没有独立的作者来源标签。

| | 论文 | 复核时打开 | 本地输出 |
| --- | --- | --- | --- |
| 初稿 | [manuscript.md](../examples/manuscript.md) | [figure.csv](../examples/figure.csv) | [五处待核对](../examples/review-checklist.txt) |
| 修订稿 | [manuscript-revised.md](../examples/manuscript-revised.md) | 同一 CSV 和初稿 | [一处待核对，两处局部支持](../examples/revised-checklist.txt) |

## 先把证据放在手边

1. 在独立 HTML 左上角菜单选择 **Try a paper with a figure**。在 VS Code 中可以打开初稿并运行 **Paper Lens: Check Scientific Evidence**。使用 **Quick scan**、**Physics** 和 **5%**。在 **Figure data** 中选择 **Example → Check data**，也可以导入上表 CSV。
2. 在 **Science → Evidence** 从摘要的 `all four devices` 和正文的 `rises` 跳转到数字。先写下自己会改的英文句子。到 **Logic** 看歧义第一次出现在哪里。
3. 打开修订稿，重新载入同一份图数据。在 **Science → Versions** 载入初稿并选择 **Compare drafts**。核对有哪些数值和条件保留。前后稿对应通过文本匹配估算，拆句、合并和移动都可能改变计数。
4. 到 **Report → Preview text checklist** 对照两份输出。短报告突出尚未解决的项目。要看已匹配的证据或全部窗口，打开相应的工作区或保存 JSON。选中文本单独分析会改变上下文，复现本表时检查全文。

## 四次编辑各自解决什么问题

### 摘要里的分母

原稿第 3 行写 “Across all four devices, the fitted error is below 3 percent.” 第 13 行列出的四个数为 0.8%、1.5%、2.7% 和 3.6%。只有前三个严格小于 3%。采用修订稿的表述可以让读者同时看到成功范围和例外。

> The fitted error was below 3 percent in three of the four devices and reached 3.6 percent in the fourth.

这里的四个器件是模拟对象。作者还须给出拟合误差的定义和获取方法。程序只核对了所列数值与计数。

### 引言里的物理机制

初稿用 “To resolve this ambiguity” 开头。读者还不知道哪两种变化会在测量中产生相同后果。修订稿先说场涨落与读出增益下降都可减小记录的回波，再讲单次回波为何不足。若信号为 `gS`，参考为 `gR`，且两次的增益 `g` 相同、分母非零，则比值为 `S/R`。若两次增益不同，残留的增益比仍会影响结果。固定增益模拟无法验证这种漂移下的表现。

> Dividing the echo by the reference then removes the common gain. The cancellation requires the gain to stay constant between the two shots.

复核 **Reader check** 的候选句。修订稿的引言仍把贡献留作人工检查，摘要的第二句又被列为基线候选。第二句实际在提问。作者可以明确写出其比较方案及对应的证据。程序没有读过示例中提及的前人工作。

### 从图中能读出多强的结论

图 2(a) 的三个采样延迟为 1、2、4 ms，可见度分别为 0.81、0.62、0.43。在这三个点上，方向词应为 `falls`。首尾绝对差为 0.38，相对于 0.81 约降 47%。不要把两种差混写。三个点不能确定两点之间的曲线形状。CSV 的误差列均为 0.02，未注明误差类型、相关性或样本量，不能据此给出显著性结论。

修订稿第 15 行还把图注里的参考计数写进了正文。图注虽称计数不变，CSV 只提供了 **a** 面板的 `echo`。点击第 204 列的 `Fig. 2(b)` 可以回到图注，缺少的 **b** 面板仍然要补实测序列、单位和误差定义。用图注复述图注无法独立验证计数。

### 对原因保留可检验的解释

初稿把随激光功率变化的漂移归因于加热，又说明没有独立测温。修订稿把现象、备选解释和后续实验分开。

> Both heating and optical drift could explain this observation. We did not record the temperature independently.

还需要把功率、温度、增益和信号同步记录，设计能区分两种解释的对照。这里提供的表格只有延迟与可见度，无法验证功率依赖本身。因果提示消失也不能补上缺失的实验。

## 核实检测器实际看到了多少

| 默认快速检查 | 初稿 | 修订稿 |
| --- | ---: | ---: |
| 可比较词数 / 正文词数 | 211 / 263 | 315 / 341 |
| 未评估词数 | 52 | 26 |
| 超过参考线的窗口数 / 可比较窗口数 | 0 / 3 | 0 / 4 |
| 摘要原始分 | 26.398 | 45.072 |
| 独立旧档案窗口的加权排名 | 31.9 | 24.6 |
| 明确冲突 / 待核对逻辑 / 材料不足 / 有局部支持 | 2 / 2 / 1 / 0 | 0 / 0 / 1 / 2 |

摘要分上升，旧档案的全稿汇总下降。两稿的措辞、长度和可测范围都变了。不能把分差归给某一处修改，也不能把分数读成 AI 写作概率。正文中的短窗口有时借用相近长度的参考组。未经判别的词也不能记作人工写作。可用[另一篇虚构稿的实测漏检示例](USAGE.md#用一篇实测漏检稿读懂定位)继续练习，或按[读者测试](READERS.md)独立检验读者能否恢复问题、方法和边界条件。

## 在离线源码目录重放

```powershell
node scripts/analyze.cjs examples/manuscript.md --data examples/figure.csv --text-report
node scripts/analyze.cjs examples/manuscript-revised.md --data examples/figure.csv --prior examples/manuscript.md --text-report
node --test --test-isolation=none test/text-review.test.js
```

去掉 `--text-report` 查看 JSON。两份输出的 `Parsed data SHA-256` 应相同，修订稿的 `Earlier draft SHA-256` 应与初稿的 `Draft SHA-256` 相同。完整源码包里的 `test/text-review.test.js` 逐项检查原文位置、证据状态、输入指纹和两份文本报告。自己的稿件与报告请保存在受控位置，见[隐私说明](PRIVACY.md)。
