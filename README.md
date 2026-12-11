# TransitScope — Urban Mobility Reliability Platform

**Group 3 · Big Data Analytics ESE · Project 3**

**Teammates: start with [TEAMMATE_GUIDE.md](TEAMMATE_GUIDE.md) for clone-to-demo commands, Windows/WSL setup, troubleshooting and the complete timed narration.**

A local operations-planner application combining **MassDOT / MBTA archived GTFS schedules and GTFS-Realtime vehicle positions**. Inspect route/direction reliability, stop hotspots, telemetry gaps and headway/fleet scenarios. The default data is externally sourced historical data; the synthetic generator is isolated to tests and optional exercises.

## Run offline

Python 3.10/3.11. No pip dependencies for the reference pipeline or dashboard; source exports and normalized raw records are bundled.

```bash
python3 -m mobility.pipeline
python3 -m mobility.server
```

Open **http://127.0.0.1:8501**. Use `python` on Windows. Run from this folder; Ctrl+C stops the server. `start_windows.bat` and `scripts/run_local.sh` provide the same steps. Use `--port 8502` if necessary.

## Required Spark run

The Python reference engine is for offline exploration and **does not satisfy the Spark requirement**. Install Java 11/17 and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
java -version
python -m mobility.pipeline --engine spark
python -m pytest -q --junitxml=artifacts/tests.xml
python scripts/build_report.py
python scripts/audit_submission.py --require-spark
python -m mobility.server
```

Spark performs typed ingestion, direction/origin/day lag windows, relational joins, SQL percentiles/metrics and route-partitioned Parquet output. Shared results must match the independent reference implementation before publication. Inspect `data/curated/spark_plan.txt`, `data/curated/calls.parquet`, `artifacts/spark_metrics.json` and `artifacts/run_evidence.json`. A selected Spark run never silently falls back.

## Data and honest interpretation

The pinned [MBTA LAMP archive](https://github.com/mbta/lamp/tree/88a4ad2bf79b23b1f951eb9921f91edd16937758/tests/test_files/SPRINGBOARD) supplies two vehicle-position hourly partitions and matching archived GTFS tables. Upstream broadcasts: **326,267**; unique selected rail states: **30,529**; captured trip IDs: **393**; exact calendar-active trip matches: **253**. The clean schedule grid has **4,703 calls across seven routes and 221 stops**. Dates: **8 May 2023**, approximately one morning, not an agency-wide survey.

Arrival values come from the earliest recorded STOPPED_AT timestamp for each trip/stop and are **stop-detection proxies**. No arrival delays are generated. The source files are archived samples published in the agency repository's tests; limited coverage, possible upstream curation, capture censoring and schedule mismatches are disclosed. Cancellation labels are unavailable. **Missing telemetry is not a cancellation**, and missed-trip rate stays unavailable.

The importer quarantines **1,214 unmatched stop events**. Validation also quarantines **seven implausible arrival payloads**, keeping their scheduled calls as unknown. Cleaned counts and quarantine payload counts therefore overlap in seven repaired cases. Source URLs/Git blob identities, normalized raw hashes, field definitions and all formulas are in [the dataset card](docs/DATASET_CARD.md).

Data provided by **MassDOT / MBTA** under the [MassDOT Developers License Agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf). Independent student application; no endorsement, logos or affiliation. Agency data is not relicensed as MIT/CC0.

## Modules

| Location | Responsibility |
|---|---|
| `mobility/import_mbta.py` | Exact historical GTFS/calendar join and observed timestamp normalization |
| `mobility/validate.py` | Checksums, schema/relational validation, quarantine and unknown repairs |
| `mobility/analytics.py` | KPI definitions, direction/branch-safe headways and grouping |
| `mobility/spark_engine.py` | Required Spark window, join, SQL, parity outputs and Parquet |
| `mobility/decision.py` | Editable baseline/proposal fleet and waiting assumptions |
| `mobility/pipeline.py` | Logging, orchestration and atomic UI snapshot |
| `mobility/server.py`, `web/` | Local read-only API and responsive dashboard |
| `tests/` | Known-value synthetic tests and real-source traceability/integration tests |
| `docs/` | Proposal, requirements, source card, architecture, runbook, rubric and demo |
| `scripts/build_report.py` | Data-bound 18-page report generation |
| `scripts/browser_check.py` | Optional real-browser checks/screenshots |

The studio's baseline/proposed headways and cycle time are **assumptions**, not measured improvements or operational instructions. The selected-trip scheduled median interval is shown separately. One censored morning does not justify a generalisable delay model; the project uses justified descriptive/rules analytics rather than invented predictive accuracy. GPS is not used to infer passengers or demand.

## Reproduce inputs and verification

```bash
python -m mobility.import_mbta --output /tmp/transitscope-reimport
python -m mobility.pipeline --data-dir /tmp/transitscope-reimport
python -m pytest -q
```

Optional upstream reacquisition (internet and PyArrow required; choose a new output directory):

```bash
python -m pip install -r requirements-data.txt
python scripts/fetch_mbta.py --output /tmp/mbta-exports
python -m mobility.import_mbta --source /tmp/mbta-exports --output /tmp/mbta-rebuilt
```

For optional browser checks, start the server in another terminal, install `requirements-ui.txt`, run `python -m playwright install chromium`, then `python scripts/browser_check.py`. Regenerate the report afterward to include actual screenshots. GitHub Actions runs tests, Spark, HTTP/browser checks and report generation; download its `submission-evidence` artifact for the latest outputs.

**External verification passed:** [GitHub Actions run](https://github.com/JayaDatla/bigdataese/actions/runs/48085338944) — **18 tests passed**, full Spark pipeline, real HTTP checks and actual browser screenshots. The ZIP/report contain this verified evidence.

Local sandbox verification: **16 tests passed, two Spark tests skipped**. The sandbox denies listening sockets and Spark's Java gateway; actual Spark/browser results must come from an unrestricted laptop or CI. See [the submission checklist](docs/CHECKLIST.md). The report generation reads evidence rather than inventing success.

Team: MUGUNTHAN T; DATLA JAYA SURYA VARMA; DARSHAN PREMRAJ; FAUSTENA S; VISHWA KARTHICK S. The [team contributions and work allocation](docs/TEAM_CONTRIBUTIONS.md) assigns an equal 20% share to each member for team review. Instructor approval, video recording and viva remain team actions. AI assistance is disclosed in `docs/AI_DISCLOSURE.md`. The roughly 6:45 video narration and exact commands are in **`docs/DEMO_SCRIPT.md`**.
