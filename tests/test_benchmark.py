import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/benchmark.py'
spec = importlib.util.spec_from_file_location('benchmark', SCRIPT)
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.cases = bench.load_cases()
        self.key = bench.load_key(self.cases)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def fixture(self, protocol='fixed'):
        rows = [
            dict(id=case_id, status='ISSUE' if answer['lines'] else 'PASS',
                 lines=list(answer['lines']), reason='评分器测试，非模型评阅')
            for case_id, answer in self.key.items()
        ]
        return dict(model='fixture-only', protocol=protocol,
                    cases_sha256=bench.fingerprint(self.cases), results=rows)

    def grade(self, submission):
        return bench.score(submission, self.cases, self.key)

    def save(self, name, submission):
        path = self.folder / name
        path.write_text(json.dumps(submission, ensure_ascii=False), encoding='utf-8')
        return path

    def test_paired_catalog_and_perfect_alignment(self):
        self.assertEqual(len(self.key), 24)
        self.assertEqual(len({pair['rule_id'] for pair in self.key.values()}), 12)
        submission = self.fixture()
        submission['results'].reverse()
        for row in submission['results']:
            row['lines'].reverse()
        result = self.grade(submission)
        self.assertEqual(result['diagnostics'], [])
        for field in ('precision', 'recall', 'f1', 'coverage', 'location_accuracy', 'located_recall'):
            self.assertEqual(result['metrics'][field], 1)

    def test_blind_packet_contains_no_labels_and_never_overwrites(self):
        out = self.folder / 'packet'
        bench.prepare(out)
        self.assertEqual({entry.name for entry in out.iterdir()}, {'cases.json', 'submission.json'})
        self.assertEqual(json.loads(bench.read(out / 'cases.json')), list(self.cases.values()))
        blank = json.loads(bench.read(out / 'submission.json'))
        self.assertEqual(blank['cases_sha256'], bench.fingerprint(self.cases))
        for row in blank['results']:
            self.assertEqual(row, dict(id=row['id'], status='', lines=[], reason=''))
        with self.assertRaises(FileExistsError):
            bench.prepare(out)

    def test_false_alarm_miss_and_incorrect_location_are_distinct(self):
        submission = self.fixture()
        by_id = bench.indexed(submission['results'])
        by_id['M47'].update(status='PASS', lines=[])
        by_id['K28'].update(status='ISSUE', lines=[1])
        by_id['P61']['lines'] = [1, 2, 3]
        result = self.grade(submission)
        metrics = result['metrics']
        self.assertEqual([metrics[name] for name in ('tp', 'fp', 'fn', 'tn', 'located')], [11, 1, 1, 11, 10])
        self.assertAlmostEqual(metrics['f1'], 11 / 12)
        self.assertAlmostEqual(metrics['false_positive_rate'], 1 / 12)
        self.assertAlmostEqual(metrics['location_accuracy'], 10 / 11)
        self.assertAlmostEqual(metrics['located_recall'], 10 / 12)
        self.assertEqual({item['id']: item['error'] for item in result['diagnostics']},
                         {'M47': 'fn', 'K28': 'fp', 'P61': 'location'})

    def test_abstentions_are_not_true_negatives(self):
        submission = self.fixture()
        for row in submission['results']:
            row.update(status='BLOCKED', lines=[])
        metrics = self.grade(submission)['metrics']
        self.assertEqual(metrics['fn'], 12)
        self.assertEqual(metrics['blocked_control'], 12)
        self.assertEqual(metrics['paired_total'], 12)
        self.assertEqual(metrics['paired_pass'], 0)
        self.assertEqual(metrics['tn'], 0)
        self.assertEqual(metrics['coverage'], 0)
        self.assertEqual(metrics['f1'], 0)
        self.assertIsNone(metrics['precision'])
        self.assertIsNone(metrics['location_accuracy'])

    def test_reject_invalid_or_incomplete_submissions(self):
        for change in [dict(status='PENDING'), dict(lines=[True]), dict(lines=[1, 1]),
                       dict(lines=[4]), dict(lines=[0]), dict(lines=[]), dict(status='PASS'),
                       dict(reason='  '), dict(id='other')]:
            with self.subTest(change=change):
                submission = self.fixture()
                submission['results'][0].update(change)
                with self.assertRaises(ValueError):
                    self.grade(submission)
        for rows in ([], self.fixture()['results'][:-1], self.fixture()['results'] * 2):
            with self.assertRaises(ValueError):
                self.grade(dict(self.fixture(), results=rows))
        with self.assertRaises(ValueError):
            self.grade(dict(self.fixture(), cases_sha256='wrong'))

    def test_comparison_requires_same_model_and_distinct_protocols(self):
        first = self.save('baseline.json', self.fixture())
        with self.assertRaises(ValueError):
            bench.evaluate([first, first])
        other = self.save('other.json', dict(self.fixture('second'), model='different'))
        with self.assertRaises(ValueError):
            bench.evaluate([first, other])

    def test_equal_scores_do_not_hide_new_evidence_regressions(self):
        baseline, candidate = self.fixture('A'), self.fixture('B')
        positive = [row['id'] for row in baseline['results'] if row['lines']]
        for run, case_id in [(baseline, positive[0]), (candidate, positive[1])]:
            bench.indexed(run['results'])[case_id].update(status='PASS', lines=[])
        candidate['results'].reverse()
        report = bench.evaluate([self.save('a', baseline), self.save('b', candidate)])
        self.assertEqual(report['candidate_minus_baseline']['tp'], 0)
        change = report['case_changes']
        self.assertEqual([r['id'] for r in change['fixed']], positive[:1])
        self.assertEqual([r['id'] for r in change['regressed']], positive[1:2])
        self.assertEqual(change['unchanged'], 22)

    def test_new_error_type_kept_separate_from_fixes(self):
        a, b = self.fixture('A'), self.fixture('B')
        bench.indexed(a['results'])['P61']['lines'] = [1, 2, 3]
        bench.indexed(b['results'])['P61'].update(status='BLOCKED', lines=[])
        changes = bench.evaluate([self.save('a', a), self.save('b', b)])['case_changes']
        self.assertFalse(changes['fixed'] or changes['regressed'])
        changed, = changes['changed_error']
        self.assertEqual((changed['before'], changed['after']), ('location', 'fn'))
        self.assertEqual(changed['candidate_status'], 'BLOCKED')

    def test_two_perfect_runs_have_no_diagnostics(self):
        report = bench.evaluate([self.save('a', self.fixture('A')), self.save('b', self.fixture('B'))])
        self.assertEqual(report['case_changes']['unchanged'], 24)

    def test_whitespace_only_protocol_change_and_nested_duplicate_fields(self):
        first = self.save('base', self.fixture('protocol'))
        second = self.save('second', self.fixture(' protocol '))
        with self.assertRaises(ValueError):
            bench.evaluate([first, second])
        data = json.dumps(self.fixture('other')).replace('"status":', '"status":"PASS","status":', 1)
        second.write_text(data, encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            bench.evaluate([first, second])

    def test_compare_cli_on_fixed_responses(self):
        baseline = self.fixture('fixed-negative')
        for row in baseline['results']:
            row.update(status='PASS', lines=[])
        first = self.save('baseline.json', baseline)
        second = self.save('candidate.json', self.fixture('fixed-key'))
        result = subprocess.run(
            [sys.executable, '-I', '-B', '-X', 'utf8', str(SCRIPT), 'score', str(first), '--compare', str(second)],
            check=True, capture_output=True, encoding='utf-8',
        )
        report = json.loads(result.stdout)
        self.assertEqual(report['scope'], 'synthetic-regression-only')
        delta = report['candidate_minus_baseline']
        self.assertEqual(delta['tp'], 12)
        self.assertEqual(delta['fn'], -12)
        self.assertEqual(delta['f1'], 1)
        self.assertIsNone(delta['precision'])
