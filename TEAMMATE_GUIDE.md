# Group 3 teammate guide

**Project:** TransitScope weekly urban mobility reliability platform. **Team:** MUGUNTHAN T; DATLA JAYA SURYA VARMA; DARSHAN PREMRAJ; FAUSTENA S; VISHWA KARTHICK S. Detailed equal responsibilities are in docs/TEAM_CONTRIBUTIONS.md.

## Clone and run

Install Git, Python 3.10/3.11 and Java 11/17. Use Linux, macOS or Windows WSL for the complete Spark assessment. The seven daily source files and applicable schedule ZIPs are bundled; no API key or new download is needed.

```bash
git clone https://github.com/JayaDatla/bigdataese.git
cd bigdataese
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SPARK_LOCAL_IP=127.0.0.1
python -m mobility.pipeline --engine spark
python -m pytest -q --junitxml=artifacts/tests.xml
python -m mobility.server
```

Open http://127.0.0.1:8501. Leave the server running; use a second terminal for checks. Ctrl+C stops it. The first pipeline run imports the weekly source automatically; later runs verify and reuse normalized raw inputs. Do not add --generate: it is reserved for isolated synthetic exercises.

## Browser and submission verification

With the server running, activate the same environment in a second terminal:

```bash
python -m pip install -r requirements-ui.txt
python -m playwright install --with-deps chromium
python scripts/browser_check.py
python scripts/build_report.py
python scripts/audit_submission.py --require-spark
python scripts/build_zip.py
```

The full environment should run every test without a skip. Inspect actual XML and browser_checks.json instead of relying on an old fixed test count. Pipeline output must identify engine=spark, seven service dates and eight routes. Source stop-event rows total 240,771; selected trips and scheduled-grid counts are different and come from execution evidence.

## Native Windows preview

A reference preview requires only Python; use `python -m mobility.pipeline` and `python -m mobility.server`. It is labelled engine=python and does not meet the Spark requirement. For the full Java/Spark path prefer WSL rather than downloading unofficial Hadoop executables.

## Dashboard rehearsal

From/To offer only 8–14 May 2023. Try every route, both directions, a single day and a departure-hour interval. Apply changes before exporting; unapplied edits disable CSV export. Reset restores the whole week. If schedules include after-midnight origin hours, those options remain selectable. Missing reliability is Unavailable, while true zero values stay visible.

Compare scenario inputs 20, 15, 60, 4; required fleet is four and feasible. Change fleet to three for an infeasible case. Blank, fractional vehicles and out-of-range values must produce readable errors. Open definitions, inspect map tooltips and rehearse at a narrow viewport.

## Common problems

| Problem | Action |
|---|---|
| No snapshot / 503 | Run the pipeline before serving |
| Raw/source checksum mismatch | Restore the original files and investigate the edit; do not weaken validation |
| Missing PySpark | Activate the environment and install requirements.txt |
| Java gateway / NativeIO error | Check Java 11/17, SPARK_LOCAL_IP and use WSL on Windows |
| Port occupied | Use `python -m mobility.server --port 8502`; browser checks expect 8501 |
| Empty filters | Click Reset filters; zero trips does not imply zero delay |
| Unavailable date | Choose one of the listed dates; the API rejects all other service dates |
| Existing raw import refused | Rerun the pipeline to reuse raw inputs or import to a new directory |

Working outputs live in data/weekly; the original data/raw and data/source/mbta folders are retained only for regression tests. Personal reports in local_reports/ are not part of Git or submission packaging.

## 0:00 Demo preparation

The complete 6:45 narration is in [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md). Read it against current evidence and rehearse on the actual demonstration laptop. Present the problem and weekly source, substantive Spark, route/date/hour controls, CSV, scenarios, test results, limitations and shared responsibilities.

Instructor approval, manual team sign-off, video recording and individual viva remain team actions. Every member should explain calendar exceptions, date-scoped trip keys, duplicate events, unknown versus cancelled service, headway grouping and scenario assumptions.
