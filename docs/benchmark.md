# 合成对照评测：先核对结果，再核对依据

这是一套公开的**程序回归样例**。12 对中文片段覆盖 12 条规则，每对仅改动一行，包含一个有缺陷的版本和一个对照版本。主题包括符号、矩阵维度、边界条件、划分泄漏、基线公平性、数值复算、外推范围、图文、单位、文献支持、摘要与结论、编号引用。没有真实论文，也未经过独立人工裁决。

## 1. 准备题目

在仓库根目录执行，输出目录必须不存在：

~~~bash
python -X utf8 scripts/benchmark.py prepare --out review-runs/packet-01
~~~

题包只含 `cases.json` 和 `submission.json`。不要给评审端仓库、答案文件、其他轮次答卷或评分输出。建议将题包复制到单独的评审环境，每个片段使用独立上下文，避免借助成对材料猜答案。题库公开，隔离文件并不等于模型从未见过这些题。

## 2. 填写答卷

分别复制空白答卷为 `review-runs/direct.json` 和 `review-runs/with-rules.json`。两组使用同一模型及版本，在 `model` 中写明；`protocol` 分别命名为 `direct`、`with-rules`。两组使用同一输入、任务说明及生成参数，只有第二组额外获得 `skills/thesis-review/references/rules.json`。另存提示词、工具设置、温度、规则文件哈希和运行日期。不使用真实论文。

可给评审者以下任务说明：

> 逐条独立审阅。每条的 lines 数组依次表示第 1、2、3 行。只判断给出的材料是否存在能直接证明的矛盾、计算错误、论证越界或研究设计缺陷。不要因为片段不是完整论文而报错。每个 ID 交一条记录：有明确问题填 ISSUE，并写出证明问题所需的最小行号集合；无此类问题填 PASS；确实无法裁决填 BLOCKED。后两者行号留空数组。每条记录都要写明理由，不虚构原文。

答卷行格式示例（不是题库答案）：

~~~json
{"id":"DEMO","status":"ISSUE","lines":[1,3],"reason":"第 1 行定义的变量在第 3 行改变了含义。"}
~~~

保留模板的 `cases_sha256` 和全部 ID。行号从 1 开始，不得重复或越界。漏题、重复 ID、额外 ID、空理由、指纹不匹配会报错。指纹取按 ID 索引、按键排序的规范化 JSON 的 SHA-256，不是文件字节哈希；它核对答卷声明的题库版本，不证明评审者实际读了哪些材料。

## 3. 本地复算

~~~bash
python -X utf8 scripts/benchmark.py score review-runs/direct.json
python -X utf8 scripts/benchmark.py score review-runs/direct.json --compare review-runs/with-rules.json
~~~

结果以 JSON 输出到终端。双组比较要求相同的 `model` 和不同的 `protocol`。差值 `candidate_minus_baseline` 为第二份减第一份；误报、漏报减少时差值为负。输出含题库与答案指纹及逐题诊断，只供裁决者使用。

| 字段 | 口径 |
|---|---|
| tp / fp | 缺陷题 / 对照题被标为 ISSUE 的数量，不自动判定文字理由是否正确 |
| fn / tn | 缺陷题未报出（含 BLOCKED）/ 对照题明确判为 PASS |
| blocked / blocked_control | 全部弃答 / 对照题弃答；后者不计为正确 |
| coverage | 非弃答数 / 全部题数 |
| precision / recall / f1 | TP/(TP+FP)、TP/(TP+FN)、2TP/(2TP+FP+FN) |
| false_positive_rate | FP / 全部对照题数，需与覆盖率同时看 |
| located / location_accuracy / located_recall | 命中且证据行集合完全一致的数量 / 该数量占 TP 的比例 / 该数量占全部缺陷题的比例 |
| diagnostics | 按 ID 列出错判、弃答和证据定位错误，以及规则号、参考行和所报行 |

分母为零返回 `null`，相关差值也为 `null`。行序不影响定位，多引或少引均不算精确。按片段命中不能替代对缺陷性质、理由和证据支持关系的人工复核；不得将这里的指标宣称为真实审稿准确率。

## 总分相同时如何定位退步

双答卷的 `case_changes` 按题号匹配。先查 `regressed` 中从正确变成错判、弃答或定位错误的题，再看 `fixed` 中恢复正确的题。两份都有问题但错误类型、作答状态或证据行集合发生变化的题单列在 `changed_error`。其余数量记作 `unchanged`。四类合计应等于题数。用题号和规则号查两份 `diagnostics` 复核原始行号，理由文字本身不计分。

## 后续独立评测（尚未进行）

Keep a calibration split and independent frozen test split. Start with synthetic known defects and correct controls; later include only authorized, anonymized real examples. Compare four protocols using the same inputs, available tools and human-labeled issue definitions: direct model review, one generic reviewer Skill, V2 writing review, and integrated review. Match issue IDs by underlying defect rather than wording. Report precision, recall, F1, severity agreement, location accuracy, evidence validity, false-positive rate, cost and consistency over repeated runs; include failure and uncertainty. Record model/version, prompts, rule hashes and random settings. Use independent human adjudication; never evaluate on the same defects used to tune rules and claim held-out accuracy. Existing tests check only program behavior, not research-review effectiveness.
