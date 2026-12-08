# Group 3 teammate guide — clone, run, check and present

Start here after cloning. This file has the complete setup and timed narration; you do not need files from another teammate's laptop. The historical dataset, source exports, report and screenshots are already in Git. No dataset account, API key, cloud service or new data download is needed. Internet is needed for the initial clone and dependency installation.

**Project:** TransitScope — Urban Mobility Analytics and Public Transport Reliability Platform. **Team:** MUGUNTHAN T; DATLA JAYA SURYA VARMA; DARSHAN PREMRAJ; FAUSTENA S; VISHWA KARTHICK S. Choose presenters yourselves; these speaking sections do not assign individual contributions.

## 1. Install the prerequisites once

Use **Python 3.10** (the CI-tested version), **Java JDK 17** and **Git**. Python 3.11/Java 11 are also supported by the project. Prefer the tested Linux setup or WSL on Windows for the full Spark demonstration. Spark's Hadoop/Parquet layer may need additional native libraries on Windows; if it reports winutils/NativeIO errors, use WSL instead of downloading unofficial executables.

Check these in your terminal before starting:

```bash
git --version
python3.10 --version
java -version
```

If using Python 3.11, replace `python3.10` with `python3.11` in the environment-creation command. If your `python3 --version` already reports 3.10 or 3.11, you can use `python3` instead. Java should report version 17 (or 11); reopen your terminal after installing it. Do not use a newer default Python or Java version without checking compatibility.

Windows users can run the full command block below **inside their WSL terminal** after installing Python 3.10, the venv module, Git and Java 17 there. Software installed in Windows is not necessarily installed in WSL. macOS/Linux users use their normal terminal. Install prerequisites before recording, not during the demo.

## 2. Clone and run the full project (Linux / macOS / Windows WSL)

Copy the commands in order, one line at a time. Run them in a normal working folder, not inside an existing clone.

```bash
git clone https://github.com/JayaDatla/bigdataese.git
cd bigdataese
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
java -version
export SPARK_LOCAL_IP=127.0.0.1
python -m mobility.pipeline --engine spark
python -m pytest -q --junitxml=artifacts/tests.xml
python scripts/build_report.py
python scripts/audit_submission.py --require-spark
python -m mobility.server
```

Open **http://127.0.0.1:8501** in your browser. The terminal stays occupied because it is running the server; this is normal. Leave it open during the demonstration. Stop with **Ctrl+C**. To run another command during the demo, use a second terminal, `cd` into this same clone, and run `source .venv/bin/activate` there.

Expected results:

- Pipeline finishes with **4,703 calls and 1,221 quarantined payloads**, engine `spark`.
- **18 tests pass, zero skipped** after the full dependencies are installed. Investigate any failure or skip before recording.
- Audit reports **11 passed, zero failed**, while listing five remaining human/team tasks. It does not mark your video, approval or viva complete.
- Dashboard shows **253 sample scheduled trips**, seven route rows and MBTA historical-source attribution. Blue route alone has **51 selected trips**.
- Missed-trip rate says **Unavailable**, because cancellation labels are absent. This is intentional.

**Do not add `--generate`.** That option creates synthetic exercise data; the real historical raw data is already included. A fresh clone intentionally has no `data/cleaned` or `data/curated` directory; the pipeline creates them. You do not need to run the optional source downloader or import command for normal use.

## 3. Quick preview on native Windows (no Java/Spark needed)

This starts the reference dashboard only. It is useful for reading the UI and practising narration; it does **not** demonstrate the Spark requirement. Use the full setup above in WSL for the assessment.

Open PowerShell, with Git and Python 3.10 installed:

```powershell
git clone https://github.com/JayaDatla/bigdataese.git
cd bigdataese
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m mobility.pipeline
.\.venv\Scripts\python.exe -m mobility.server
```

Use `py -3.11` if you installed 3.11. The commands call the virtual environment directly, so PowerShell activation-policy changes are unnecessary. Open http://127.0.0.1:8501. Seeing engine `python` here is correct; do not call it a Spark run. The pipeline/dashboard themselves use only the standard library. The supplied report and screenshots can be opened without installing report-generation or browser-test packages.

## 4. Run again tomorrow / get updates

You do not need to reinstall packages every time. For the full setup:

```bash
cd bigdataese
source .venv/bin/activate
python -m mobility.server
```

