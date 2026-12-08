# Demo script — approximately 6 minutes 45 seconds

For a fresh clone, follow [the teammate guide](../TEAMMATE_GUIDE.md) first; it includes this narration and full platform-specific setup.

## Prepare before recording

Extract TransitScope or clone the repository. From the project root, with Python 3.10/3.11 and Java 11/17 installed:

```bash
python3 -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
java -version
python -m mobility.pipeline --engine spark
python -m pytest -q --junitxml=artifacts/tests.xml
python scripts/build_report.py
python -m mobility.server
```

Open http://127.0.0.1:8501. Keep this server running; open a second terminal in the same project and activate the venv. Increase the font size. Complete ACCEPTANCE.md. Optional actual screenshots: install requirements-ui.txt, run `python -m playwright install chromium`, then `python scripts/browser_check.py` and regenerate the report. Do not claim a skipped/failed Spark command passed. GitHub's latest verified artifact can supply evidence, but practise the live run locally.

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
