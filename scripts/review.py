#!/usr/bin/env python3
"""Local-only review scaffolding. Machine validation is not academic acceptance."""
import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / 'skills/thesis-review/references/rules.json'
MODULES = ROOT / 'skills/thesis-review/references/modules.json'
CATEGORIES = {'manuscript','literature','experiment','code','system','institution'}
STATUSES = {'PENDING','PASS','ISSUE','BLOCKED','NA'}
SEVERITIES = {'S0','S1','S2','S3','S4'}


def parse_json(raw):
    def unique_fields(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError('Duplicate JSON field. Keep one value per key.')
        return result
    value = json.loads(raw, object_pairs_hook=unique_fields)
    # Escaped lone surrogates and non-finite numbers cannot round-trip to UTF-8 JSON.
    json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf-8')
    return value


def read_json(path):
    return parse_json(Path(path).read_text(encoding='utf-8-sig'))


def read_snapshot(path):
    raw = Path(path).read_bytes()
    return parse_json(raw.decode('utf-8-sig')), hashlib.sha256(raw).hexdigest()


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def stream_sha(stream):
    h = hashlib.sha256()
    for part in iter(lambda: stream.read(1024 * 1024), b''):
        h.update(part)
    return h.hexdigest()


def sha(path):
    with Path(path).open('rb') as f:
        return stream_sha(f)


def nonempty(s):
    return isinstance(s, str) and any(
        not ch.isspace() and unicodedata.category(ch) not in ('Cf', 'Cc') for ch in s)


def safe_path(root, value):
    if not nonempty(value) or Path(value).is_absolute():
        raise ValueError(f'Expected project-relative path: {value!r}')
    root = Path(root).resolve()
    path = (root / value).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f'Path must be a file within project: {value!r}')
    return path


