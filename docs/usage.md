# Usage

From the repository root, copy `config/project.example.json` to a private location. `inputs` maps categories to explicitly selected relative files (UTF-8 text, PDF, figures, source, logs, etc.). It does not recursively scan arbitrary directories. Use a private root and new output directory:

```bash
python scripts/review.py prepare --project /path/to/thesis --config /path/to/config.json --out /path/to/private/run01
```

The generated manifest includes source and rule hashes, and candidate section/label/ref inventories for TeX inputs. TeX parsing is heuristic, not a compiler; comments, macros and generated labels can require human review. The manuscript can be PDF-only, in which case the agent must read actual pages; the CLI does not extract PDF text or inspect pictures. Include required auxiliary files explicitly. Use an independent environment for confidential materials. The optional `writing_logic_zip` in config is a project-relative ZIP path; the tool inventories only metadata, never extracts it. Alternatively:

```bash
python scripts/review.py adapter --zip /path/to/thesis_writing_logic_V2.0_20261201.zip --out /path/to/private/adapter.json
```

Ask your agent to complete `review.json` using the Skill and the rules. Do not use fixture findings as real ones. Run `validate` and `report` with the same project root. Changed source files require preparing a new run. These commands do not transmit data. `validate` returns nonzero only for machine-contract errors; incomplete review is valid data, NOT a passed thesis. Inspect the `coverage` and `gates` in the report. `report` refuses invalid records and writes only to the run directory.

Keep the generated string fields even for untouched rules. An unstarted review may have an empty `scope_note` and a `PENDING` decision may have an empty `reason`. If validation fails, do not use any gate as clearance. The last reports stay in place and may describe an earlier version of the review. Fix the record and rerun both report languages if you use both.

New runs store the optional writing logic ZIP's project-relative path and check its digest again during validation. Older manifests without this path remain readable. Prepare a fresh run to include that check.

Digests cover the exact bytes on disk. A checkout with LF line endings can produce a different digest from the bundled example generated with CRLF. For the synthetic exercise, check for 38 pending and 26 blocked decisions and compare the report digest to your own `manifest.json`. Keep the original files intact when transferring a real run.

For re-review prepare a new directory with new files, carry issue mappings in a separate local record, and review affected and neighboring rules with new evidence. The initial CLI does not implement automatic cross-version closure.
