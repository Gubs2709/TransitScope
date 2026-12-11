# TransitScope weekly demonstration script

Prepare the environment before recording. Use the live dashboard and actual current evidence; do not read old sample totals. Target length: about 6:45.

## 0:00–0:40 Problem and scope

Introduce Group 3 and the operations planner workflow: investigate reliability, inspect missing telemetry and compare illustrative headway/fleet choices. State that this is an independent student application using MassDOT/MBTA historical data.

## 0:40–1:30 Real weekly sources

Open data/source/mbta_week/manifest.json and DATASET_CARD.md. Explain seven consecutive dates, 8–14 May 2023, 240,771 source stop-event rows, eight routes and three date-applicable archived GTFS feeds. Stop timestamps are agency-processed and may use a trip-update fallback. Repeated events use the earliest non-null timestamp; unmatched added trips are quarantined. Missing observations do not establish cancellations.

## 1:30–2:25 Pipeline and Spark

Show the runbook diagram and execute `python -m mobility.pipeline --engine spark`. Explain per-date calendar-active exact joins, date-prefixed trip identifiers, validation, unknown-call retention, direction/origin/day lag windows, SQL aggregates, Parquet and parity with the independent Python engine. Show data/weekly/curated/spark_plan.txt and current run_evidence.json. If using CI evidence, identify the actual run instead of presenting it as a live local run.

## 2:25–3:40 Dashboard controls

Show the full-week totals and all seven daily chart bars. The From/To lists offer only the seven dates with data. Select Blue and Apply; select direction 1 and Apply. Choose one valid day, then a departure-hour interval, applying each change. Hover a stop marker. Download CSV and show its source label. Click Reset filters. Explain that zero values remain visible and unavailable reliability is distinct from zero reliability.

## 3:40–4:35 Scenario comparison

Use baseline 20, proposed 15, cycle 60 and fleet 4. Compare: required fleet is ceil(60/15)=4, so the proposal is feasible under the assumptions. Change fleet to 3 and compare: infeasible. Explain that expected wait is a model assumption using headway variation, not measured passenger waits or a causal improvement. Show that blank or fractional vehicle values are rejected.

## 4:35–5:35 Verification and edge cases

Run `python -m pytest -q`. Open artifacts/browser_checks.json to show real-control and deterministic edge-state checks: routes, directions, all dates, hour ranges, reset, CSV downloads, scenario bounds, missing values, true zeros, empty charts, request errors and mobile layout. Show actual browser screenshots. A skipped Spark test is not Spark verification.

## 5:35–6:15 Report and responsible use

Open the regenerated project PDF. Explain source licence, exact joins, metric denominators, unknown telemetry, no cancellation labels and historical selection limits. AI assistance in implementation and documentation is disclosed. Team responsibilities are split equally in TEAM_CONTRIBUTIONS.md; every member reviews their actual contribution.

## 6:15–6:45 Limitations and next steps

One historical week supports weekday/weekend exploration but not seasonal generalisation or a validated forecast. Future work needs broader aligned history, source-semantics review, cancellation reconciliation and genuine demand/capacity data. Close with the inspectable pipeline and the practical importance of keeping missing data visible.
