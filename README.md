# Thesis Review Logic

**The report passed validation. Why are 38 checks still pending and 26 blocked?**

[简体中文](README.zh-CN.md) · [Set up your workspace](#set-up-your-workspace) · [Review rules](skills/thesis-review/references/rules.json) · [Usage](docs/usage.md) · [MIT](LICENSE)

For graduate students and reviewers who need to know what a review actually covered. The local CLI records the exact draft under review. The Agent Skill ties each finding to a source location and a way to check the revision.

[![The synthetic example starts with 38 checks pending and 26 blocked by missing inputs. None has passed.](docs/images/coverage-en.svg)](examples/synthetic/)

The [sample configuration](config/project.example.json) lists one invented LaTeX manuscript and no experiment logs, prior work or institutional rules. The record is valid before anyone has assessed the thesis.

## Set up your workspace

**One-step setup prompt** for a coding agent with local terminal access

```text
Use https://github.com/wind127/thesis-review-logic to set up and verify a private CLI and Skill workspace, asking only for missing settings.
```

Use Git and Python 3.10+ in a private local directory. The CLI needs no external package or API key. Keep existing configurations intact and choose fresh paths if either destination exists.

```bash
git clone https://github.com/wind127/thesis-review-logic.git
cd thesis-review-logic
python scripts/review.py --help
python -c "import shutil; shutil.copytree('skills/thesis-review', '../my-review/.agents/skills/thesis-review')"
```

Save the [configuration template](config/project.example.json) as `../my-review/project.json`. Use a working title such as “My thesis”, set `inputs.manuscript` to `["draft.pdf"]` and leave other input lists empty. Do not search for, read or upload a manuscript during setup.

Check that the CLI lists `prepare`, `validate` and `report`, the installed Skill contains `SKILL.md` and `references/rules.json`, and the configuration parses without referring to sample data. Return both absolute paths. Open `my-review` in your agent. If discovery fails, point it directly at `.agents/skills/thesis-review/SKILL.md`.

## Review a draft

Place an authorized draft at `my-review/draft.pdf` or update the relative path in the configuration. Select additional files explicitly. Run this from the tool repository.

```bash
python scripts/review.py prepare --project ../my-review --config ../my-review/project.json --out ../my-review/run01
```

Give an authorized agent the tool repository path. Ask it to read [AGENTS.md](AGENTS.md) and [SKILL.md](skills/thesis-review/SKILL.md), check the frozen sources and complete `run01/review.json` without editing the manuscript. Then run these commands from the tool repository.

```bash
python scripts/review.py validate --project ../my-review --run ../my-review/run01
python scripts/review.py report --project ../my-review --run ../my-review/run01
```

Check `report.md`, `issues.csv` and `coverage.json` inside `run01` before accepting any finding. Start a new run when sources change. See the [setup guide](docs/usage.md).

## Reproduce this report

Optionally run the synthetic example in a fresh output folder from the tool repository.

```bash
python scripts/review.py prepare --project . --config config/project.example.json --out review-runs/demo
python scripts/review.py validate --run review-runs/demo --project .
python scripts/review.py report --run review-runs/demo --project .
```

Inside `review-runs/demo/`, check that `coverage.json` lists 38 pending and 26 blocked checks. Open `report.md` to see what remains. Search `inventory.json` for `sec:missing` and compare it with line 4 of the [synthetic source](examples/synthetic/thesis.tex). The index gives you a lead to investigate.

Version 0.1.0 includes 16 modules, 64 checks and nine reviewer roles. It targets graduate research, particularly Chinese engineering theses. The local adapter can inventory writing-logic metadata without redistributing the private corpus. The CLI neither calls a model nor edits the manuscript. A human must verify academic judgments. The rules have yet to undergo independent evaluation on held-out theses.

## Test the workflow

Run `python -m unittest discover -s tests -v` for local tests. For an offline diagnostic, run `python scripts/benchmark.py prepare --out review-runs/packet-01`. The packet contains 24 synthetic snippets and a blank response form. The [scoring guide](docs/benchmark.md) covers matching, abstention and evidence-line checks. These controls test the workflow. They do not measure accuracy on real theses. The MIT license applies to original code and documentation only.
