# Runbook and architecture

```mermaid
flowchart LR
 A[Seven MBTA performance dates + archived GTFS] --> B[Original Parquet + daily CSV + GTFS ZIPs]
 B --> C[Active calendar + exact trip/stop join]
 C --> D[Immutable normalized raw + SHA256]
 D --> E[Validation + unknown-call repair]
 E --> Q[Quarantine unmatched/invalid payloads]
 E --> F[Typed Spark CSV / lag window / join / SQL]
 F --> P[Route-partitioned Parquet + parity]
 P --> J[Atomic JSON snapshot]
 J --> H[Local API / dashboard / CSV / scenarios]
```

The offline Python reference path replaces the Spark stage for exploration and is explicitly labelled. It cannot satisfy the Spark requirement. The UI uses the snapshot and never runs Spark per request. Only snapshot publication is atomic: intermediate outputs may change during a failed run. Do not run two pipelines concurrently in one directory.

## Commands

```bash
python3 -m mobility.pipeline
python3 -m mobility.server
# Open http://127.0.0.1:8501; Ctrl+C to stop.
```

For the required Spark path, install Java 11/17 and dependencies in a virtual environment, then:

```bash
python -m mobility.pipeline --engine spark
python -m pytest -q --junitxml=artifacts/tests.xml
python scripts/build_report.py
python -m mobility.server
```

To rebuild the normalized inputs from supplied source exports without overwriting raw data:

```bash
python -m mobility.import_week --output /tmp/transitscope-reimport
python -m mobility.pipeline --data-dir /tmp/transitscope-reimport
python -m mobility.server --data-dir /tmp/transitscope-reimport --port 8502
```

Optional upstream reacquisition needs internet and requirements-data.txt. Run `python scripts/fetch_mbta_week.py --start 2023-05-08 --output /tmp/mbta-week-source`, then import that directory with --source. The default offline importer uses the bundled source files and creates data/weekly/raw only if absent. Existing raw directories are never overwritten. Delete no working data simply to rerun processing; the pipeline verifies and reuses it.

The original two-hour adapter and data are retained only for regression tests. The weekly dashboard uses data/weekly/cleaned and data/weekly/curated. Spark plans and partitioned Parquet live under data/weekly/curated. Server caches refresh when the snapshot file identity changes.

## Recovery

| Failure | Action |
|---|---|
| No snapshot / HTTP 503 | Run the pipeline before serving |
| Raw checksum mismatch | Restore original raw files from Git/ZIP; investigate edits |
| Missing PySpark | Activate venv; pip install -r requirements.txt |
| Java gateway failure | Check Java 11/17 and JAVA_HOME; blocked sockets require an unrestricted runtime |
| Hostname resolution issue | Try SPARK_LOCAL_IP=127.0.0.1 before the Spark command |
| Port occupied | Stop previous server or use --port 8502 |
| Empty selection | Reset route/direction/date/hour filters; unavailable reliability is deliberate; zero selected trips remains visible |
| Unmatched schedule IDs | Review source version; never fabricate a matching schedule |
| Extreme/early delays | Review quarantine, archived timetable alignment and stop-detection semantics |

No credentials/passenger records are needed. Preserve attribution to MassDOT/MBTA and the source terms. This is an independent application without agency endorsement. Local host-only serving, allowlisted assets and escaped text are proportionate protections; do not expose the teaching server publicly.

Target hardware: four cores, 8 GB RAM; Spark local[2], four shuffle partitions. No paid services are required. Actual measured runtime is in `artifacts/run_evidence.json`. File counts and quality are data-bound, not promised SLAs. See ENGINEERING.md for scalability, testing, model limitations and roadmap.
