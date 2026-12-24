# 摘要和正文的两个数字指向同一观察吗

确认读数属于同一器件、样品、方法、处理组和统计量需要上下文。仅复核原有的摘要数值冲突候选。若有其他读数、不同标识、未匹配条件或缺少同一观察的线索，保留比较与证据，状态转为材料不足。

## 采样和标注

通过 [Europe PMC](https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=TITLE%3Aqubit&format=json) 的[固定检索](observations/search.json)取得 2012 年初至 2022 年 10 月的光学、器件、发光与电子研究。依 [PMC 公开服务](https://pmc.ncbi.nlm.nih.gov/tools/cloud/)核对第一版公开 JATS、CC BY、撤稿状态和正文可读性。按 PMC 编号和 DOI 排除之前各组。每个检索按固定散列取至多 850 篇。

[来源表](observations/index.csv)共 3,187 篇，主题不符 181、许可不符 21、撤稿 6，可用 2,979 篇。只评两侧均能定位的 6,205 个数值对，尚未回答有多少主张根本没有正确找到正文。

| 原有判断 | 可用数值对 | 计划上限 | 不重复论文 |
|---|---|---|---|
| 冲突候选 | 40 | 65 | 39 |
| 数值支持 | 259 | 90 | 90 |
| 材料不足 | 5906 | 35 | 35 |

按照表中顺序抽样，每篇至多一对。由唯一开发主会话在[方法封存](observations/method.json)后、候选计分前，只看每题中的两个句子和标出的读数，[记录判断及理由](observations/labels.json)并[封存](observations/seal.json)。两句在每题中仍按摘要、正文展示，打乱的是题序。出现样品、处理、量纲、精度、计数方式或区间不清时保留判断。对照标签只覆盖所选读数，不能核实论文事实。没有独立专家参与。

## 保留组

| 判定 | 与开发者同判 | 提醒 | 未确认提醒 | 确认比例 | 真实冲突召回 | 模拟命中 |
|---|---|---|---|---|---|---|
| 原判定 | 103/164 | 39 | 39 | 0/39 | 无分母 | 31/57 |
| 观察对象复核 | 126/164 | 16 | 16 | 0/16 | 无分母 | 27/57 |
| 全部冲突改为不足 | 142/164 | 0 | 0 | 无分母 | 无分母 | 0/57 |

三分类同判率提高 14.0 个百分点，按旧判断分层、每篇一题的 10,000 次配对重抽样区间为 10.4 至 17.7。改对 23，改错 0，不变 141。题目刻意过采原报警，这个比例不能用来推算整库表现。没有可确认的真实冲突，全部撤回在原文的同判率最高，却会漏掉全部模拟改数。

| 人工标签 | 原判冲突 | 原判支持 | 原判不足 | 复核冲突 | 复核支持 | 复核不足 |
|---|---|---|---|---|---|---|
| 冲突 | 0 | 0 | 0 | 0 | 0 | 0 |
| 支持 | 0 | 80 | 12 | 0 | 80 | 12 |
| 不足 | 39 | 10 | 23 | 16 | 10 | 46 |

## 模拟改数

两侧均判支持且读数形式完全一致时，仅允许单个正数，排除可辨认的约数、界限和范围。替换摘要中第一个非零数字，原为 1 则改为 2，其余减 1。重新跑全文配对，找到同一正文原句、同一个数且触发冲突才得分。没有修改原始资料。

排除项为未共同支持 84、写法不同 4、含限定词 17、形式不符 2。57/57 个模拟样本仍指向原位置。保住原来认出的 27/31。原文与模拟两组检查到 0 个新链接超出原句范围。

## 逐例核对

题号对应[抽样位置](observations/sample.json)，以 UTF-16 计数。[全部输出](observations/results.json)与[统计表](observations/analysis.json)可追溯到同一组文章。下面包括所有仍报冲突的原文、全部被撤回的原文，以及复核丢失的模拟例。

| 题号 | 论文 | 结果 | 规则或标注理由 |
|---|---|---|---|
| 1 | [PMC8626690](https://pmc.ncbi.nlm.nih.gov/articles/PMC8626690/) | 仍提示 | The frequency may be rounded, but precision and the particular transmitter are unresolved. |
| 2 | [PMC8911846](https://pmc.ncbi.nlm.nih.gov/articles/PMC8911846/) | 改为不足 | alternative |
| 3 | [PMC3571820](https://pmc.ncbi.nlm.nih.gov/articles/PMC3571820/) | 仍提示 | A strict upper bound does not follow from an example as short as one second. |
| 5 | [PMC4438725](https://pmc.ncbi.nlm.nih.gov/articles/PMC4438725/) | 仍提示 | The previous low rendering devices and the newly fabricated device differ. |
| 6 | [PMC6099943](https://pmc.ncbi.nlm.nih.gov/articles/PMC6099943/) | 改为不足 | scale |
| 8 | [PMC6713780](https://pmc.ncbi.nlm.nih.gov/articles/PMC6713780/) | 仍提示 | The simulated absolute efficiency and the incremental gain are different quantities. |
| 22 | [PMC9130898](https://pmc.ncbi.nlm.nih.gov/articles/PMC9130898/) | 改为不足 | variant |
| 26 | [PMC8465624](https://pmc.ncbi.nlm.nih.gov/articles/PMC8465624/) | 仍提示 | A band gap at this setting does not substantiate the optimum film quality. |
| 30 | [PMC4462046](https://pmc.ncbi.nlm.nih.gov/articles/PMC4462046/) | 改为不足 | limit |
| 41 | [PMC8968074](https://pmc.ncbi.nlm.nih.gov/articles/PMC8968074/) | 改为不足 | alternative |
| 50 | [PMC9046385](https://pmc.ncbi.nlm.nih.gov/articles/PMC9046385/) | 改为不足 | alternative |
| 52 | [PMC4962309](https://pmc.ncbi.nlm.nih.gov/articles/PMC4962309/) | 仍提示 | The body does not tie the slope to the specified switching regime or power. |
| 59 | [PMC7862605](https://pmc.ncbi.nlm.nih.gov/articles/PMC7862605/) | 仍提示 | The second device belongs to a cited earlier study. |
| 64 | [PMC9412363](https://pmc.ncbi.nlm.nih.gov/articles/PMC9412363/) | 改为不足 | alternative |
| 67 | [PMC8540493](https://pmc.ncbi.nlm.nih.gov/articles/PMC8540493/) | 仍提示 | The sinusoidal test may not be the acoustic signal or the same setup. No upper instrument limit is stated. |
| 71 | [PMC7215694](https://pmc.ncbi.nlm.nih.gov/articles/PMC7215694/) | 改为不足 | companion |
| 72 | [PMC7153255](https://pmc.ncbi.nlm.nih.gov/articles/PMC7153255/) | 仍提示 | Device treatment and resistance at the second power maximum are unspecified. |
| 75 | [PMC9460871](https://pmc.ncbi.nlm.nih.gov/articles/PMC9460871/) | 改为不足 | list |
| 78 | [PMC5529533](https://pmc.ncbi.nlm.nih.gov/articles/PMC5529533/) | 仍提示 | The second selection is part of a broken mathematical expression. |
| 81 | [PMC7558611](https://pmc.ncbi.nlm.nih.gov/articles/PMC7558611/) | 仍提示 | Overall conversion and the storage step have different energy references. |
| 87 | [PMC7866397](https://pmc.ncbi.nlm.nih.gov/articles/PMC7866397/) | 仍提示 | The improved average and the P25 champion are not unambiguously the same device. |
| 90 | [PMC8080588](https://pmc.ncbi.nlm.nih.gov/articles/PMC8080588/) | 改为不足 | variant |
| 91 | [PMC4636353](https://pmc.ncbi.nlm.nih.gov/articles/PMC4636353/) | 改为不足 | alternative |
| 92 | [PMC8037124](https://pmc.ncbi.nlm.nih.gov/articles/PMC8037124/) | 改为不足 | limit |
| 95 | [PMC5011740](https://pmc.ncbi.nlm.nih.gov/articles/PMC5011740/) | 仍提示 | The bulk critical field could be rounded. No precision convention is supplied. |
| 96 | [PMC5282576](https://pmc.ncbi.nlm.nih.gov/articles/PMC5282576/) | 改为不足 | variant |
| 103 | [PMC9218751](https://pmc.ncbi.nlm.nih.gov/articles/PMC9218751/) | 模拟漏检 | list |
| 109 | [PMC6746697](https://pmc.ncbi.nlm.nih.gov/articles/PMC6746697/) | 改为不足 | limit |
| 114 | [PMC6797623](https://pmc.ncbi.nlm.nih.gov/articles/PMC6797623/) | 改为不足 | list |
| 118 | [PMC8568940](https://pmc.ncbi.nlm.nih.gov/articles/PMC8568940/) | 改为不足 | list |
| 122 | [PMC7816699](https://pmc.ncbi.nlm.nih.gov/articles/PMC7816699/) | 模拟漏检 | companion |
| 125 | [PMC4585726](https://pmc.ncbi.nlm.nih.gov/articles/PMC4585726/) | 改为不足 | variant |
| 134 | [PMC6418947](https://pmc.ncbi.nlm.nih.gov/articles/PMC6418947/) | 仍提示 | Terminal voltage and an orbital energy differ in meaning and dimensions. |
| 135 | [PMC6438644](https://pmc.ncbi.nlm.nih.gov/articles/PMC6438644/) | 改为不足 | variant |
| 138 | [PMC6023803](https://pmc.ncbi.nlm.nih.gov/articles/PMC6023803/) | 模拟漏检 | variant |
| 144 | [PMC7234985](https://pmc.ncbi.nlm.nih.gov/articles/PMC7234985/) | 改为不足 | limit |
| 147 | [PMC5430671](https://pmc.ncbi.nlm.nih.gov/articles/PMC5430671/) | 改为不足 | limit |
| 151 | [PMC5764991](https://pmc.ncbi.nlm.nih.gov/articles/PMC5764991/) | 仍提示 | The second observation reports other groups and different devices. |
| 153 | [PMC8624502](https://pmc.ncbi.nlm.nih.gov/articles/PMC8624502/) | 仍提示 | The second sentence does not identify the combined laser treatment. |
| 154 | [PMC7697476](https://pmc.ncbi.nlm.nih.gov/articles/PMC7697476/) | 模拟漏检 | variant |
| 156 | [PMC9227360](https://pmc.ncbi.nlm.nih.gov/articles/PMC9227360/) | 改为不足 | scale |
| 159 | [PMC7055579](https://pmc.ncbi.nlm.nih.gov/articles/PMC7055579/) | 改为不足 | relation |
| 162 | [PMC4989161](https://pmc.ncbi.nlm.nih.gov/articles/PMC4989161/) | 改为不足 | variant |

第 122 题两边所选保留率一致，另有未选的起始效率不同。核实一个读数不意味着整句通过。第 60 和 119 题还说明数字与单位解析容易把轨道或器件名称误当作量值。

## 开发集与准入

| 旧组 | 原冲突 | 原误报 | 复核后误报 | 原改数命中 | 复核后改数命中 |
|---|---|---|---|---|---|
| measurement | 10 | 9 | 1 | 7/14 | 7/14 |
| conditions | 22 | 22 | 1 | 15/30 | 15/30 |

旧组已用于开发，不并入保留组。13 个构造冲突均保留。按[预设条件](PROTOCOL.md)，新增核对通过准入。真实冲突召回仍未知，产品没有自动纠正或改写，只提示需要复查的观察对象。

本地复查依次运行 `python -B research/v2/observation_eval.py --check` 和 `python -B research/v2/observation_tables.py --check`。公开原文复查见[重建指令](REPRODUCE.md)。
