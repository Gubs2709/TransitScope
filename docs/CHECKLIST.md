# Submission traceability

Technical checks use current execution evidence, test XML, browser_checks.json and screenshots. A passing automatic audit does not certify instructor approval or team understanding.

| Requirement | Evidence |
|---|---|
| Business case and analytical questions | PROPOSAL.md; six planner questions |
| Functional and non-functional requirements | REQUIREMENTS.md; nine functional and six non-functional requirements |
| Real week and source traceability | Seven original daily Parquet files, CSVs, three matching GTFS archives and source hashes |
| Exact date-specific schedules | import_week.py; active calendars, exceptions, date-scoped IDs and unmatched-source quarantine |
| Raw → cleaned → curated | data/weekly; checksums, full grids, unknown repairs and atomic snapshot |
| Meaningful Spark | Typed ingestion, origin/direction/day windows, joins, SQL, reference parity and partitioned Parquet |
| Analytics and rules | Defined KPIs, editable baseline, fleet constraints and explicit wait assumptions |
| Working frontend | Available-date-only selectors, route/direction/hour filters, reset, map, charts, CSV and validated scenarios |
| Edge cases | Weekly fixture/API tests plus actual-browser missing/zero/empty/error checks |
| Operations and responsibility | RUNBOOK.md, ENGINEERING.md, AI_DISCLOSURE.md and equal team allocation |
| Project report | Data-bound 18-page PDF regenerated after verification |
| Browser evidence | Five screenshots plus detailed browser_checks.json |
| Personal report privacy | local_reports/ is ignored and excluded from project ZIPs |
| Team actions | Instructor approval, contribution confirmation, manual acceptance, video and viva remain team responsibilities |

Run `python scripts/audit_submission.py --require-spark` after processing, tests, browser checks and project report generation. Review every failed check; no success is inferred from file existence alone. Current counts come from the weekly source manifests and executed pipeline, rather than the former one-day sample.
