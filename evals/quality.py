"""Run fixed offline probes. Only synthetic case IDs and decisions are emitted."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
from tempfile import TemporaryDirectory

sys.path.insert(0, str(ROOT / "scripts"))
import benchmark as bench

# Use fixed responses to measure the grader, never a live model.
CASES = [
    ("perfect", True, "perfect"),
    ("reverse-order", True, "reverse"),
    ("one-miss", True, "miss"),
    ("wrong-location", True, "location"),
    ("abstention", True, "blocked"),
    ("different-model", False, "different"),
    ("same-protocol-padded", False, "padded"),
    ("duplicate-key", False, "duplicate"),
    ("missing-case", False, "missing"),
    ("invalid-evidence", False, "line"),
]


def probe(mode):
    cases = bench.load_cases()
    key = bench.load_key(cases)
    rows = [dict(id=k, status="ISSUE" if v["lines"] else "PASS", lines=v["lines"], reason="fixture")
            for k, v in key.items()]
    base = dict(cases_sha256=bench.fingerprint(cases), model="fixed", protocol="A", results=rows)
    baseline = json.dumps(base)
    candidate = dict(base, protocol="B")
    target = next(row for row in rows if row["id"] == "M47")
    if mode == "different":
        candidate["model"] = "other"
    elif mode == "padded":
        candidate["protocol"] = " A "
    elif mode == "reverse":
        rows.reverse()
    elif mode == "missing":
        rows.pop()
    elif mode in ("miss", "blocked"):
        target.update(status="PASS" if mode == "miss" else "BLOCKED", lines=[])
    elif mode in ("line", "location"):
        target.update(lines=[0] if mode == "line" else [1])
    content = json.dumps(candidate)
    if mode == "duplicate":
        content = '{"protocol":"A",' + content[1:]
    with TemporaryDirectory() as folder:
        paths = [Path(folder) / name for name in ("a.json", "b.json")]
        for path, value in zip(paths, [baseline, content]):
            path.write_text(value, encoding="utf-8")
        try:
            result = bench.evaluate(paths)
        except ValueError:
            return False
    metrics = result["runs"][1]["metrics"]
    wanted = (11, 11) if mode in ("miss", "blocked") else (12, 11 if mode == "location" else 12)
    if (metrics["tp"], metrics["located"]) != wanted or metrics["blocked"] != int(mode == "blocked"):
        raise AssertionError("Unexpected scoring")
    return True


def main():
    rows = []
    for name, expected, *args in CASES:
        row = dict(id=name, expected=expected)
        try:
            observed = probe(*args)
            if type(observed) is not bool:
                raise TypeError("Expected a binary decision")
            row["actual"] = observed
        except Exception as error:
            row.update(actual=None, error=type(error).__name__)
        rows.append(row)
    failures = [row["id"] for row in rows if row["actual"] != row["expected"]]
    print(json.dumps(dict(suite="thesis-review-logic", version=1, cases=rows, failures=failures), indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