Your processed snapshot remains after the first run. To rerun processing or check a clean clone, use the full Spark pipeline command again. After the team publishes changes, stop the server and run `git pull --ff-only`, then rerun the pipeline. If requirements changed, run `python -m pip install -r requirements.txt` again. Keep local edits separate before pulling; never force-push over teammates' work.

## 5. Optional: capture new browser screenshots

Keep the server running in terminal one. In terminal two, from the same clone with the same venv activated:

```bash
python -m pip install -r requirements-ui.txt
python -m playwright install chromium
python scripts/browser_check.py
python scripts/build_report.py
python scripts/audit_submission.py --require-spark
python scripts/build_zip.py
```

Linux may need browser system dependencies; if Playwright asks for them, use its documented `python -m playwright install --with-deps chromium` step on your own machine, or use the existing CI-produced captures. Browser installation is optional for normal dashboard use and is not required before opening the bundled PDF.

Outputs:

| File/folder | What to show or submit |
|---|---|
| `artifacts/TransitScope_Report.pdf` | 18-page report; rebuild after your final run |
| `artifacts/tests.xml` | Your latest test results |
| `artifacts/run_evidence.json` | Engine, actual counts, runtime and quality evidence |
| `artifacts/submission_audit.json` | Checklist result and five remaining team tasks |
| `data/curated/spark_plan.txt` | Spark query plan |
| `data/curated/calls.parquet/` | Regenerated partitioned Parquet; not bundled in Git/ZIP |
| `artifacts/screenshots/` | Five actual browser captures |
| `dist/TransitScope_Group3_Submission.zip` | Generated handoff ZIP; no environment/cache files |

## 6. Common problems

| Problem | What to do |
|---|---|
| `No module named pyspark` | Activate the same venv and install requirements; confirm `python -m pip --version` points into `.venv`. |
| Java gateway fails | Check Java 11/17, the selected JAVA_HOME and localhost permissions. Try `export SPARK_LOCAL_IP=127.0.0.1`. Restricted sandboxes may prohibit sockets. |
| Windows `winutils` or `NativeIO` error | Use the WSL full-setup path. Native Windows preview can still use the Python reference engine. |
| Browser says unavailable / API says no snapshot | Run `python -m mobility.pipeline --engine spark` before starting the server. |
| Port already used | Run `python -m mobility.server --port 8502` and open http://127.0.0.1:8502. The optional browser script expects port 8501. |
| Raw checksum mismatch | Restore the original file from Git and investigate the edit; do not weaken the checksum check. `.gitattributes` preserves raw bytes on clone. |
| No data after applying filters | Reset dates to **2023-05-08**, both directions and hours 0–23. There is only one historical service date. |
| Audit says Parquet/plan missing | Run the full Spark pipeline in this clone; copied screenshots or old CI evidence do not regenerate your local files. |
| Tests say skipped | Missing PySpark causes two explicit skips. The assessment setup must run all 18 tests. |

## 7. Before recording or submitting

- Rehearse the commands on the actual demonstration laptop; inspect the report and screenshots.
- Confirm the full Spark run, all 18 tests and strict audit succeed.
- Ask the instructor to confirm proposal/dataset scope and the justified rules alternative; approval is not fabricated.
- Allocate the four responsibility areas and record actual individual contributions. Every member should read the source.
- Complete manual user acceptance in `docs/ACCEPTANCE.md`.
- Record and submit the **5–8 minute video**, plus the repository URL and PDF according to your class instructions.
- Prepare the live demo and individual viva. A script is not a substitute for understanding.

## 8. Timed video script (about 6:45)

Prepare the environment first, leave the server running and use a second activated terminal for commands. Keep the browser, `docs/RUNBOOK.md`, source/provenance, report and test file ready. Read current evidence rather than an old screenshot's runtime. If Spark takes longer than its allotted segment, show a genuine previous successful local/CI run and say where it ran.

## 0:00–0:40 — problem and product

Show overview. Say: “We are Group 3, and this is TransitScope, our Urban Mobility Analytics and Public Transport Reliability Platform. Our named user is a transport operations planner investigating unreliable routes and comparing service headways with available fleet. We use historical data provided by MassDOT and MBTA. This is an independent student application, not an official agency dashboard.”

## 0:40–1:30 — real sources and limits

Open data/source/mbta/upstream_sources.json, then DATASET_CARD.md. Say: “We pin the agency's archived GTFS and two vehicle-position partitions to a specific source commit. There are 326,267 upstream broadcasts and 30,529 distinct selected vehicle states. Exact timetable and active-calendar joins produce 253 selected trips and 4,703 scheduled calls across seven routes. These are archived samples distributed in the agency repository's tests, not a complete daily network survey.”

