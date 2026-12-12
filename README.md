# Thesis Review Logic

**面向中文工科硕士学位论文的证据驱动评审 Skill / Evidence-driven thesis review for graduate researchers.**

[English](README.en.md) · [实施方案](docs/architecture.md) · [规则库](skills/thesis-review/references/rules.json) · [使用指南](docs/usage.md) · [来源与许可](docs/provenance.md)

本项目将学位论文视为由研究问题、方法、实验、论证和科研证据组成的整体，而非单纯的文字润色任务。提供 16 个专项模块、64 条初始检查规则、9 类评审角色、版本锁定、结构化问题台账和修改后复审协议。

> v0.1.0（公开初版）：可运行的检查与报告脚手架 + Agent Skill。AI 语义评审由用户选用的 Agent 执行；Python CLI 不调用模型、不自动评分、不修改论文。规则尚未完成真实论文留出集的独立评测，不能替代学校盲审、导师指导或学术诚信检测。

[离线评测与复跑方法](evals/QUALITY.md)覆盖双答卷合法比较，使用合成样例。

## 同一规则的正反例一起看

运行原有的 `scripts/benchmark.py` 评分流程，查看每次运行的 `rules` 和 `metrics.paired_accuracy`。只有同一规则的缺陷样本都报对行号、对照样本都明确通过，该规则才计入 `paired_pass`。缺一侧的规则不进入 `paired_total`。定位错行和暂缓判断都能从 `failed` 回查。合成题成绩仅用于诊断。

## Quick start

需要 Python 3.10+。仅使用标准库；不需要 API Key。不需要安装第三方框架。

```bash
git clone https://github.com/wind127/thesis-review-logic.git
cd thesis-review-logic
python -m unittest discover -s tests -v
python scripts/review.py prepare --project . --config config/project.example.json --out review-runs/demo
```

将示例配置复制到论文工程的私有目录，按真实文件修改 `inputs`；建议将 PDF、LaTeX 源稿、图表、实验日志、数据划分、实现代码、引用原文及学校规范作为只读输入。`--project` 是论文工程根目录，`--config` 是 JSON 文件路径，`--out` 指向新的本地评审目录。目录不会自动上传或提交。

在 Codex / 支持 Agent Skills 的工具中打开本仓库，读取 `AGENTS.md` 与 `skills/thesis-review/SKILL.md`，或者按工具支持的方式安装整个 `skills/thesis-review/`。向 Agent 发出：

> 使用 thesis-review Skill，对指定论文版本进行全面评审。先生成冻结输入清单，再按 16 个模块逐项审查，保留证据和阻断项，仅输出审查意见，不改写论文。完成后运行 validate 和 report。

Agent 将核验结果写入生成目录中的 `review.json`，再执行：

```bash
python scripts/review.py validate --run review-runs/demo --project .
python scripts/review.py report --run review-runs/demo --project .
```

报告包含覆盖度、问题分级、门禁状态、结构化问题 CSV 和报告 Markdown。空白模板只能得出未审/阻断状态，不能伪装成通过。

## 功能与边界

| 模块 | 内容 |
|---|---|
| R01–R04 | 结构、研究主线、创新、完整性 |
| R05–R10 | 方法、数学、实验、结果、实现、系统 |
| R11–R14 | 写作逻辑、语体、图表、文献与诚信 |
| R15–R16 | 全文一致性、模拟盲审、独立复审 |

- **只读评审**：论文源稿、数据和参考资料不被自动修改。先核查证据，再提出最小修改建议。
- **真实证据**：区分定位、支持程度、问题严重性、核验状态、独立人工确认。机器格式通过不等于科研结论正确。
- **可选写作逻辑适配**：本地提供写作逻辑 V2.0 压缩包即可提取功能/关系注册表元数据和源规则指纹；不重新分发私人语料，也不把历史样本当作已验收金标准。
- **多角色协议**：支持 Agent 的独立上下文/子任务；若运行环境不支持，不宣称真正并行或独立多模型评审。

## 如何比较两种评审方式

运行 `python -X utf8 scripts/benchmark.py prepare --out review-runs/packet-01`，生成不含答案的 24 个合成片段及空白答卷。将同一批题分别交给直接评审和带规则评审，再用 `score` 比较检出、误报、漏报和证据位置。[操作说明和指标口径](docs/benchmark.md)

这是 12 条规则的程序回归样例，不是完整规则库的独立留出评测。工具不调用模型，不判定论文能否通过送审。

## 仓库结构

```
AGENTS.md
skills/thesis-review/   # 入口、规则、角色、执行契约
config/                # 公开示例配置
scripts/review.py       # 版本冻结、LaTeX 候选索引、校验、报告、V2 适配
scripts/benchmark.py    # 合成题包生成、单次评分、双方案比较
schemas/               # 评审数据格式
examples/synthetic/    # 人工构造的非真实研究样例
examples/benchmark/    # 对照片段和独立答案；不要将整个目录交给评审端
tests/                 # 机器结构与回归测试
docs/                  # 设计、来源、使用、评测计划
```

## Privacy & license

请勿提交未发表论文、真实数据、评审结果、API Key、参考论文原文或本地写作逻辑压缩包。模型调用由使用者的 Agent 执行，使用前应确认学校规定及服务的数据处理政策。仅本项目原创实现和文档采用 MIT 许可；第三方资料的权利不因本项目而改变。详见 [SECURITY.md](SECURITY.md) 与 [provenance](docs/provenance.md)。
