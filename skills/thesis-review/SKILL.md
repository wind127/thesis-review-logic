---
name: thesis-review
description: Evidence-driven audit and simulated peer review of master's and doctoral thesis drafts, especially Chinese engineering LaTeX or PDF manuscripts. Use for thesis structure, innovation, methods, experimental integrity, writing, citations, figures and independent re-review. Do not auto-edit the manuscript.
---

# Thesis Review

## Workflow

1. Determine scope, current institution rules, input paths, author-supplied facts and permission to inspect evidence. Ask only if essential. Preserve the author’s sources as read-only. Use `scripts/review.py prepare` from repository root if available; see `docs/usage.md`.
2. Read the frozen manifest and `references/modules.json`, `rules.json`, `roles.json`. Follow `references/protocol.md` for evidence, statuses and roles. Review both top-down (questions to evidence) and bottom-up (evidence to claims). Record scope limits, excluded sections and missing evidence. Never equate an abstract or sampled chapters to full coverage.
3. Assign E01–E07 per module; use independent contexts where supported. E08 actively challenges conclusions with counterexamples, nearest prior work and alternative explanations. E09 independently checks cited evidence and deduplicates. If subagents are unavailable, explicitly record a single-agent role simulation. Do not claim statistical independence.
4. Review each rule at the needed granularity (document, chapter, section, paragraph, sentence, object, evidence). Use local authorized V2.0 materials only when supplied; read its actual registries and relevant rules, do not use stale topic-specific tasks. For PDF figures and formulas, inspect rendered pages; for TeX confirm final rendered PDF when accessible. Do not infer unread pages.
5. Populate `review.json` with one decision per rule and issue records; use `references/protocol.md` and `schemas/review.schema.json` for field definitions. PASS requires evidence; ISSUE requires specific supported defect(s); BLOCKED for missing or conflicting evidence; NA requires scope rationale. Maintain precise source locations and quoted spans or artifact records. Write original evidence, impact, minimal action and re-review plan. A suspected problem without enough evidence is BLOCKED, not a confirmed finding.
6. Run validate and report, resolve machine errors without fabricating evidence. Reports distinguish coverage from verification. Use optional `references/rubric.json` only as advisory simulated scoring; with missing necessary evidence do not score. No official pass probability.
7. Only after user authorization may another workflow apply changes. Freeze new version; independently re-check original rule and neighboring dependencies, cite evidence from both snapshots, and mark issues resolved only after confirmation. Keep historical reports; do not overwrite source.

## Deliverables

Return scope/coverage, prioritized problems, evidence locations, blocked inputs, proposed changes, methodological caveats, and an explicit simulated review boundary. Use the report generator or write equivalent structured reports if Python is unavailable. Provide a human review checkpoint. Do not claim to have reviewed data or code merely because they exist in the manifest.
