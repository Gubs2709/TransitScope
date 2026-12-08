# Runbook and architecture

```mermaid
flowchart LR
 A[Pinned MBTA GTFS + GTFS-RT archive] --> B[Bundled source CSV exports]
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
python -m mobility.import_mbta --output /tmp/transitscope-reimport
python -m mobility.pipeline --data-dir /tmp/transitscope-reimport
python -m mobility.server --data-dir /tmp/transitscope-reimport --port 8502
```

Optional upstream reacquisition requires internet and `requirements-data.txt` (PyArrow); normal execution does not. Run `python scripts/fetch_mbta.py --output /tmp/mbta-new-exports`, then import that directory. Each downloaded binary must match its pinned Git blob SHA. The original acquisition here used GitHub connector downloads and a local Java Parquet-to-CSV reader because shell downloads were blocked. The optional Python downloader applies the same selection and field conversion.

## Recovery

| Failure | Action |
|---|---|
| No snapshot / HTTP 503 | Run the pipeline before serving |
| Raw checksum mismatch | Restore original raw files from Git/ZIP; investigate edits |
| Missing PySpark | Activate venv; pip install -r requirements.txt |
| Java gateway failure | Check Java 11/17 and JAVA_HOME; blocked sockets require an unrestricted runtime |
| Hostname resolution issue | Try SPARK_LOCAL_IP=127.0.0.1 before the Spark command |
| Port occupied | Stop previous server or use --port 8502 |
| Empty selection | Reset route/direction/date/hour filters; N/A is deliberate |
| Unmatched schedule IDs | Review source version; never fabricate a matching schedule |
| Extreme/early delays | Review quarantine, archived timetable alignment and stop-detection semantics |

No credentials/passenger records are needed. Preserve attribution to MassDOT/MBTA and the source terms. This is an independent application without agency endorsement. Local host-only serving, allowlisted assets and escaped text are proportionate protections; do not expose the teaching server publicly.

Target hardware: four cores, 8 GB RAM; Spark local[2], four shuffle partitions. No paid services are required. Actual measured runtime is in `artifacts/run_evidence.json`. File counts and quality are data-bound, not promised SLAs. See ENGINEERING.md for scalability, testing, model limitations and roadmap.
