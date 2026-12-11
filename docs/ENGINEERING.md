# Engineering notes

## Data quality

The importer reads preserved public-source exports, checks the active GTFS service calendar and joins exact trip/stop IDs. It builds the scheduled-call grid only for captured trips with matching schedules. This sample-selection rule is visible in the dataset card; the grid does not represent all daily service. Original vehicle timestamps remain available in source CSV for audit.

Validation verifies raw SHA256, unique identifiers, coordinates, ordered stop sequences, departure-after-arrival and observation status consistency. Matched records gain both original sequence and normalized rank, expected trip stop count, origin departure hour and direction. Trip length is derived from the schedule rather than hardcoded. All stored local wall times use the manifest timezone.

Unknown telemetry is retained and excluded from delay calculations. The source supplies no cancellation labels; missed-trip rate stays null. Unmatched detected stops are quarantined rather than joined to guessed timetables. Delay payloads outside -3,600 to +14,400 seconds are quarantined while their scheduled calls remain unknown, preserving denominators. This policy is conservative: an extreme true disruption could also be excluded and needs manual review.

The weekly importer selects the applicable GTFS ZIP for each of seven dates, checks active calendars, and prefixes trip identifiers with service date. Duplicates use the earliest non-null agency event timestamp; unmatched source events are preserved separately. Full grid, observed/unknown and invalid-payload counts come from current run evidence. If static data or checksums fail, the prior successful UI snapshot remains unchanged.

## Spark

The mandatory Spark path explicitly reads typed cleaned CSV, selects observed origins and computes a lag window partitioned by route, direction, origin stop and service date. Sorting actual arrivals allows observed gap/bunching inspection while preventing cross-direction, cross-branch or overnight gaps. It left-joins the headways to the full call table and computes grouped Spark SQL counts, on-time proportions, continuous median/p90 delay, population headway CV and cancellation rate only where labels exist.

The result is compared against the reference Python implementation for shared metrics. Identifiers/counts are exact; numeric tolerance is 1e-7. A mismatch fails before snapshot publication. Joined calls are written to route-partitioned Parquet, and the logical/physical query plan is saved. The UI reads a stable JSON snapshot and does not start Spark per filter request.

PySpark 3.5.3 is pinned with Java 11/17 and Python 3.10/3.11. Local[2] and four shuffle partitions are laptop-friendly. The source contains 240,771 agency stop-event rows; the assessment workload executes over the full exact-matched weekly schedule grid, including unknown stops. The project does not claim that a local Spark run is faster than Python on this small subset. Broader archives can use the same relational/window approach with larger partitions.

Run `python -m mobility.pipeline --engine spark`; inspect `data/weekly/curated/spark_plan.txt`, `data/weekly/curated/calls.parquet` and `artifacts/spark_metrics.json`. The selected engine never silently falls back. Local sandbox sockets are blocked, so local verification is separate from an unrestricted laptop or GitHub Actions run.

## Decision

The decision studio uses an editable baseline and proposal, with common assumed cycle time, available fleet and headway CV. Required fleet is ceil(cycle minutes / headway minutes). With a 60-minute cycle, a 20-minute baseline needs three vehicles and a 15-minute proposal needs four. The proposed service is infeasible with three available vehicles. The baseline is an assumption, not a claim about the actual MBTA timetable; the selected-trip scheduled median interval is shown separately.

An illustrative renewal waiting equation is E[wait] = headway × (1 + CV²) / 2. It assumes random passenger arrivals, independent intervals, fixed cycle time and unchanged variation. No passenger waiting times, capacities, driver constraints or congestion feedback were measured. Results are scenario estimates, not causal service improvements or operational dispatch instructions.

The rules component is chosen instead of ML because one historical week with source-selection and schedule-matching limitations cannot establish generalisable delay prediction. Although observed stop-detection labels exist, they are insufficient for a credible temporal model comparison. The handbook permits a justified rules/optimisation alternative. Tests evaluate baseline arithmetic, integer fleet constraints, bounds and infeasible/feasible examples; no accuracy metric is invented.

Future predictive evaluation requires representative measured history, a chronological holdout, a naive baseline, point-in-time features and route/direction error analysis. Actual future arrivals and post-event cancellation data must not enter pre-trip predictors. Interventions require operational validation, not merely lower arithmetic expected wait.

## Application

A local operations planner starts with provenance, snapshot engine/time and reliability/completeness cards. Route, GTFS direction, date and origin departure-hour filters update ranking, stop map, temporal charts and CSV export. All stops of a selected trip stay together to preserve completion denominators. Date selectors contain only available service dates, and the server rejects invalid or reversed date ranges. Empty selections show unavailable reliability while retaining visible zero trip counts. Reset restores the complete week; export is disabled for unapplied filter edits.

The browser uses local HTML/CSS/JavaScript and SVG, with no external CDN or map tiles. Stop markers use actual WGS84 coordinates. No road or track geometry is invented, and marker hover shows stop name, delay and observed-call count. The map is an exploratory view rather than an agency map or population-access measurement.

