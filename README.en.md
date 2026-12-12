# Thesis Review Logic

Evidence-driven review of master's theses, especially Chinese engineering dissertations. See [Chinese README](README.md) for setup.

Version 0.1.0 is a runnable early-stage framework: 16 modules, 64 review checks, nine reviewer roles, SHA-256 input manifests, candidate LaTeX references, structured findings, coverage gates and Markdown/CSV reporting. The optional local writing-logic adapter inventories metadata from V2.0 without redistributing its private corpus. It does not automate peer review, run experiments, or claim institutional acceptance. Semantic assessment must be performed by a capable agent and verified by a human.

```bash
python -m unittest discover -s tests -v
python scripts/review.py prepare --project . --config config/project.example.json --out review-runs/demo
```

Open [SKILL.md](skills/thesis-review/SKILL.md) with your agent. Fill `review.json` against the frozen sources, then run `validate` and `report` as documented in [usage](docs/usage.md). Missing evidence stays blocked. No confidential thesis content is included. MIT for original code and documentation only.

For an offline diagnostic, run `python scripts/benchmark.py prepare --out review-runs/packet-01`. The packet contains 24 synthetic snippets and a blank response form, not the key. The [scoring guide](docs/benchmark.md) explains matching, abstention and evidence-line checks. These controls test the workflow, not real thesis-review accuracy.
