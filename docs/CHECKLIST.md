# Submission traceability — 50 marks

Implemented means source/documents exist. Verified means execution evidence exists. Pending means the runtime or team action has not yet been established. Check the latest GitHub Actions result and artifacts for external verification; this checklist does not invent marks or approvals.

| Handbook requirement | Evidence and status |
|---|---|
| Business case, named user, scope/non-goals | PROPOSAL.md; implemented |
| At least 6 functional + 4 non-functional requirements, stories and criteria | REQUIREMENTS.md: 9 functional, 6 non-functional; implemented |
| Credible dataset, licence, dictionary, bias | DATASET_CARD.md; pinned MassDOT/MBTA archive exports, Git blob/raw hashes and source terms; verified import |
| GTFS combined with movements | Real archived routes/stops/trips/stop_times/calendar and recorded vehicle states; exact active-service joins verified |
| Raw → cleaned → curated pipeline | Immutable source/raw, cleaned calls/quarantine, grouped outputs and atomic UI snapshot; Python path verified |
| Timestamp, route ID, sequence, coordinates, missing calls | Validations and variable-length schedule tests; unmatched payloads quarantined, unknown calls preserved |
| Meaningful Spark | Typed ingestion, direction/origin/day lag window, join, SQL, Parquet and reference parity; verified in GitHub Actions run 48085338944; local sandbox remains socket-restricted |
| At least 8 KPIs and 5 questions | 13 displayed cards, defined additional metrics and six analytical questions; reference calculations verified |
| Baseline and ML/decision component | Editable baseline/proposal fleet and wait arithmetic; rules justified by short censored sample; tested |
| Map/dashboard, ranking, hotspots, route/time filters | Local UI, route/direction/date/hour filters, stop coordinates and temporal charts; handlers, real HTTP and automated browser checks verified in CI; manual user acceptance remains a team action |
| Schedule scenario comparison | Integer fleet feasibility and waiting assumptions; tested feasible/infeasible cases |
| No passenger inference or official city fabrication | Source/scenario labels, unavailable cancellation rate, independent-app attribution and documented limits |
| Coordinate system and map/missing-data limitations | WGS84, service timezone, no invented track geometry; DATASET_CARD.md and UI |
| Unit, data-quality and pipeline-to-UI integration tests | tests/test_project.py; 16 passed, 2 explicit Spark skips locally; 18 tests passed in CI, including both Spark paths |
| User acceptance scenarios | ACCEPTANCE.md and optional browser_check.py; team sign-off pending |
| Architecture, runbook, privacy, failure modes, cost/roadmap | RUNBOOK.md, ENGINEERING.md and native report diagram; implemented |
| Reproducible local setup and dependencies | README, pinned requirements, included source exports and reacquisition script |
| Git repository | https://github.com/JayaDatla/bigdataese ; code/evidence publication tracked by actual commits |
| 15–20 page report | artifacts/TransitScope_Report.pdf; data-bound generation, page count checked |
| Actual UI screenshots | Optional browser check creates screenshots; five actual captures included from successful CI browser run |
| 5–8 minute video | DEMO_SCRIPT.md supplies approximately 6:45 narration and commands; recording remains team task |
| Live demonstration / individual viva | Commands, reading order and prompts supplied; team presentation/understanding pending |
| Four responsibility areas and individual contributions | Areas named in proposal; assignments intentionally deferred by user |
| Proposal gate | Prepared for instructor review; retrospective approval not claimed |
| AI disclosure | AI_DISCLOSURE.md; source data is not AI-generated, code/documentation assistance disclosed |

External verification: https://github.com/JayaDatla/bigdataese/actions/runs/48085338944 — full Spark pipeline, 18 tests, HTTP and browser checks succeeded. See artifacts/VERIFICATION.md.

## Executable handoff audit

Run from a fresh clone after the full Spark pipeline and test commands in [TEAMMATE_GUIDE.md](../TEAMMATE_GUIDE.md):

```bash
python scripts/audit_submission.py --require-spark
```

The audit checks 11 technical groups: deliverable files; requirement/question counts; source checksums and licences; raw validation/quality; computed KPIs; baseline/rules arithmetic; current UI snapshot; test XML; regenerated Spark files; report length/screenshots; and operations/teammate instructions. It writes `artifacts/submission_audit.json` and exits nonzero on technical failure. Source identity and counts, not merely file existence, are checked where applicable.

The local artifact audit passed all 11 groups. The strict CI audit reruns after Spark, tests and actual browser checks on a clean checkout. A passing audit **does not** approve the proposal or count the script as a recorded video. The following five team tasks remain:

- Instructor approval of the proposal, historical dataset scope and justified rules component.
- Allocate the four responsibility areas and record actual individual contributions.
- Complete manual acceptance and rehearse on the presentation laptop.
- Record and submit the 5–8 minute video.
- Deliver the live demonstration and prepare every member for individual viva.

## Rubric mapping

| Marks | Dimension | Evidence |
|---|---|---|
| 5 | Business understanding and requirements | Proposal, requirements, questions and KPI definitions |
| 5 | Sourcing, profiling and quality | Agency source, provenance, licence, dictionary, actual quality audit |
| 10 | Engineering and Big Data | Exact joins, pipeline, Spark code, plan/Parquet after verified run |
| 10 | Analytics and ML/decision | Sample metrics, baseline/rules, honest evaluation and model-suitability reasoning |
| 7 | Frontend and usability | Local decision workflow, map, filters, scenarios and export |
| 5 | Testing/reliability/responsible use | Known-value and actual-source tests, failure recovery, limitations |
| 8 | Demo/report/individual viva | Report, screenshots when verified, script; actual team performance |

The dataset is a limited morning archive, not an official performance survey. Complete proposal approval, team contribution allocation, manual review, recording and viva preparation before submission. No full marks or automatic acceptance is promised.
