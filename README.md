# Thesis Review Logic

**English** · [简体中文](README.zh-CN.md) · [Set up your workspace](#set-up-your-workspace) · [Review rules](skills/thesis-review/references/rules.json) · [Usage](docs/usage.md) · [Architecture](docs/architecture.md) · [Provenance](docs/provenance.md)

**The report passed validation. Why are 38 checks still pending and 26 blocked?**

[![Local-first](https://img.shields.io/badge/privacy-local--first-007f72?style=flat-square)](#privacy-and-license) [![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3265bc?style=flat-square)](#set-up-your-workspace) [![Release v0.1.0](https://img.shields.io/badge/release-v0.1.0-2b7a4b?style=flat-square)](https://github.com/wind127/thesis-review-logic/releases/tag/v0.1.0) [![MIT](https://img.shields.io/badge/license-MIT-536579?style=flat-square)](LICENSE) [![CI](https://github.com/wind127/thesis-review-logic/actions/workflows/ci.yml/badge.svg)](https://github.com/wind127/thesis-review-logic/actions/workflows/ci.yml)

For graduate students and reviewers who need to know what a review actually covered. The local Python CLI freezes the exact draft under review; the Agent Skill links every finding to a source location and a verification step, keeping pending checks and missing inputs completely visible.

[![The synthetic example starts with 38 checks pending and 26 blocked by missing inputs. None has passed.](docs/images/coverage-en.svg)](examples/synthetic/)

The [sample configuration](config/project.example.json) provides one invented LaTeX manuscript and no experiment logs, prior work or institutional rules. Schema validation passes before academic assessment even begins.

## Set up your workspace

**One-step setup prompt** for a coding agent with local terminal access:

```text
Use https://github.com/wind127/thesis-review-logic to set up and verify a private CLI and Skill workspace, asking only for missing settings.
```

Use Git and Python 3.10+ in a private local directory. The CLI uses only the Python standard library and needs no API key. Keep existing configurations intact and choose fresh paths if either destination exists.

```bash
git clone https://github.com/wind127/thesis-review-logic.git
cd thesis-review-logic
python scripts/review.py --help
python -c "import shutil; shutil.copytree('skills/thesis-review', '../my-review/.agents/skills/thesis-review')"
```

Save the [configuration template](config/project.example.json) as `../my-review/project.json`. Set a working title such as “My thesis”, set `inputs.manuscript` to `["draft.pdf"]` and leave other input lists empty. Do not search for, read or upload a manuscript during setup.

Verify that the CLI lists `prepare`, `validate` and `report`, the installed Skill contains `SKILL.md` and `references/rules.json`, and the configuration parses without referencing sample data. Open `my-review` in your agent; if discovery fails, point directly at `.agents/skills/thesis-review/SKILL.md`.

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

Optionally generate the synthetic report shown above in a new output directory:

```bash
python scripts/review.py prepare --project . --config config/project.example.json --out review-runs/demo
python scripts/review.py validate --run review-runs/demo --project .
python scripts/review.py report --run review-runs/demo --project .
```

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
