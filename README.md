# TransitScope — Urban Mobility Reliability Platform

**Group 3 · Big Data Analytics ESE · Project 3**

TransitScope combines **seven days of real MassDOT/MBTA subway stop-event data, 8–14 May 2023**, with the three archived GTFS schedules applicable during that week. The source contains **240,771 event rows across eight routes**. Pipeline totals describe only captured trips with exact, calendar-active schedule matches; they are recomputed on every run.

Repository: https://github.com/JayaDatla/bigdataese

Start with [TEAMMATE_GUIDE.md](TEAMMATE_GUIDE.md) for setup and narration. Equal member responsibilities are in [team contributions](docs/TEAM_CONTRIBUTIONS.md).

## Run offline

Python 3.10/3.11. The reference pipeline and dashboard use only the standard library; original weekly files and archived schedule ZIPs are bundled in the repository.

```bash
python3 -m mobility.pipeline
python3 -m mobility.server
```

The first run imports the weekly sources into `data/weekly/raw`; later runs verify their hashes. Open http://127.0.0.1:8501. Ctrl+C stops the server; use `--port 8502` if necessary. The reference engine is labelled Python and does not satisfy the required Spark run.

## Full verification

Install Python 3.10/3.11, Java 11/17 and Git, then:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SPARK_LOCAL_IP=127.0.0.1
python -m mobility.pipeline --engine spark
python -m pytest -q --junitxml=artifacts/tests.xml
```

In another terminal with the same environment, start `python -m mobility.server`. Then verify the actual browser and regenerate deliverables:

```bash
python -m pip install -r requirements-ui.txt
python -m playwright install --with-deps chromium
python scripts/browser_check.py
python scripts/build_report.py
python scripts/audit_submission.py --require-spark
python scripts/build_zip.py
```

On Windows use WSL for the full Spark path. Native Windows can preview with `python -m mobility.pipeline` and `python -m mobility.server` without Java. Every test must pass with zero skips in the full assessment environment. Check current XML, `artifacts/browser_checks.json`, run evidence and CI rather than relying on old test totals.

## Dashboard behavior

Date lists contain only **8–14 May 2023**; the API also rejects unavailable or reversed dates. Route, direction and origin-hour filters affect metrics, map, charts and CSV. Hours beyond 23 are available when the selected service day's schedules run after midnight. Reset filters restores the full week. Export is disabled until edited filters are applied, and its CSV is downloaded with source attribution.

Missing values read **Unavailable**, while measured zero values remain visible. Empty selections show zero selected trips, unavailable reliability and explicit no-data charts. Scenario inputs reject blank, non-finite, out-of-range and fractional fleet values. Feasible/infeasible outcomes use editable assumptions, not measured operational improvements.

## Source and interpretation

The [MBTA LAMP public archive](https://performancedata.mbta.com/) supplies daily agency-processed subway performance files. Its `stop_timestamp` can come from a recorded VehiclePosition stop event or a TripUpdate fallback. It is not equivalent to the original raw-position-only sample. Duplicate trip/stop events are preserved in the source and reduced to the earliest non-null timestamp during normalization. Added/unmatched trips are quarantined separately. Missing detections stay unknown; no cancellation rate or passenger demand is inferred.

Original Parquet, daily CSV, three GTFS ZIPs, source index and SHA256 identities are under `data/source/mbta_week`. The normalized raw, cleaned and curated outputs are under `data/weekly`. The old two-hour sample remains under `data/source/mbta` and `data/raw` solely for regression tests. See [dataset card](docs/DATASET_CARD.md), [architecture/runbook](docs/RUNBOOK.md) and [acceptance checks](docs/ACCEPTANCE.md).

Data provided by MassDOT / MBTA under the [MassDOT Developers License Agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf). Independent student application; no agency endorsement or affiliation. Data is not relicensed as MIT/CC0. AI assistance is disclosed in [AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md).

## Modules and evidence

| Location | Purpose |
|---|---|
| `mobility/import_week.py` | Per-date GTFS/calendar matching and weekly normalization |
| `mobility/validate.py` | Checksums, schema, schedule validation and invalid-arrival repairs |
| `mobility/analytics.py`, `mobility/spark_engine.py` | Metrics, direction/origin/day windows, Spark SQL, parity and Parquet |
| `mobility/decision.py` | Fleet constraints and illustrative waiting scenarios |
| `mobility/server.py`, `web/` | Cached local API, date-safe dashboard and CSV downloads |
| `tests/`, `scripts/browser_check.py` | Regression, weekly fixtures, invalid inputs, actual controls and mobile checks |
| `artifacts/` | Execution evidence, browser results, screenshots and team project report |

To reimport without overwriting working inputs:

```bash
python -m mobility.import_week --output /tmp/transitscope-week
python -m mobility.pipeline --data-dir /tmp/transitscope-week
```

Optional online reacquisition: install `requirements-data.txt` and run `python scripts/fetch_mbta_week.py --start 2023-05-08 --output /tmp/mbta-week-source`, then import with `--source /tmp/mbta-week-source`. Normal operation needs no new download. Personal contribution reports in `local_reports/` are ignored and excluded from submission ZIPs.

Team: MUGUNTHAN T; DATLA JAYA SURYA VARMA; DARSHAN PREMRAJ; FAUSTENA S; VISHWA KARTHICK S. Instructor approval, manual team sign-off, video recording and individual viva remain team actions.