The studio separates observed historical metrics from editable baseline/proposal estimates. It warns when the fleet is insufficient, shows the waiting assumptions, and keeps missing cancellation labels unavailable. Filtered CSV exports download with historical source provenance. Scenario inputs reject blank, non-finite, out-of-range and fractional fleet values. Details explain quality counts and the sample's selection/censoring limitations, including high early-call share requiring schedule-alignment investigation.

The server binds to localhost and serves only allowlisted assets and read-only endpoints. Native labelled controls, keyboard focus indicators, status/error regions and responsive grids support basic usability. Real browser screenshots and acceptance checks are produced by the optional browser verification script in a socket-enabled environment; source inspection or in-memory tests alone do not certify rendering.

## Testing

Synthetic fixtures remain isolated in tests to provide known truth for thresholds, duplicate/orphan cases, headway boundaries and failures. They are not mixed into the default historical dashboard. The suite verifies GTFS after-midnight parsing, reproducible generation, raw checksum failure and last-good snapshot retention, known percentile/on-time values, date-safe gaps, rules feasibility, filters, exports and actual request handlers.

Legacy historical-source regression tests rebuild the original sample; weekly fixtures check reused trip IDs, date-specific schedules, missing detections, duplicates and unmatched events. Full-week checks validate all seven real service dates. Historical-source tests rebuild normalized data from bundled source exports, assert calendar-active exact matches and quality counts, and trace every trusted arrival timestamp back to an original STOPPED_AT Unix timestamp. Variable trip lengths and direction filtering are checked. Implausible arrival payloads must remain unknown calls in the grid, and exported source labels must identify MBTA rather than synthetic data.

The PySpark tests cover both synthetic and historical data. A missing PySpark installation creates explicit skips; it does not satisfy Spark verification. In an unrestricted runtime these tests run windows/joins/SQL, assert reference parity and verify Parquet output. CI also starts an actual HTTP server, tests health and filtered JSON, and uses a browser to capture all eight routes, both directions, each available date, hours, reset, CSV downloads, feasible/infeasible and invalid scenarios, empty/missing/zero values, server errors and mobile layout. Results are saved in artifacts/browser_checks.json.

User acceptance remains distinct from automatic checks. The team must inspect the recorded screens, verify keyboard/mobile controls, discuss the limitations and record the demo. The local test XML and CI artifacts supply evidence, not an invented agency-user sign-off. Individual contributions and viva understanding remain the team's responsibility.

## Operations

Run the reference pipeline, inspect evidence/quality, then start the loopback server. For assessment, install pinned requirements and Java, run the explicit Spark path, rerun tests and regenerate the report. Preserve raw/source data and use new directories for imports or synthetic exercises. Do not run concurrent pipelines against one directory; intermediate files are not transactional even though the UI snapshot is atomically replaced.

There are no cloud charges, paid APIs, GPUs or passenger datasets. Suggested local hardware is four CPU cores and 8 GB RAM. The actual measured elapsed time is retained in evidence, not described as an SLA. Spark installation occupies substantially more space than the sample itself. The server caches snapshots by file modification identity and caches bounded query results. Larger deployments should replace JSON scans with partitioned/aggregated storage and proper serving infrastructure.

Failure modes include absent snapshot, raw checksum mismatch, missing Java/PySpark, blocked gateway sockets, occupied UI port and empty filters. The runbook gives concrete recovery commands. Unknown telemetry, source-version mismatch and high early-call fraction are analytical limitations rather than conditions to hide. Source licences and attribution remain attached to the bundled data.

Security is proportionate to a local educational application: no secrets, no passenger identifiers, escaped dynamic UI text, allowlisted static assets and localhost binding. It is not designed for public hosting. Production use requires authentication, authorised storage, retention policy, scheduling/locks, monitoring and a managed application server.

## Roadmap

The completed implementation demonstrates source acquisition/provenance, schedule alignment, quality controls, substantive Spark code, descriptive analysis, transparent decision rules, local frontend, tests and submission documentation. The measured historical sample supports an end-to-end demonstration; it does not establish official service performance or validate future predictions.

The next priority is a broader, contemporaneously aligned archive. Recover omitted trip IDs from the correct static versions, validate stop-detection semantics and capture boundaries, and reconcile missing telemetry with agency cancellation/service events. Extend beyond the existing seven dates to seasonal coverage and appropriate road/track geometry before operational ranking or prediction claims. Actual passenger and capacity data are necessary for demand and crowding questions.

Team members should review the equal responsibilities in TEAM_CONTRIBUTIONS.md and review source before viva. Instructor proposal approval, browser user acceptance, the 5–8 minute video and live demonstration are external academic actions. No individual contribution, instructor approval, agency endorsement, business saving or model score has been fabricated.

References: the supplied ESE handbook (general requirements pages 1–3; Project 3 pages 5–6); the pinned MBTA LAMP repository and its Data Dictionary; the MassDOT Developers License Agreement; the GTFS Schedule Reference; Apache Spark 3.5.3 documentation; and Python's HTTP server documentation. Exact upstream file links and checksums accompany the data, allowing reviewers to inspect the source rather than rely on narrative alone.
