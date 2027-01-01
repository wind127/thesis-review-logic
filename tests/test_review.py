import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('review',ROOT/'scripts/review.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.run=self.root/'run'
        self.source=self.root/'thesis.tex';self.source.write_text('\\section{Example}\\label{sec:x}\nSynthetic. See \\ref{sec:missing}.',encoding='utf-8')
        self.config=self.root/'config.json';r.dump(self.config,{'title':'Synthetic','inputs':{'manuscript':['thesis.tex']}})
        r.prepare(self.root,self.config,self.run)
    def get_review(self): return r.read_json(self.run/'review.json')
    def save(self,review):r.dump(self.run/'review.json',review)
    def test_duplicate_nested_keys_rejected_before_freezing(self):
        self.config.write_text('{"title":"Example","inputs":{"manuscript":["first.tex"],'
                               '"manuscript":["thesis.tex"]}}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            r.prepare(self.root, self.config, self.root / 'second')
        self.assertFalse((self.root / 'second').exists())

    def test_utf8_bom(self):
        self.config.write_bytes(b'\xef\xbb\xbf' + self.config.read_bytes())
        self.assertEqual(r.read_json(self.config)['title'], 'Synthetic')

    def test_catalog(self):
        rules=r.read_json(r.RULES);self.assertEqual(len(rules),64);self.assertEqual(len({x['id'] for x in rules}),64)
        self.assertEqual(len({x['module'] for x in rules}),16)
        self.assertEqual(sum(x['weight'] for x in r.read_json(ROOT/'skills/thesis-review/references/rubric.json')['dimensions']),100)
    def test_unstarted_is_incomplete(self):
        result=r.validate(self.root,self.run);self.assertTrue(result['machine_valid']);self.assertEqual(result['academic_acceptance'],'NOT_DETERMINED');self.assertGreater(result['coverage']['BLOCKED'],0)
        self.assertTrue(all(x=='INCOMPLETE' for x in result['gates'].values()))
    def test_tex_candidate(self):
        self.assertEqual(r.read_json(self.run/'inventory.json')['unresolved_reference_candidates'][0]['key'],'sec:missing')
    def test_report(self):
        r.report(self.root,self.run);self.assertTrue((self.run/'issues.csv').is_file());self.assertIn('尚无已记录问题',(self.run/'report.md').read_text(encoding='utf-8'))
    def test_report_languages_share_one_record(self):
        original = (self.run / 'review.json').read_bytes()
        result = r.report(self.root, self.run)
        protected = {f: (self.run / f).read_bytes() for f in ('report.md', 'coverage.json', 'issues.csv')}
        self.assertEqual(result, r.report(self.root, self.run, 'en'))
        self.assertEqual(original, (self.run / 'review.json').read_bytes())
        for f, content in protected.items():
            self.assertEqual(content, (self.run / f).read_bytes())
        text = (self.run / 'report.en.md').read_text(encoding='utf-8')
        self.assertIn('## Coverage', text)
        self.assertIn('Academic acceptance remains undetermined', text)
        self.assertIn('Synthetic', text)
        self.assertIn('No findings have been recorded', text)

    def test_changed_input(self):
        self.source.write_text('changed');self.assertFalse(r.validate(self.root,self.run)['machine_valid'])
    def test_pass_requires_evidence(self):
        review=self.get_review();review['review_mode']='single-agent';review['scope_note']='synthetic';review['decisions'][0].update(status='PASS',reason='claim');self.save(review);self.assertFalse(r.validate(self.root,self.run)['machine_valid'])
    def test_fabricated_quote(self):
        review=self.get_review();review['review_mode']='single-agent';review['scope_note']='synthetic';review['decisions'][0].update(status='PASS',reason='claim',evidence=[{'path':'thesis.tex','locator':'line 1','excerpt':'nonexistent','kind':'text'}]);self.save(review);self.assertFalse(r.validate(self.root,self.run)['machine_valid'])
    def test_missing_decision(self):
        review=self.get_review();review['decisions'].pop();self.save(review);self.assertFalse(r.validate(self.root,self.run)['machine_valid'])
    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):r.prepare(self.root,self.config,self.run)

    def test_pending_strings_required_before_replacing_reports(self):
        r.report(self.root, self.run)
        saved = {p: p.read_bytes() for p in self.run.iterdir() if p.name != 'review.json'}
        original = self.get_review()
        for field in ('scope_note', 'reason'):
            for bad in (None, [], 0, 'missing'):
                with self.subTest(field=field, bad=bad):
                    review = json.loads(json.dumps(original))
                    record = review if field == 'scope_note' else next(
                        d for d in review['decisions'] if d['status'] == 'PENDING')
                    if bad == 'missing':
                        del record[field]
                    else:
                        record[field] = bad
                    self.save(review)
                    self.assertFalse(r.validate(self.root, self.run)['machine_valid'])
                    with self.assertRaises(ValueError):
                        r.report(self.root, self.run)
                    self.assertEqual(saved, {p: p.read_bytes() for p in saved})

    def test_invalid_records_cannot_clear_gates_or_hide_a_major_finding(self):
        review = self.get_review()
        review.update(review_mode='single-agent', scope_note='Synthetic exercise')
        for d in review['decisions']:
            d.update(status='NA', reason='Outside this synthetic scope')
        review['decisions'][0].update(status='PASS', evidence=None)
        review['decisions'][1].update(status=[], rule_id={})
        review['decisions'][2].update(status={}, evidence=[])
        review['decisions'][3].update(status='PASS', evidence=[dict(path=[], kind={})])
        review['issues'] = [dict(id='I-001', rule_id='R15-02', severity='S1', state='OPEN'),
                            dict(id='I-002', rule_id=[], severity={}, state=[])]
        self.save(review)
        result = r.validate(self.root, self.run)
        self.assertFalse(result['machine_valid'])
        self.assertTrue(result['major_issue_reported'])
        self.assertIn('MAJOR_ISSUE', result['gates'].values())
        self.assertLessEqual(set(result['gates'].values()), {'INCOMPLETE', 'MAJOR_ISSUE'})
        self.assertEqual(result['academic_acceptance'], 'NOT_DETERMINED')

    def test_report_uses_the_verified_snapshot(self):
        r.report(self.root, self.run)
        saved = (self.run / 'report.md').read_bytes()
        resolve = r.safe_path

        def edit_during_validation(*args):
            self.save({'issues': []})
            return resolve(*args)

        with patch.object(r, 'safe_path', side_effect=edit_during_validation):
            r.report(self.root, self.run)
        self.assertEqual((self.run / 'report.md').read_bytes(), saved)
        self.assertEqual(self.get_review(), {'issues': []})

    def test_reject_unrenderable_fields_and_invisible_rationale(self):
        review = self.get_review()
        for value in (float('nan'), float('inf'), '\ud800'):
            review['scope_note'] = value
            (self.run / 'review.json').write_text(json.dumps(review), encoding='utf-8')
            with self.assertRaises(ValueError):
                r.report(self.root, self.run)
            self.assertFalse((self.run / 'report.md').exists())
        review.update(scope_note='Synthetic exercise', review_mode='single-agent')
        review['decisions'][0].update(status='NA', reason=' \u200b\n')
        self.save(review)
        self.assertFalse(r.validate(self.root, self.run)['machine_valid'])

    def test_manifest_rejects_two_descriptions_for_one_asset(self):
        path = self.run / 'manifest.json'
        manifest = r.read_json(path)
        manifest['assets'].append(dict(manifest['assets'][0], categories=['institution']))
        r.dump(path, manifest)
        self.save(dict(self.get_review(), manifest_sha256=r.sha(path)))
        with self.assertRaisesRegex(ValueError, 'duplicate manifest asset'):
            r.validate(self.root, self.run)

    def test_outside_path(self):
        with self.assertRaises((ValueError,OSError)):r.safe_path(self.root,'../not-allowed')
    def test_supported_finding(self):
        review=self.get_review();review['review_mode']='single-agent';review['scope_note']='synthetic demonstration';e={'path':'thesis.tex','locator':'line 2','excerpt':'\\ref{sec:missing}','kind':'text'}
        d=next(x for x in review['decisions'] if x['rule_id']=='R15-02');d.update(status='ISSUE',reason='Unresolved candidate in complete synthetic source',evidence=[e],issue_ids=['I-001'])
        review['issues']=[dict(id='I-001',rule_id='R15-02',severity='S3',title='Missing reference',location='line 2',description='Label absent',impact='Unresolved cross-reference',recommendation='Correct the reference',retest='Check compiled source',evidence=[e],state='OPEN')]
        self.save(review);self.assertTrue(r.validate(self.root,self.run)['machine_valid']);r.report(self.root,self.run);self.assertIn('I-001',(self.run/'report.md').read_text(encoding='utf-8'))
    def test_required_category(self):
        review=self.get_review();review['review_mode']='single-agent';review['scope_note']='synthetic';d=next(x for x in review['decisions'] if x['rule_id']=='R07-02');d.update(status='PASS',reason='claim',evidence=[{'path':'thesis.tex','locator':'line 2','excerpt':'Synthetic.','kind':'text'}]);self.save(review);self.assertFalse(r.validate(self.root,self.run)['machine_valid'])
    def test_adapter_synthetic(self):
        zpath=self.root/'v2.zip'
        with zipfile.ZipFile(zpath,'w') as z:
            for name,value in {'thesis_writing_logic_implementation.md':'synthetic','schema/function_registry.json':'{"labels":[{"code":"F01"}]}','schema/relation_registry.json':'{"relations":[{"name":"supports"}]}','schema/writing_quality.schema.json':'{}','schema/composition_plan.schema.json':'{}','schema/data_contract.md':'synthetic'}.items(): z.writestr('writing_logic/'+name,value)
        self.assertEqual(r.adapter(zpath)['function_codes'],['F01'])
        cfg = r.read_json(self.config)
        cfg['writing_logic_zip'] = zpath.name
        r.dump(self.config, cfg)
        run = self.root / 'with_adapter'
        r.prepare(self.root, self.config, run)
        self.assertTrue(r.validate(self.root, run)['machine_valid'])
        zpath.write_bytes(b'new version')
        self.assertFalse(r.validate(self.root, run)['machine_valid'])

        # Older manifests contain the archive fingerprint without a project path.
        path = run / 'manifest.json'
        legacy = r.read_json(path)
        del legacy['writing_logic']['path']
        r.dump(path, legacy)
        review = r.read_json(run / 'review.json')
        r.dump(run / 'review.json', dict(review, manifest_sha256=r.sha(path)))
        self.assertTrue(r.validate(self.root, run)['machine_valid'])

if __name__=='__main__':unittest.main()
