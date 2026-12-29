# Thesis Review Logic

**English** · [简体中文](README.zh-CN.md) · [Set up your workspace](#set-up-your-workspace) · [Review rules](skills/thesis-review/references/rules.json) · [Usage](docs/usage.md) · [Architecture](docs/architecture.md) · [Provenance](docs/provenance.md)

**64 checks. A valid report. Zero academic findings confirmed.**

Graduate students and reviewers can use this thesis review tool to freeze a draft with the local Python CLI, then use the Agent Skill to link findings to evidence and flag checks that still need work.

[![The synthetic example starts with 38 checks pending and 26 blocked by missing inputs. None has passed.](docs/images/coverage-en.svg)](examples/synthetic/)

**38 pending · 26 blocked.** The [synthetic submission](config/project.example.json) includes a LaTeX draft but lacks experiment logs, prior work and institutional rules. Validation checks the record structure. [Reproduce the counts](#reproduce-this-report).

<a id="set-up-your-workspace"></a>

## Quick start

Paste this setup prompt into a coding assistant with local terminal access.

```text
Set up a new private workspace from https://github.com/wind127/thesis-review-logic without reading any personal manuscripts, verify the CLI, skill and project.json, then return the repository and workspace paths.
```

**Manual setup** requires Git and Python 3.10+ with the standard library. Use a fresh private directory and preserve any existing folders and settings. No API key or manuscript is needed.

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

**Check the result.** CLI help lists `prepare`, `validate` and `report`. The [configuration](config/project.example.json) now has a private copy at `../my-review/project.json` pointing to `draft.pdf`. From the repository root, check for `SKILL.md` and `references/rules.json` under `../my-review/.agents/skills/thesis-review/`. Open the new `../my-review` workspace in your agent or point it to that `SKILL.md`. Report both directory paths without searching for, reading or uploading manuscripts during setup.

## Review a draft

1. Place an authorized draft at `my-review/draft.pdf` (or update the relative path in `project.json`), explicitly listing any logs, figures, code or university guidelines.
2. Freeze the input inventory and create a blank review record from the tool repository:

```bash
python scripts/review.py prepare --project ../my-review --config ../my-review/project.json --out ../my-review/run01
```

3. Give an authorized agent the tool repository path. Ask it to read [AGENTS.md](AGENTS.md) and [SKILL.md](skills/thesis-review/SKILL.md), inspect the frozen sources and complete `run01/review.json` without editing the manuscript.
4. Validate and generate the report from the tool repository:

```bash
python scripts/review.py validate --project ../my-review --run ../my-review/run01
python scripts/review.py report --project ../my-review --run ../my-review/run01
```

Inspect `report.md`, `issues.csv` and `coverage.json` inside `run01` before accepting any finding. Start a fresh run whenever sources change. See the [usage guide](docs/usage.md).

## Reproduce this report

From the repository root, use a fresh output directory to reproduce **38 pending and 26 blocked checks**. The commands below read only the supplied example.

```bash
python scripts/review.py prepare --project . --config config/project.example.json --out review-runs/demo
python scripts/review.py validate --run review-runs/demo --project .
python scripts/review.py report --run review-runs/demo --project .
python scripts/review.py report --run review-runs/demo --project . --lang en
```

The same validated run produces [Chinese](examples/synthetic/report.md) and [English](examples/synthetic/report.en.md) reports. The default writes `report.md`. Add `--lang en` to write `report.en.md` alongside it. Both use the same rule IDs, status codes, CSV and coverage data. Reviewer notes and quoted evidence stay in their original language.

| File in `review-runs/demo/` | What to inspect first |
| --- | --- |
| `coverage.json` | `PENDING` is 38, `BLOCKED` is 26, and `academic_acceptance` stays `NOT_DETERMINED` |
| `report.md` | Which checks still need review and which inputs are missing |
| `inventory.json` | Search for `sec:missing` and trace it to line 4 of the [synthetic source](examples/synthetic/thesis.tex) |

## Coverage and boundaries

Version 0.1.0 includes **16 modules, 64 checks and 9 reviewer roles**, targeting graduate STEM theses (especially Chinese engineering theses).

| Modules | Scope |
| --- | --- |
| `R01–R04` | Structure, research thread, novelty, completeness |
| `R05–R10` | Methodology, math, experiments, results, implementation, system |
| `R11–R14` | Writing logic, academic tone, figures/tables, references & integrity |
| `R15–R16` | Cross-chapter consistency, mock blind review, independent re-review |

- **Read-only review** — the CLI never edits the manuscript or calls a model; findings require evidence before minimal revision proposals.
- **Explicit evidence states** — distinguishes location, support level, severity, verification state and human sign-off. Passing schema validation does not imply scientific correctness.
- **Local writing-logic adapter** — can inventory writing-logic V2.0 metadata locally without redistributing private corpora.
- **Honest limits** — rules have not yet undergone independent evaluation on held-out real theses and cannot replace advisor review, blind peer review or academic integrity checks.

## Test the workflow

Run `python -m unittest discover -s tests -v` for local unit and regression tests. For an offline diagnostic comparing direct vs. rule-guided review, run `python scripts/benchmark.py prepare --out review-runs/packet-01` (24 synthetic snippets + blank answer sheet). See the [benchmark scoring guide](docs/benchmark.md) and [offline scorer evaluation](evals/QUALITY.md).

## Repository layout

```text
AGENTS.md
skills/thesis-review/   # Skill entry point, rules, roles and execution contract
config/                 # Public example configuration
scripts/review.py       # Version freeze, LaTeX candidate index, validate, report, V2 adapter
scripts/benchmark.py    # Synthetic benchmark packet generator, scorer and paired comparator
schemas/                # JSON schemas for review records
examples/synthetic/     # Constructed non-real sample thesis
examples/benchmark/     # Control snippets and separate answer key
tests/                  # Structural and regression tests
docs/                   # Design, provenance, usage and evaluation plan
```

## Privacy and license

Never commit unpublished manuscripts, real data, review results, API keys or private corpora. Model calls happen through your chosen agent—verify institutional rules and provider data policies first. Original code and documentation are under the [MIT license](LICENSE); see [SECURITY.md](SECURITY.md) and [provenance](docs/provenance.md).

---

[![Local-first](https://img.shields.io/badge/privacy-local--first-007f72?style=flat-square)](#privacy-and-license) [![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3265bc?style=flat-square)](#set-up-your-workspace) [![Release v0.1.0](https://img.shields.io/badge/release-v0.1.0-2b7a4b?style=flat-square)](https://github.com/wind127/thesis-review-logic/releases/tag/v0.1.0) [![MIT](https://img.shields.io/badge/license-MIT-536579?style=flat-square)](LICENSE) [![CI](https://github.com/wind127/thesis-review-logic/actions/workflows/ci.yml/badge.svg)](https://github.com/wind127/thesis-review-logic/actions/workflows/ci.yml)