Say: “Arrival values are the earliest recorded STOPPED_AT timestamps. Missing detections are unknown telemetry. We cannot infer cancellations or passenger demand from this source. Unmatched stop events and implausible payloads are quarantined rather than assigned guessed schedules.”

Second terminal:

```bash
python -c "import json; d=json.load(open('artifacts/run_evidence.json')); print(json.dumps(d,indent=2))"
```

Point to the current engine, quality and counts; read actual evidence rather than memorising an old metric.

## 1:30–2:25 — pipeline and substantive Spark

Show RUNBOOK.md diagram briefly, then execute:

```bash
python -m mobility.pipeline --engine spark
python -c "from pathlib import Path; print(Path('data/curated/spark_plan.txt').read_text()[:4500])"
```

Say: “We preserve raw data and check its hashes. Spark reads a typed schema, computes actual-origin lag windows within route, direction, origin stop and service day, joins the results, aggregates SQL metrics and writes route-partitioned Parquet. Shared metrics must match the Python reference before the UI snapshot is published. The dashboard does not launch Spark for every filter.”

If processing takes longer than expected, show the preverified successful command output and explain the plan without waiting through installation.

## 2:25–3:35 — reliability investigation

Refresh browser. Point to source and engine status. Say: “Our project on-time threshold is one minute early to five minutes late. It is not an official MBTA scoring rule. Delay denominators exclude unknown calls. We show median, p90, mean, early/late share, origin headway variation, full-trip telemetry, stop coverage and unknown calls together.”

Select Blue → Apply: show 51 selected scheduled trips. Select Direction 1 → Apply. Hover a map marker; point to actual stop coordinates and chart. Change the hour bounds to 8–8, Apply, then reset to 0–23 and both directions. Click Export CSV.

Say: “Direction and departure-hour filters retain whole selected trips. Stop coordinates are real; we do not invent track geometry. The high early-call share is a reason to investigate archived schedule alignment and stop-detection semantics. These rankings do not establish official service performance or causation. Missing-trip rate remains unavailable because labels are absent.”

## 3:35–4:35 — transparent decision rules

Enter baseline 20, proposed 15, cycle 60 and fleet 4 → Compare. Say: “These are editable scenario assumptions. A 15-minute service interval with a 60-minute cycle needs ceil(60/15), or four vehicles. The selected-trip planned median headway is a separate descriptive metric, not this assumed baseline.”

Change fleet to 3 → Compare. Say: “This proposal becomes infeasible with three available vehicles. Expected wait uses headway times one plus CV squared, divided by two, assuming random arrivals and unchanged variation. We did not measure passenger waits or capacities, and we do not claim that an intervention will cause these savings.”

## 4:35–5:35 — verification

Second terminal:

```bash
python -m pytest -q
```

Show tests/test_project.py. Say: “Synthetic fixtures give us known truth for boundary and failure tests. Separate real-source tests rebuild the sample, check exact calendar joins, trace every trusted timestamp back to an original Unix timestamp, test variable trip lengths and direction filters, and verify source-labelled exports. Seven invalid actual payloads remain unknown scheduled calls. The Spark tests run parity and Parquet checks when installed; a skipped test is not success.”

Show actual CI screenshot/evidence artifact if available, clearly distinguishing that runtime from your live machine.

## 5:35–6:15 — report and responsible use

Open artifacts/TransitScope_Report.pdf and CHECKLIST.md. Say: “Our report includes business requirements, source licence/dictionary, architecture, data-quality evidence, formulas, evaluation, frontend, tests, operations and roadmap. We chose transparent rules rather than claiming a generalisable forecast from one censored morning. Agency data remains under its source terms. AI assisted implementation and documentation, and that assistance is disclosed.”

## 6:15–6:45 — limitations and close

Say: “The next step is a broader aligned archive, reconciliation of excluded trip IDs and stop-detection semantics, and genuine cancellation, demand and capacity data. Our contribution is an inspectable end-to-end platform that makes source limitations visible. Team responsibilities and individual contributions will be documented truthfully, and every member should be able to explain the major modules.”

## Viva practice

Explain why service date belongs in the trip key; why 393 captured trips become 253 matches; why the first daily origin gap is null; why opposite directions and branch origins must not share a headway window; why seven quarantined payloads still have scheduled unknown calls; why missing GPS does not prove cancellation; why sample planned headway is not full-timetable frequency; and why a two-hour sample cannot establish real predictive accuracy.
