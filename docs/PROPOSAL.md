# Proposal and business case

**Approval status:** document prepared for instructor review; no retrospective approval is claimed. The handbook's proposal gate remains an academic action for the team. Responsibilities are allocated equally in TEAM_CONTRIBUTIONS.md for team review.

**Named user:** a public transport operations planner. **Pain point:** schedules and vehicle logs are separate; missing telemetry and timetable mismatches can produce misleading reliability rankings. **Decision:** prioritise route/direction/time investigations and compare illustrative headway/fleet requirements.

**Current workflow:** manual spreadsheet comparison of schedule and movement exports. This is a proposed user workflow, not a claim that an agency was interviewed. **Product:** a local application combining schedule, observed stop-detection proxies, quality diagnostics, filtered reliability metrics and scenario controls.

**Scope:** seven historical service dates, 8–14 May 2023, from the public MBTA LAMP performance archive: 240,771 event rows across eight subway routes. Three applicable archived GTFS feeds provide calendar-aware exact joins. Current selected-trip and scheduled-grid counts are computed in pipeline evidence. Source files, hashes and limitations are in DATASET_CARD.md and the manifests.

**Non-goals:** live tracking, production dispatch, official agency reporting, passenger-demand inference from GPS, measured cancellation counts, causal congestion claims or a validated predictive model. One historical week does not by itself support representative model evaluation.

**Business questions:**
1. Which selected route/direction has the lowest sample on-time percentage, and what is its telemetry coverage?
2. Which origin departure windows have high p90 observed delay?
3. At which stops do observed delay proxies cluster?
4. How much apparent missing service is actually unknown telemetry or a failed schedule join?
5. How do observed origin gaps compare with the selected-trip schedule gaps?
6. What fleet requirement follows from a proposed headway, and is it feasible under an assumed cycle time?

**Candidate KPIs:** sample on-time percentage, median/p90/mean delay, late/early-call percentages, origin headway CV, full-trip telemetry, distinct-stop coverage, unknown calls, selected trip count and selected planned headway. Cancellation rate is deliberately unavailable.

**Design:** pinned source → calendar-aware exact GTFS join and raw manifest → validation/quarantine → Spark route/direction/origin/day lag window + join + SQL metrics → route-partitioned Parquet and atomic JSON → filters, map, rankings, scenario controls and CSV.

**Evaluation:** known-value and failure tests, original-source-to-output timestamp tracing, source checksum checks, direction/branch separation, variable trip lengths, API integration, Python/Spark parity and feasible/infeasible scenario arithmetic. Rules compare an editable baseline with a proposal; no ML accuracy is invented. Future prediction requires broader labelled history, chronological holdout, naive baseline and point-in-time features.

**Privacy/risks:** no passenger records or credentials. Preserve source attribution/licence. Missing feed data → unknown, not cancelled. Version mismatch → quarantine, no guessed schedule. Limited sample → explicit scope. Missing Java/socket permission → honest verification status and runbook. No official performance conclusions from this sample.

**Frontend sketch:** provenance/status → route/direction/date/hour filters → KPI cards → reliability table + stop-coordinate map → daily/hour charts → baseline/proposed headway/fleet scenario → quality/limitations → CSV export.

**Responsibility allocation:** five equal 20% shares covering product/documentation, data engineering, Spark/pipeline, analytics/decision evaluation and frontend/verification. See TEAM_CONTRIBUTIONS.md for names and detailed responsibilities; members confirm actual contributions before submission.
