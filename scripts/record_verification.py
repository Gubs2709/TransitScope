"""Record current verification only after the strict audit and browser checks pass."""
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    evidence=json.loads((ROOT/'artifacts/run_evidence.json').read_text())
    browser=json.loads((ROOT/'artifacts/browser_checks.json').read_text())
    audit=json.loads((ROOT/'artifacts/submission_audit.json').read_text())
    cases=list(ET.parse(ROOT/'artifacts/tests.xml').getroot().iter('testcase'))
    assert cases and not any(c.find(tag) is not None for c in cases for tag in ['failure','error','skipped'])
    assert evidence['spark_verified'] and browser['failed']==0 and audit['failed']==0
    url=f"https://github.com/{os.environ.get('GITHUB_REPOSITORY','JayaDatla/bigdataese')}/actions/runs/{os.environ.get('GITHUB_RUN_ID','unknown')}"
    summary=evidence['summary'];quality=evidence['quality']
    text=f'''# Weekly execution verification

Verification run: {url}

Source: seven real MBTA service dates, 8–14 May 2023; 240,771 original agency stop-event rows. Current data and tests supersede the earlier two-hour sample verification.

- {len(cases)} tests passed, zero failures and zero skips.
- Full weekly Spark execution passed reference-metric parity and wrote the query plan and partitioned Parquet.
- Live HTTP health and filtered dashboard requests succeeded.
- Chromium completed {browser['passed']} checks, including every route/date, directions, hours, reset, CSV downloads, scenarios, date bounds, missing/zero/empty/error states, keyboard controls and mobile layout.
- {audit['passed']} strict artifact audit groups passed.
- {summary['scheduled_trips']:,} exact calendar-active trip instances, {quality['accepted_rows']:,} scheduled calls and {summary['observed_calls']:,} trusted observed calls.
- {quality['unmatched_source_rows']:,} unmatched source rows remain separate; {quality['repaired_unknown_calls']:,} invalid arrival payloads remain unknown scheduled calls.

Execution artifacts: run_evidence.json, tests.xml, browser_checks.json, spark_metrics.json, submission_audit.json and screenshots. The project report and handoff ZIP are regenerated from this run. The workflow conclusion also confirms successful evidence publication; inspect that conclusion before treating a run as fully complete.

Personal contribution reports are stored only in local_reports/ on the user's laptop; that directory is ignored and excluded from project ZIPs. Instructor approval, manual acceptance, contribution confirmation, video and viva remain team actions.
'''
    (ROOT/'artifacts/VERIFICATION.md').write_text(text)
    print('Recorded current weekly verification:',url)

if __name__=='__main__':main()
