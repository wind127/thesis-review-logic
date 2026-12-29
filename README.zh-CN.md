# Thesis Review Logic · 论文评审证据核查

[English](README.md) · **简体中文** · [一键部署](#quick-start) · [查看规则库](skills/thesis-review/references/rules.json) · [使用指南](docs/usage.md) · [实施方案](docs/architecture.md) · [来源与许可](docs/provenance.md)

**报告格式校验通过，64 项检查里，有几项真正审完了？**

研究生和评阅人可用这套论文评审工具在本地固定稿件版本，再用 Agent Skill 逐条审查原文证据，记录复查步骤，分清哪些还没审、哪些缺材料。

[![初始覆盖报告。合成稿共 64 项检查，38 项等待评审，26 项因缺少材料受阻，尚无学术结论。](docs/images/coverage.svg)](config/project.example.json)

**38 项待审，26 项缺材料，审完的有 0 项。** [用内置示例复现这组统计](#可选练习)。[合成示例](examples/synthetic/)只交了 LaTeX 稿，缺实验记录、文献和学校规范。图中每格是一条规则。格式校验只能说明记录结构合规。

<a id="quick-start"></a>

## 快速开始

**一键部署 Prompt**　发给能在本机执行命令的 AI 助手。

```text
请按 https://github.com/wind127/thesis-review-logic 新建私有评审工作区，不读取个人论文，核验 CLI、技能和 project.json，返回工具库与工作区路径。
```

**手动部署**只需 Git 和 Python 3.10+ 标准库，无需密钥或论文。在本机新建私有目录操作，如有重名请换路径，保留已有配置。

```bash
git clone https://github.com/wind127/thesis-review-logic.git
cd thesis-review-logic
python scripts/review.py --help
python -c "import json, shutil
from pathlib import Path
dest = Path('../my-review')
config = json.loads(Path('config/project.example.json').read_text(encoding='utf-8'))
config['title'] = 'My thesis'
config['inputs']['manuscript'] = ['draft.pdf']
dest.mkdir()
shutil.copytree('skills/thesis-review', dest / '.agents/skills/thesis-review')
with (dest / 'project.json').open('x', encoding='utf-8') as out:
    json.dump(config, out, indent=2)"
```

**验证结果。** 帮助中应有 `prepare`、`validate` 和 `report`。[配置模板](config/project.example.json)的私有副本 `../my-review/project.json` 应指向 `draft.pdf`。在工具库根目录检查 `../my-review/.agents/skills/thesis-review/` 下的 `SKILL.md` 和 `references/rules.json`。用助手打开新工作区 `../my-review`，如未识别技能，直接指定该 `SKILL.md`。返回工具库和工作区路径，部署时不查找、读取或上传个人论文。

## 评审自己的论文

1. 将获准评审的稿件放在 `my-review/draft.pdf`，或把配置中的文件名换成真实的相对路径。需要时再逐项指定日志、图表、代码或学校规范。只使用已明确授权的文件。
2. 在工具库根目录运行以下命令，生成本轮材料清单和空白记录。

```bash
python scripts/review.py prepare --project ../my-review --config ../my-review/project.json --out ../my-review/run01
```

3. 把工具库的实际路径告知获准处理材料的助手，请它先读 [AGENTS.md](AGENTS.md) 和 [SKILL.md](skills/thesis-review/SKILL.md)，再执行下方指令。

> 用 $thesis-review 核对 run01 的输入清单，再按 16 个模块逐项审查，填写 run01/review.json。每条判断标出原文位置和证据，缺少材料时写清还要补什么。不改论文。

4. 在工具库根目录验证本轮记录、生成报告。

```bash
python scripts/review.py validate --project ../my-review --run ../my-review/run01
python scripts/review.py report --project ../my-review --run ../my-review/run01
```

打开 `run01/report.md`、`issues.csv` 和 `coverage.json` 核查意见。校验成功只说明记录符合要求。源稿变化后请另建新一轮，详见[使用指南](docs/usage.md)。

### 可选练习

没有稿件时，可在工具库根目录单独生成上图的合成报告。每次选择新输出目录。

```bash
python scripts/review.py prepare --project . --config config/project.example.json --out review-runs/demo
python scripts/review.py validate --run review-runs/demo --project .
python scripts/review.py report --run review-runs/demo --project .
python scripts/review.py report --run review-runs/demo --project . --lang en
```

同一份已校验记录可生成[中文报告](examples/synthetic/report.md)和[英文报告](examples/synthetic/report.en.md)。默认输出 `report.md`，添加 `--lang en` 会另存为 `report.en.md`。两版共用规则编号、状态码、CSV 和覆盖统计，评审意见与证据引文保留原文。

打开 `review-runs/demo/`，用这三份文件核对结果。

| 文件 | 先看哪里 |
|---|---|
| `coverage.json` | `PENDING` 为 38、`BLOCKED` 为 26，`academic_acceptance` 仍为 `NOT_DETERMINED`。 |
| `report.md` | 哪些检查还需要评阅人，哪些缺少材料。 |
| `inventory.json` | 搜索 `sec:missing`，回到[示例源码](examples/synthetic/thesis.tex)第 4 行核对。索引只提供线索。 |

CLI 不改论文，也不自动评分。

**v0.1.0 公开初版**提供 16 个模块、64 条规则和 9 类评审角色。Agent 负责语义审查，重要结论须由人核实。尚未用真实论文留出集做独立评测，不能替代学校盲审、导师指导或学术诚信检测。

## 功能与边界

| 模块 | 内容 |
|---|---|
| R01–R04 | 结构、研究主线、创新、完整性 |
| R05–R10 | 方法、数学、实验、结果、实现、系统 |
| R11–R14 | 写作逻辑、语体、图表、文献与诚信 |
| R15–R16 | 全文一致性、模拟盲审、独立复审 |

- **只读评审**　论文源稿、数据和参考资料不被自动修改。先核查证据，再提出最小修改建议。
- **证据记录**　区分定位、支持程度、问题严重性、核验状态、独立人工确认。机器格式通过不等于科研结论正确。
- **写作逻辑适配**　本地提供写作逻辑 V2.0 压缩包即可提取功能/关系注册表元数据和源规则指纹。不重新分发私人语料，也不把历史样本当作已验收金标准。
- **多角色协议**　支持 Agent 的独立上下文/子任务。若运行环境不支持，不宣称真正并行或独立多模型评审。

## 如何比较两种评审方式

运行 `python -X utf8 scripts/benchmark.py prepare --out review-runs/packet-01`，生成不含答案的 24 个合成片段及空白答卷。将同一批题分别交给直接评审和带规则评审，再用 `score` 比较检出、误报、漏报和证据位置。[操作说明和指标口径](docs/benchmark.md)

评分后查看每次运行的 `rules` 和 `metrics.paired_accuracy`。只有同一规则的缺陷样本都报对行号、对照样本都明确通过，该规则才计入 `paired_pass`。缺一侧的规则不进入 `paired_total`。定位错行和暂缓判断都能从 `failed` 回查。合成题成绩仅用于诊断。

[评分器的离线评测](evals/QUALITY.md)只覆盖 12 条规则的合成回归样例。可用 `python -m unittest discover -s tests -v` 运行本地测试。

## 仓库结构

```
AGENTS.md
skills/thesis-review/   # 入口、规则、角色、执行契约
config/                # 公开示例配置
scripts/review.py       # 版本冻结、LaTeX 候选索引、校验、报告、V2 适配
scripts/benchmark.py    # 合成题包生成、单次评分、双方案比较
schemas/               # 评审数据格式
examples/synthetic/    # 人工构造的非真实研究样例
examples/benchmark/    # 对照片段和独立答案。不要将整个目录交给评审端
tests/                 # 机器结构与回归测试
docs/                  # 设计、来源、使用、评测计划
```

<a id="privacy--license"></a>

## 隐私与许可

请勿提交未发表论文、真实数据、评审结果、API Key、参考论文原文或本地写作逻辑压缩包。模型调用由使用者的 Agent 执行，使用前应确认学校规定及服务的数据处理政策。仅本项目原创实现和文档采用 MIT 许可。第三方资料的权利不因本项目而改变。详见 [SECURITY.md](SECURITY.md) 与 [provenance](docs/provenance.md)。

---

[![本地优先](https://img.shields.io/badge/privacy-local--first-007f72?style=flat-square)](#隐私与许可) [![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3265bc?style=flat-square)](#quick-start) [![Release v0.1.0](https://img.shields.io/badge/release-v0.1.0-2b7a4b?style=flat-square)](https://github.com/wind127/thesis-review-logic/releases/tag/v0.1.0) [![MIT](https://img.shields.io/badge/license-MIT-536579?style=flat-square)](LICENSE) [![CI](https://github.com/wind127/thesis-review-logic/actions/workflows/ci.yml/badge.svg)](https://github.com/wind127/thesis-review-logic/actions/workflows/ci.yml)
