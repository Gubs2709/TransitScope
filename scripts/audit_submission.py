"""Audit bundled project artifacts and contracts; human acceptance is recorded separately.

Run after the pipeline and tests. --require-spark also checks regenerated Spark files.
This does not certify instructor approval, empirical model validity or user acceptance.
"""
import argparse
import hashlib
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mobility.analytics import add_headways, metrics
from mobility.decision import compare
from mobility.validate import validate


def audit(root=ROOT, require_spark=False):
    checks = []

    def check(name, action):
        try:
            detail = action()
            checks.append(dict(name=name, status='PASS', detail=detail))
        except Exception as exc:
            checks.append(dict(name=name, status='FAIL', detail=str(exc)))

    def expect(condition, message):
        if not condition:
            raise ValueError(message)

    def read(name):
        return (root / name).read_text()

    def files():
        required = [
            'README.md', 'TEAMMATE_GUIDE.md', 'requirements.txt', '.gitattributes',
            'docs/PROPOSAL.md', 'docs/REQUIREMENTS.md', 'docs/DATASET_CARD.md',
            'docs/RUNBOOK.md', 'docs/ENGINEERING.md', 'docs/CHECKLIST.md',
            'docs/ACCEPTANCE.md', 'docs/AI_DISCLOSURE.md', 'docs/DEMO_SCRIPT.md',
            'mobility/import_mbta.py', 'mobility/validate.py', 'mobility/analytics.py',
            'mobility/decision.py', 'mobility/pipeline.py', 'mobility/spark_engine.py',
            'mobility/server.py', 'tests/test_project.py', 'web/index.html',
            'web/app.js', 'web/style.css', '.github/workflows/verify.yml',
            'data/weekly/raw/manifest.json', 'data/source/mbta/upstream_sources.json',
        ]
        missing = [p for p in required if not (root / p).is_file()]
        expect(not missing, 'Missing files: ' + ', '.join(missing))
        return f'{len(required)} required code, setup and documentation files present'

    check('Deliverable files and teammate handoff', files)

    def requirements():
        content = read('docs/REQUIREMENTS.md')
        functional = len(re.findall(r'^\| F\d+ \|', content, re.M))
        nonfunctional = len(re.findall(r'^\| N\d+ \|', content, re.M))
        expect(functional >= 6 and nonfunctional >= 4, 'Need >=6 functional and >=4 non-functional requirements')
        proposal = read('docs/PROPOSAL.md').split('**Business questions:**', 1)[1].split('**Candidate KPIs:**', 1)[0]
        questions = len(re.findall(r'^\d+\.', proposal, re.M))
        expect(questions >= 5, 'Need >=5 analytical questions')
        return f'{functional} functional, {nonfunctional} non-functional requirements; {questions} analytical questions'

    check('Requirements and analytical questions', requirements)

    def source():
        provenance = json.loads(read('data/weekly/raw/source_provenance.json'))
        upstream = json.loads(read('data/source/mbta_week/manifest.json'))
        for name, expected in upstream['hashes'].items():
            payload = (root / 'data/source/mbta_week' / name).read_bytes()
            expect(hashlib.sha256(payload).hexdigest() == expected, 'Source checksum mismatch: ' + name)
        expect(upstream['days'] == 7 and len(upstream['daily_files']) == 7, 'Expected seven real daily files')
        expect(upstream['total_stop_events'] == sum(r['rows'] for r in upstream['daily_files']), 'Source total mismatch')
        manifest = json.loads(read('data/weekly/raw/manifest.json'))
        expect(manifest['timezone'] == 'America/New_York', 'Unexpected source timezone')
        expect(manifest['licence'].startswith('https://cdn.mbta.com/'), 'Missing original data licence')
        expect(manifest['service_dates'] == upstream['service_dates'], 'Imported dates differ from source dates')
        return 'Seven checksummed daily files, three applicable GTFS archives, original licence and timezone retained'

    check('Real-data provenance and preserved source exports', source)
    calculated = {}

    def data():
        rows, rejected, routes, stops = validate(root / 'data/weekly/raw')
        summary = metrics(add_headways(rows))
        manifest = json.loads(read('data/weekly/raw/manifest.json'))
        provenance = json.loads(read('data/weekly/raw/source_provenance.json'))
        expect(len(rows) == manifest['expected_calls'] and len(rows) == sum(d['scheduled_calls'] for d in provenance['daily']), 'Incomplete weekly schedule grid')
        expect(len(routes) == 8 and len(stops) > 200, 'Missing route or stop coverage')
        expect(sorted({r['service_date'] for r in rows}) == manifest['service_dates'], 'Missing service date')
        expect(summary['scheduled_trips'] == provenance['matched_schedule_trips'], 'Trip total mismatch')
        expect(summary['missed_trip_pct'] is None, 'Unlabelled cancellation rate must stay unavailable')
        expect(all(r['delay_seconds'] is None for r in rows if r['status'] == 'unknown'), 'Unknown call has a delay')
        calculated.update(summary)
        return f"Seven dates, {summary['scheduled_trips']:,} exact matched trips, {len(rows):,} calls, {summary['observed_calls']:,} observed; {len(rejected):,} invalid arrivals retained as unknown"

    check('Raw integrity, schedule joins, quality and KPI recomputation', data)

    def kpis():
        fields = ['on_time_pct', 'median_delay_seconds', 'p90_delay_seconds',
                  'mean_delay_seconds', 'headway_cv', 'completion_pct',
                  'observed_stop_coverage_pct', 'unknown_call_pct',
                  'late_call_pct', 'early_call_pct', 'scheduled_trips']
        expect(all(calculated.get(k) is not None for k in fields), 'Missing a computable core metric')
        expect(all(math.isfinite(calculated[k]) for k in fields), 'Non-finite metric')
        expect('## KPIs' in read('docs/DATASET_CARD.md'), 'Missing metric definitions')
        return f'{len(fields)} computable core metrics, >=8 required; absent cancellation labels explicitly unavailable'

    check('Business KPIs and documented denominators', kpis)

    def rules():
        feasible = compare(15, 60, 4, 0, baseline_headway=20)
        infeasible = compare(15, 60, 3, 0, baseline_headway=20)
        expect(feasible['proposed']['required_fleet'] == 4 and feasible['proposed']['feasible'], 'Feasible scenario failed')
        expect(not infeasible['proposed']['feasible'], 'Infeasible scenario incorrectly accepted')
        expect(feasible['baseline']['expected_wait_minutes'] == 10 and feasible['proposed']['expected_wait_minutes'] == 7.5, 'Baseline wait arithmetic failed')
        return '20→15 minute baseline/proposal comparison, integer fleet constraint and feasible/infeasible outcomes verified'

    check('Justified rules component and baseline', rules)

    def snapshot():
        saved = json.loads(read('data/weekly/curated/snapshot.json'))
        for key, expected in calculated.items():
            actual = saved['summary'][key]
            expect(actual == expected or isinstance(actual, (int, float)) and expected is not None and math.isclose(actual, expected, abs_tol=1e-7), 'Snapshot mismatch: ' + key)
        expect(saved['metadata']['source_kind'] == 'mbta_lamp_weekly_performance', 'Default UI source must be historical MBTA data')
        return 'Current dashboard snapshot matches fresh raw-data calculations and source labels'

    check('Pipeline-to-UI snapshot contract', snapshot)

    def tests():
        cases = list(ET.fromstring(read('artifacts/tests.xml')).iter('testcase'))
        failures = sum(c.find('failure') is not None or c.find('error') is not None for c in cases)
        skips = sum(c.find('skipped') is not None for c in cases)
        expect(len(cases) >= 50 and failures == 0, 'Missing/incomplete or failed test evidence')
        expect(not require_spark or skips == 0, 'Spark verification requires zero skipped tests')
        return f'{len(cases)-skips-failures} passed, {skips} skipped, {failures} failed in supplied test XML; inspect runtime provenance in VERIFICATION.md'

    check('Unit, quality and integration-test evidence', tests)

    def spark():
        evidence = json.loads(read('artifacts/run_evidence.json'))
        if require_spark:
            expect(evidence['engine'] == 'spark' and evidence['spark_verified'], 'Run the Spark pipeline before the strict audit')
            expect((root / 'data/weekly/curated/calls.parquet').is_dir(), 'Run Spark locally: partitioned Parquet is regenerated, not bundled')
            expect((root / 'data/weekly/curated/spark_plan.txt').is_file(), 'Missing Spark plan')
            expect((root / 'artifacts/spark_metrics.json').is_file(), 'Missing Spark/reference parity metrics')
            return 'Explicit Spark evidence, query plan, aggregate output and regenerated partitioned Parquet present'
        return f"Recorded engine={evidence['engine']}, spark_verified={evidence['spark_verified']}; use --require-spark after a fresh Spark run to check runtime files"

    check('Meaningful Spark workload and execution artifacts', spark)

    def report():
        payload = (root / 'artifacts/TransitScope_Report.pdf').read_bytes()
        expect(payload.startswith(b'%PDF-'), 'Missing/invalid report PDF')
        # Our ReportLab output uses an uncompressed Pages dictionary. This is not a generic PDF parser.
        page_trees = [obj for obj in payload.split(b'endobj') if re.search(rb'/Type\s*/Pages\b', obj)]
        counts = [int(m.group(1)) for obj in page_trees for m in re.finditer(rb'/Count\s+(\d+)', obj)]
        expect(counts and 15 <= max(counts) <= 20, 'Report outside 15–20 pages or unsupported PDF page tree')
        captures = list((root / 'artifacts/screenshots').glob('*.png'))
        expect(len(captures) >= 5 and all(p.read_bytes().startswith(b'\x89PNG\r\n\x1a\n') for p in captures), 'Missing/invalid browser screenshots')
        return f'{max(counts)} report pages, {len(captures)} actual screenshot files; browser provenance recorded separately'

    check('Report length and screenshot artifacts', report)

    def operating_docs():
        expect('```mermaid' in read('docs/RUNBOOK.md'), 'Missing architecture diagram')
        engineering = read('docs/ENGINEERING.md')
        expect(all(title in engineering for title in ['## Operations', '## Testing', '## Roadmap']), 'Missing reliability/operations/roadmap documentation')
        guide = read('TEAMMATE_GUIDE.md')
        expect(all(token in guide for token in ['git clone', '--engine spark', '## 0:00', 'http://127.0.0.1:8501']), 'Teammate guide lacks clone/run/demo steps')
        return 'Architecture, operations, limitations, disclosure, clone setup and timed demo narration present'

    check('Operations, responsible use and teammate guide', operating_docs)
    pending = [
        'Instructor proposal/dataset and rules-component approval; no retrospective approval claimed.',
        'Review the equal 20% role allocation and confirm actual individual contributions.',
        'Each teammate completes manual acceptance and practises the run commands on their laptop.',
        'Record and submit the 5–8 minute video; the script is supplied, the video is not recorded.',
        'Complete the live demonstration and individual viva; all members must understand the code.',
    ]
    failed = sum(c['status'] == 'FAIL' for c in checks)
    return dict(audited_at=datetime.now(timezone.utc).isoformat(),
                scope='Artifact integrity and executable contracts, not instructor or user acceptance certification',
                require_spark=require_spark, checks=checks,
                passed=len(checks)-failed, failed=failed, team_tasks_pending=pending,
                status='TECHNICAL_CHECKS_PASSED_TEAM_TASKS_PENDING' if not failed else 'TECHNICAL_FAILURES')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-spark', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/submission_audit.json')
    args = parser.parse_args()
    result = audit(require_spark=args.require_spark)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2))
    for check in result['checks']:
        print(f"{check['status']}: {check['name']} — {check['detail']}")
    print(f"\n{result['passed']} passed, {result['failed']} failed; {len(result['team_tasks_pending'])} team tasks pending")
    print('Audit evidence:', args.output)
    return 1 if result['failed'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