def frozen_text(root, asset):
    raw = safe_path(root, asset['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest() != asset['sha256']:
        raise ValueError('Input changed while reading text')
    return raw.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')


def adapter(path):
    """Read only selected ZIP entries, do not extract or redistribute private corpus."""
    prefix = 'writing_logic/'
    targets = ['thesis_writing_logic_implementation.md', 'schema/function_registry.json',
               'schema/relation_registry.json', 'schema/writing_quality.schema.json',
               'schema/composition_plan.schema.json', 'schema/data_contract.md']
    with Path(path).open('rb') as source, zipfile.ZipFile(source) as z:
        entries = {}
        members = Counter(z.namelist())
        for name in targets:
            if members[prefix + name] != 1:
                raise ValueError(f'Missing or duplicate adapter entry: {name}')
            info = z.getinfo(prefix + name)
            if info.file_size > 4_000_000:
                raise ValueError(f'Unexpectedly large adapter entry: {name}')
            entries[name] = z.read(info)
        functions = parse_json(entries[targets[1]])['labels']
        relations = parse_json(entries[targets[2]])['relations']
        source.seek(0)
        digest = stream_sha(source)
    return {'zip_sha256': digest,
            'entry_sha256': {key: hashlib.sha256(data).hexdigest() for key, data in entries.items()},
            'function_codes': [x['code'] for x in functions],
            'relation_codes': [x['name'] for x in relations],
            'status': 'metadata_only',
            'warning': 'Local compatibility metadata; no semantic gate or corpus validation performed.'}


def tex_inventory(root, manifest):
    labels, refs, headings = [], [], []
    for item in manifest:
        if 'manuscript' not in item['categories'] or not item['path'].lower().endswith('.tex'):
            continue
        text = frozen_text(root, item)
        for line_no, raw in enumerate(text.splitlines(), 1):
            line = re.split(r'(?<!\\)%', raw, maxsplit=1)[0]
            for m in re.finditer(r'\\(chapter|section|subsection|subsubsection)\*?\{([^{}]+)\}',line):
                headings.append({'path':item['path'],'line':line_no,'level':m[1],'title':m[2]})
            for m in re.finditer(r'\\(label|ref|eqref|autoref|cref|Cref|pageref)\{([^{}]+)\}',line):
                target = labels if m[1]=='label' else refs
                for key in m[2].split(','):
                    target.append({'path':item['path'],'line':line_no,'key':key.strip()})
    counts = Counter(x['key'] for x in labels)
    return {'status':'heuristic_candidates_only','headings':headings,'labels':labels,'references':refs,
            'duplicate_label_candidates':sorted(k for k,v in counts.items() if v>1),
            'unresolved_reference_candidates':[x for x in refs if x['key'] not in counts]}


def prepare(root, config, out):
    root = Path(root).resolve(strict=True)
    config = Path(config).resolve(strict=True)
    cfg, config_hash = read_snapshot(config)
    if not isinstance(cfg,dict) or not nonempty(cfg.get('title')) or not isinstance(cfg.get('inputs'),dict):
        raise ValueError('Config requires title and inputs object')
    if set(cfg['inputs']) - CATEGORIES:
        raise ValueError('Unknown input category')
    assets = {}
    for category, paths in cfg['inputs'].items():
        if not isinstance(paths,list):
            raise ValueError(f'{category} must contain an array of paths')
        for value in paths:
            path = safe_path(root,value)
            key = path.relative_to(root).as_posix()
            if key not in assets:
                assets[key]={'path':key,'sha256':sha(path),'size':path.stat().st_size,'categories':[]}
            if category not in assets[key]['categories']:
                assets[key]['categories'].append(category)
    if not any('manuscript' in x['categories'] for x in assets.values()):
        raise ValueError('At least one manuscript input is required')
    manifest = sorted(assets.values(),key=lambda x:x['path'])
    rules, rules_hash = read_snapshot(RULES)
    out = Path(out)
    # Prepare all inputs before creating the output directory; never overwrite a prior run.
    v2 = None
    if cfg.get('writing_logic_zip'):
        archive = safe_path(root, cfg['writing_logic_zip'])
        v2 = adapter(archive)
        v2['path'] = archive.relative_to(root).as_posix()
    inventory = tex_inventory(root, manifest)
    out.mkdir(parents=True,exist_ok=False)
    frozen = {'version':'0.1.0','title':cfg['title'],'scope':cfg.get('scope','full'),
              'config_sha256':config_hash,'rules_sha256':rules_hash,'assets':manifest,'writing_logic':v2}
    dump(out/'manifest.json',frozen)
    dump(out/'inventory.json',inventory)
    categories = {c for a in manifest for c in a['categories']}
    decisions=[]
    for rule in rules:
        missing=set(rule['required_inputs'])-categories
        if rule['id'] in {'R04-04','R15-03'} and 'institution' not in categories:
            missing.add('institution')
        decisions.append({'rule_id':rule['id'],'status':'BLOCKED' if missing else 'PENDING',
                          'reason':('Missing input categories: '+', '.join(sorted(missing))) if missing else '',
                          'evidence':[],'issue_ids':[]})
    dump(out/'review.json',{'manifest_sha256':sha(out/'manifest.json'),'review_mode':'not_started',
                            'scope_note':'','decisions':decisions,'issues':[]})
    return frozen


def _validated_run(root, run):
    root,run=Path(root).resolve(strict=True),Path(run).resolve(strict=True)
    manifest, manifest_hash = read_snapshot(run/'manifest.json')
    review=read_json(run/'review.json')
    if not isinstance(review, dict):
        raise ValueError('Review must be a JSON object')
    if (not isinstance(manifest, dict) or not nonempty(manifest.get('title'))
            or not isinstance(manifest.get('assets'), list)):
        raise ValueError('Invalid manifest, prepare a new run')
    errors=[]
    catalog, rules_hash = read_snapshot(RULES)
    if manifest.get('rules_sha256') != rules_hash: errors.append('Rule set changed; prepare a new run')
    if review.get('manifest_sha256') != manifest_hash: errors.append('Manifest hash mismatch')
    rules={x['id']:x for x in catalog}

    def check_input(key, expected):
        try:
            if sha(safe_path(root,key))!=expected: errors.append(f'Input changed: {key}')
        except (OSError,ValueError) as exc: errors.append(f'Input unavailable: {key}: {exc}')

    assets = {}
    for asset in manifest['assets']:
        if (not isinstance(asset, dict) or not nonempty(asset.get('path')) or asset['path'] in assets
                or not isinstance(asset.get('categories'), list) or not asset['categories']
                or any(not nonempty(c) or c not in CATEGORIES for c in asset['categories'])):
            raise ValueError('Invalid or duplicate manifest asset, prepare a new run')
        assets[asset['path']] = asset
        check_input(asset['path'], asset.get('sha256'))
    if not any('manuscript' in a['categories'] for a in assets.values()):
        errors.append('Missing manuscript in manifest')
    archive = manifest.get('writing_logic')
    if archive is not None:
        if not isinstance(archive, dict) or not nonempty(archive.get('zip_sha256')):
            errors.append('Invalid writing logic metadata')
        elif 'path' in archive:  # Earlier manifests stored the ZIP digest alone.
            check_input(archive['path'], archive['zip_sha256'])
    text_cache={}
    def evidence_check(evidence, name, required=False):
        covered = set()
        if not isinstance(evidence,list) or (required and not evidence):
            errors.append(f'{name}: missing/invalid evidence'); return covered
        for e in evidence:
            if (not isinstance(e,dict) or not nonempty(e.get('path')) or e['path'] not in assets
                    or not nonempty(e.get('locator')) or not nonempty(e.get('excerpt'))
                    or e.get('kind') not in ('text','artifact')):
                errors.append(f'{name}: invalid evidence record'); continue
            if e['kind']=='text':
                try:
                    if e['path'] not in text_cache:
                        text_cache[e['path']]=frozen_text(root, assets[e['path']])
                    if e['excerpt'] not in text_cache[e['path']]:
                        errors.append(f'{name}: excerpt not found in {e["path"]}')
                        continue
                except (OSError,ValueError) as exc:
                    errors.append(f'{name}: unreadable text evidence: {exc}')
                    continue
            covered.update(assets[e['path']]['categories'])
        return covered
    issues={}
    raw_issues=review.get('issues')
    if not isinstance(raw_issues,list): raise ValueError('issues must be array')
    for i,issue in enumerate(raw_issues):
        if not isinstance(issue,dict): errors.append(f'Invalid issue {i}');continue
        key=issue.get('id')
        if not nonempty(key) or not re.fullmatch(r'I-[0-9]{3,}',key) or key in issues:
            errors.append(f'Duplicate/invalid issue ID: {key}');continue
        issues[key]=issue
        if (not nonempty(issue.get('rule_id')) or issue['rule_id'] not in rules
                or not nonempty(issue.get('severity')) or issue['severity'] not in SEVERITIES
                or issue.get('state') not in ('OPEN','DISPUTED')):
            errors.append(f'{key}: invalid rule, severity or state (resolution requires new run)')
        for field in ('title','location','description','impact','recommendation','retest'):
            if not nonempty(issue.get(field)): errors.append(f'{key}: missing {field}')
        evidence_check(issue.get('evidence'),key,required=True)
    decisions={}
    linked=set()
    raw_decisions=review.get('decisions')
    if not isinstance(raw_decisions,list): raise ValueError('decisions must be array')
    for d in raw_decisions:
        if not isinstance(d,dict): errors.append('Invalid decision');continue
        key=d.get('rule_id'); status=d.get('status')
        if not nonempty(key) or key not in rules or key in decisions:
            errors.append('Unknown/duplicate rule');continue
        if not nonempty(status) or status not in STATUSES:
            errors.append(f'{key}: invalid status');continue
        decisions[key]=d
        if not isinstance(d.get('reason'), str) or (status!='PENDING' and not nonempty(d['reason'])):
            errors.append(f'{key}: missing rationale')
        covered=evidence_check(d.get('evidence'),key,required=status in {'PASS','ISSUE'})
        ids=d.get('issue_ids')
        if not isinstance(ids,list) or any(not isinstance(x,str) for x in ids): errors.append(f'{key}: invalid issue_ids');continue
        if len(ids)!=len(set(ids)): errors.append(f'{key}: duplicate issue links')
        if status=='ISSUE' and not ids: errors.append(f'{key}: ISSUE requires linked issue')
        if status!='ISSUE' and ids: errors.append(f'{key}: only ISSUE can link issues')
        for i in ids:
            if i not in issues or issues[i].get('rule_id')!=key: errors.append(f'{key}: invalid issue link {i}')
            linked.add(i)
        if status=='PASS':
            needed=set(rules[key]['required_inputs'])
            if key in {'R04-04','R15-03'}: needed.add('institution')
            if needed-covered: errors.append(f'{key}: PASS lacks required evidence categories: {sorted(needed-covered)}')
    if set(rules)-set(decisions): errors.append(f'Missing decisions: {sorted(set(rules)-set(decisions))}')
    if set(issues)-linked: errors.append(f'Orphan issues: {sorted(set(issues)-linked)}')
    mode=review.get('review_mode')
    if mode not in ('not_started','single-agent','multi-agent','human-assisted'): errors.append('Invalid review_mode')
    if not isinstance(review.get('scope_note'), str): errors.append('scope_note must be a string')
    assessed=any(d.get('status') in {'PASS','ISSUE','NA'} for d in decisions.values())
    if assessed and (mode=='not_started' or not nonempty(review.get('scope_note'))): errors.append('Assessed rules require actual review mode and scope note')
    coverage=Counter(d.get('status') for d in decisions.values())
    major = [i.get('rule_id') for i in raw_issues
             if isinstance(i, dict) and i.get('severity') in ('S0','S1')]
    gates={}
    for gate in sorted({r['gate'] for r in rules.values()}):
        ids={k for k,r in rules.items() if r['gate']==gate}
        group=[decisions.get(k,{}).get('status','PENDING') for k in ids]
        if any(nonempty(key) and key in ids for key in major): state='MAJOR_ISSUE'
        elif any(x in {'PENDING','BLOCKED'} for x in group): state='INCOMPLETE'
        elif 'ISSUE' in group: state='ISSUES_FOUND'
        elif errors: state='INCOMPLETE'
        elif all(x=='NA' for x in group): state='NOT_APPLICABLE'
        else: state='REVIEW_REPORTED_CLEAR'
        gates[gate]=state
    result = {'machine_valid':not errors,'errors':errors,'coverage':dict(coverage),'total_rules':len(rules),
              'gates':gates,'major_issue_reported':bool(major),'academic_acceptance':'NOT_DETERMINED'}
    return result, review, manifest


def validate(root, run):
    return _validated_run(root, run)[0]


REPORT_LABELS = {
    'zh-CN': {
        'title': '论文评审报告 / Thesis review report', 'thesis': '论文', 'digest': '冻结清单 SHA-256',
        'mode': '评审模式', 'scope': '范围', 'unstarted': '未开始人工或 Agent 评审',
        'notice': '机器契约校验通过，不代表学术通过。未核实项不得作为已确认结论。',
        'coverage': '覆盖状态', 'gates': '门禁（仅反映已记录意见）', 'issues': '主要问题与修订建议',
        'rule': '规则', 'location': '位置', 'state': '状态', 'description': '问题', 'impact': '影响',
        'recommendation': '建议', 'retest': '复审', 'evidence': '证据',
        'none': '尚无已记录问题；不代表论文不存在问题。', 'incomplete': '未完成或阻断规则',
        'pending': '尚未审查', 'conclusion': '结论', 'verdict': '学术验收：未确定。模拟意见不能代替正式评阅。',
    },
    'en': {
        'title': 'Thesis review report', 'thesis': 'Thesis', 'digest': 'Manifest SHA-256',
        'mode': 'Review mode', 'scope': 'Scope', 'unstarted': 'No human or agent review has started.',
        'notice': 'The record passed structural validation. Academic acceptance remains undetermined. '
                  'Treat unverified findings as provisional.',
        'coverage': 'Coverage', 'gates': 'Review gates based on recorded decisions',
        'issues': 'Findings and proposed revisions', 'rule': 'Rule', 'location': 'Location',
        'state': 'State', 'description': 'Finding', 'impact': 'Impact', 'recommendation': 'Recommendation',
        'retest': 'How to verify the revision', 'evidence': 'Evidence',
        'none': 'No findings have been recorded. The thesis may still contain errors.',
        'incomplete': 'Pending or blocked checks', 'pending': 'Awaiting review',
        'conclusion': 'Conclusion',
        'verdict': 'Academic acceptance remains undetermined. Simulated feedback cannot replace formal review.',
    },
}


def report(root, run, lang='zh-CN'):
    labels = REPORT_LABELS[lang]
    run = Path(run)
    result, review, manifest = _validated_run(root, run)
    if not result['machine_valid']:
        raise ValueError('Invalid review: ' + '; '.join(result['errors']))
    separator = '：' if lang == 'zh-CN' else ': '

    def field(label, value):
        return labels[label] + separator + str(value)

    lines = ['# ' + labels['title'], '', field('thesis', manifest['title']),
             field('digest', review['manifest_sha256']), field('mode', review['review_mode']),
             field('scope', review['scope_note'] or labels['unstarted']), '',
             labels['notice'], '', '## ' + labels['coverage']]
    lines.extend(f'- {key}: {result["coverage"].get(key, 0)} / {result["total_rules"]}'
                 for key in sorted(STATUSES))
    lines.extend(['', '## ' + labels['gates']])
    lines.extend(f'- {key}: {value}' for key, value in result['gates'].items())
    lines.extend(['', '## ' + labels['issues']])
    for item in sorted(review['issues'], key=lambda x: (x['severity'], x['id'])):
        joiner = '；' if lang == 'zh-CN' else ' · '
        lines.extend(['', f"### {item['id']} · {item['severity']} · {item['title']}",
                      joiner.join([field('rule', item['rule_id']), field('location', item['location']),
                                   field('state', item['state'])])])
        lines.extend(field(key, item[key]) for key in ('description', 'impact', 'recommendation', 'retest'))
        for e in item['evidence']:
            lines.append('- ' + field('evidence', f"`{e['path']}` · {e['locator']} · {e['excerpt']}"))
    if not review['issues']:
        lines.append(labels['none'])
    lines.extend(['', '## ' + labels['incomplete']])
    for d in review['decisions']:
        if d['status'] in {'BLOCKED', 'PENDING'}:
            lines.append(f"- {d['rule_id']} ({d['status']}): {d['reason'] or labels['pending']}")
    lines.extend(['', '## ' + labels['conclusion'], labels['verdict']])
    target = 'report.en.md' if lang == 'en' else 'report.md'
    (run / target).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    fields=['id','rule_id','severity','title','location','description','impact','recommendation','retest','state','evidence']
    # Guard formula-like text when opening CSV in a spreadsheet.
    def cell(value):
        value=str(value)
        return "'"+value if value.lstrip().startswith(('=','+','-','@')) or value.startswith(('\t','\r','\n')) else value
    with (run/'issues.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for i in review['issues']:
            row={k:cell(i[k]) for k in fields if k!='evidence'}
            row['evidence']=cell(json.dumps(i['evidence'],ensure_ascii=False));writer.writerow(row)
    dump(run/'coverage.json',result)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--project',required=True);prep.add_argument('--config',required=True);prep.add_argument('--out',required=True)
    for name in ('validate','report'):
        sp=sub.add_parser(name);sp.add_argument('--project',required=True);sp.add_argument('--run',required=True)
        if name == 'report':
            sp.add_argument('--lang', choices=tuple(REPORT_LABELS), default='zh-CN',
                            help='Language of the Markdown headings and guidance. Source text stays unchanged.')
    ad=sub.add_parser('adapter');ad.add_argument('--zip',required=True);ad.add_argument('--out',required=True)
    a=p.parse_args()
    try:
        if a.command=='prepare':
            prepare(a.project,a.config,a.out);result={'prepared':str(a.out),'academic_acceptance':'NOT_DETERMINED'}
        elif a.command=='adapter':
            result=adapter(a.zip)
            if Path(a.out).exists(): raise ValueError('Adapter output already exists')
            dump(a.out,result)
        elif a.command=='validate': result=validate(a.project,a.run)
        else: result=report(a.project,a.run,a.lang)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 1 if result.get('machine_valid') is False else 0
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError,zipfile.BadZipFile) as exc:
        print(f'Error: {exc}',file=sys.stderr);return 1

if __name__=='__main__': sys.exit(main())
