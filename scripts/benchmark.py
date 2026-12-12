"""Offline diagnostic for paired synthetic thesis snippets. Never calls a model."""
import argparse
import hashlib
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / 'examples/benchmark'
RULES = ROOT / 'skills/thesis-review/references/rules.json'


def read(path):
    return Path(path).read_text(encoding='utf-8-sig')


def fingerprint(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


def text(value):
    return isinstance(value, str) and any(
        not char.isspace() and unicodedata.category(char) not in ('Cc', 'Cf') for char in value)


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('Duplicate JSON field in submission')
    return obj


def indexed(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError('Expected a non-empty array')
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not text(row.get('id')) or row['id'] in result:
            raise ValueError('Invalid or duplicate case ID')
        result[row['id']] = row
    return result


def load_cases():
    cases = indexed(json.loads(read(SUITE / 'cases.json')))
    for case in cases.values():
        lines = case.get('lines')
        if set(case) != {'id', 'lines'} or not isinstance(lines, list) or not lines or not all(map(text, lines)):
            raise ValueError('Invalid blind case or unexpected metadata')
    return cases


def valid_lines(lines, size):
    return (isinstance(lines, list) and all(type(line) is int and 1 <= line <= size for line in lines)
            and len(lines) == len(set(lines)))


def load_key(cases):
    rules = {rule['id'] for rule in json.loads(read(RULES))}
    key = {}
    for pair in json.loads(read(SUITE / 'key.json')):
        issue, control = pair['issue'], pair['control']
        if issue == control or issue in key or control in key or pair['rule_id'] not in rules:
            raise ValueError('Invalid pair or unknown rule')
        positive, negative = cases[issue]['lines'], cases[control]['lines']
        changes = [index for index, values in enumerate(zip(positive, negative), 1) if values[0] != values[1]]
        lines = pair['lines']
        if (len(positive) != len(negative) or len(changes) != 1 or not valid_lines(lines, len(positive))
                or changes[0] not in lines or not text(pair['reason'])):
            raise ValueError(f'Invalid minimal contrast or evidence: {issue}')
        key[issue] = dict(rule_id=pair['rule_id'], lines=sorted(lines), reason=pair['reason'])
        key[control] = dict(rule_id=pair['rule_id'], lines=[], reason='')
    if key.keys() != cases.keys():
        raise ValueError('Every case must belong to exactly one pair')
    return key


def prepare(out):
    cases = load_cases()
    template = {
        'cases_sha256': fingerprint(cases), 'model': '', 'protocol': '',
        'results': [dict(id=case_id, status='', lines=[], reason='') for case_id in cases],
    }
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    for filename, data in [('cases.json', list(cases.values())), ('submission.json', template)]:
        (out / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {'prepared': str(out), 'cases': len(cases), 'cases_sha256': template['cases_sha256']}


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def score(submission, cases, key):
    if not isinstance(submission, dict) or submission.get('cases_sha256') != fingerprint(cases):
        raise ValueError('Case fingerprint mismatch')
    if not text(submission.get('model')) or not text(submission.get('protocol')):
        raise ValueError('Specify the model and protocol')
    rows = indexed(submission.get('results'))
    if rows.keys() != cases.keys():
        raise ValueError('Expected one result per case, with no extra IDs')
    counts = Counter()
    diagnostics = []
    rules = {}
    for case_id, case in cases.items():
        row, truth = rows[case_id], key[case_id]
        status, lines = row.get('status'), row.get('lines')
        if (status not in ('ISSUE', 'PASS', 'BLOCKED') or not text(row.get('reason'))
                or not valid_lines(lines, len(case['lines'])) or bool(lines) != (status == 'ISSUE')):
            raise ValueError(f'Invalid decision, rationale or evidence: {case_id}')
        positive = bool(truth['lines'])
        rule = rules.setdefault(truth['rule_id'], dict(positive=[], control=[], failed=[]))
        rule['positive' if positive else 'control'].append(case_id)
        if status != ('ISSUE' if positive else 'PASS') or sorted(lines) != truth['lines']:
            rule['failed'].append(case_id)
        if status == 'BLOCKED':
            counts['blocked'] += 1
        if status == 'ISSUE':
            outcome = 'tp' if positive else 'fp'
        elif positive:
            outcome = 'fn'
        else:
            outcome = 'tn' if status == 'PASS' else 'blocked_control'
        counts[outcome] += 1
        if outcome == 'tp' and sorted(lines) == truth['lines']:
            counts['located'] += 1
        elif outcome != 'tn':
            diagnostics.append(dict(id=case_id, rule_id=truth['rule_id'], status=status,
                                    error='location' if outcome == 'tp' else outcome,
                                    expected_lines=truth['lines'], reported_lines=lines, reason=truth['reason']))

    hits, false_alarms, misses = counts['tp'], counts['fp'], counts['fn']
    metrics = {
        'tp': hits, 'fp': false_alarms, 'fn': misses, 'tn': counts['tn'],
        'blocked': counts['blocked'], 'blocked_control': counts['blocked_control'],
        'coverage': ratio(len(cases) - counts['blocked'], len(cases)),
        'precision': ratio(hits, hits + false_alarms), 'recall': ratio(hits, hits + misses),
        'f1': ratio(2 * hits, 2 * hits + false_alarms + misses),
        'false_positive_rate': ratio(false_alarms, false_alarms + counts['tn'] + counts['blocked_control']),
        'located': counts['located'], 'location_accuracy': ratio(counts['located'], hits),
        'located_recall': ratio(counts['located'], hits + misses),
    }
    paired = [rule for rule in rules.values() if rule['positive'] and rule['control']]
    metrics['paired_pass'] = sum(not rule['failed'] for rule in paired)
    metrics['paired_total'] = len(paired)
    metrics['paired_accuracy'] = ratio(metrics['paired_pass'], len(paired))
    return dict(model=submission['model'].strip(), protocol=submission['protocol'].strip(),
                metrics=metrics, diagnostics=diagnostics, rules=rules)


def compare_cases(cases, key, baseline, candidate):
    """Compare decisions by stable case ID, independent of submission order."""
    before = {row['id']: row for row in baseline['diagnostics']}
    after = {row['id']: row for row in candidate['diagnostics']}
    changes = dict(fixed=[], regressed=[], changed_error=[], unchanged=0)
    for case_id in cases:
        old, new = before.get(case_id), after.get(case_id)
        if old and new:
            # A different order of the same citations is still the same error.
            if (old['error'] == new['error'] and old['status'] == new['status']
                    and sorted(old['reported_lines']) == sorted(new['reported_lines'])):
                changes['unchanged'] += 1
                continue
            group = 'changed_error'
        elif old:
            group = 'fixed'
        elif new:
            group = 'regressed'
        else:
            changes['unchanged'] += 1
            continue
        truth = key[case_id]
        expected = 'ISSUE' if truth['lines'] else 'PASS'
        changes[group].append(dict(
            id=case_id, rule_id=truth['rule_id'],
            before=old['error'] if old else 'correct', after=new['error'] if new else 'correct',
            baseline_status=old['status'] if old else expected,
            candidate_status=new['status'] if new else expected,
        ))
    return changes


def evaluate(paths):
    cases = load_cases()
    key = load_key(cases)
    runs = [score(json.loads(read(path), object_pairs_hook=unique_fields), cases, key) for path in paths]
    result = dict(scope='synthetic-regression-only', cases_sha256=fingerprint(cases),
                  key_sha256=fingerprint(key), case_count=len(cases), runs=runs)
    if len(runs) == 2:
        baseline, candidate = runs
        if baseline['model'] != candidate['model'] or baseline['protocol'] == candidate['protocol']:
            raise ValueError('Compare distinct protocols using the same model')
        delta = {}
        for name, before in baseline['metrics'].items():
            after = candidate['metrics'][name]
            delta[name] = after - before if None not in (before, after) else None
        result['candidate_minus_baseline'] = delta
        result['case_changes'] = compare_cases(cases, key, baseline, candidate)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    prep = sub.add_parser('prepare')
    prep.add_argument('--out', required=True)
    grade = sub.add_parser('score')
    grade.add_argument('submission')
    grade.add_argument('--compare')
    args = parser.parse_args()
    try:
        if args.command == 'prepare':
            result = prepare(args.out)
        else:
            paths = [args.submission, args.compare] if args.compare else [args.submission]
            result = evaluate(paths)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
