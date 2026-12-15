# Thesis Review Logic

**The report passed validation. Why are 38 checks still pending and 26 blocked?**

For graduate students and reviewers who need to know what a review actually covered. The local CLI records the exact draft under review. The Agent Skill ties each finding to a source location and a way to check the revision.

[简体中文](README.md) · [Run the demo](#reproduce-this-report) · [Review rules](skills/thesis-review/references/rules.json) · [Usage](docs/usage.md) · [MIT](LICENSE)

[![The synthetic example starts with 38 checks pending and 26 blocked by missing inputs. None has passed.](docs/images/coverage-en.svg)](examples/synthetic/)

The [sample configuration](config/project.example.json) lists one invented LaTeX manuscript and no experiment logs, prior work or institutional rules. The record is valid before anyone has assessed the thesis.

## Reproduce this report

**One-step setup prompt** for a coding agent with local terminal access

```text
In a new folder, run the https://github.com/wind127/thesis-review-logic demo and show the report path and pending/blocked counts.
```

**Manual setup** requires Git and Python 3.10+. No model, API key or external package is needed. Choose a new output folder for each run.

```bash
git clone https://github.com/wind127/thesis-review-logic.git
cd thesis-review-logic
python scripts/review.py prepare --project . --config config/project.example.json --out review-runs/demo
python scripts/review.py validate --run review-runs/demo --project .
python scripts/review.py report --run review-runs/demo --project .
```

Inside `review-runs/demo/`, check that `coverage.json` lists 38 pending and 26 blocked checks. Open `report.md` to see what remains. Search `inventory.json` for `sec:missing` and compare it with line 4 of the [synthetic source](examples/synthetic/thesis.tex). The index gives you a lead to investigate.

## Review a draft

Follow [the setup guide](docs/usage.md) to prepare a fresh run outside the repository with your own permitted inputs. Ask your agent to read [AGENTS.md](AGENTS.md) and [SKILL.md](skills/thesis-review/SKILL.md), check the frozen sources and fill `review.json`. Run `validate` and `report` against that project and run directory. Check the evidence in the report and `issues.csv` before accepting a finding.

Version 0.1.0 includes 16 modules, 64 checks and nine reviewer roles. It targets graduate research, particularly Chinese engineering theses. The local adapter can inventory writing-logic metadata without redistributing the private corpus. The CLI neither calls a model nor edits the manuscript. A human must verify academic judgments. The rules have yet to undergo independent evaluation on held-out theses.

## Test the workflow

Run `python -m unittest discover -s tests -v` for local tests. For an offline diagnostic, run `python scripts/benchmark.py prepare --out review-runs/packet-01`. The packet contains 24 synthetic snippets and a blank response form. The [scoring guide](docs/benchmark.md) covers matching, abstention and evidence-line checks. These controls test the workflow. They do not measure accuracy on real theses. The MIT license applies to original code and documentation only.
