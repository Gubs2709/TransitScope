# Dataset card

## Provenance

The default dataset consists of seven daily **MassDOT / MBTA LAMP subway performance exports for 8–14 May 2023**, totaling **240,771 source stop-event rows across eight routes**. Original Parquet and compact CSV exports, the published service-date index and three applicable GTFS ZIP archives are retained in `data/source/mbta_week`. Each downloaded file has a SHA256 identity in its source manifest. Files were actually downloaded and validated by GitHub Actions; they are historical data, not generated arrivals.

Schedules are taken from archived feeds published on 5, 10 and 12 May 2023, selected using the agency archive's date applicability ranges. The importer checks weekday calendars and add/remove exceptions separately for each service date. Captured trip IDs join exact GTFS trip/stop IDs only. Added or unmatched event rows remain in a source quarantine; no guessed timetable is assigned. Current matched trips, grid size and exclusions are recorded per date in `data/weekly/raw/source_provenance.json`.

Sources: https://performancedata.mbta.com/ and https://github.com/mbta/lamp/blob/main/Data_Dictionary.md. Source licence: https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf. Provider: MassDOT / MBTA; independent student application, no endorsement or affiliation. Agency data remains under its original terms. The legacy raw-position-only morning sample is retained separately for regression tests and is not the dashboard's default.

## Fields

| Input | Fields and interpretation |
|---|---|
| Daily event CSV / original Parquet | service_date, route_id, direction_id, trip_id, stop_id, stop_sequence, start_time, stop_timestamp, scheduled_arrival_time and scheduled_departure_time |
| stop_timestamp | Agency stop event Unix seconds; can use a TripUpdate fallback when a VehiclePosition stop detection is unavailable |
| Archived GTFS ZIP | Original routes, stops, trips, stop_times and service calendars/exceptions |
| Normalized trips and stop_times | Exact source identifiers with service-date-prefixed trip IDs to prevent schedule collisions across dates/versions |
| observations.csv | Service date, scoped trip ID, original stop ID, earliest non-null event time in local ISO format, observed/unknown status and weekly source provenance |
| Cleaned additions | Route/direction, normalized stop rank, original stop sequence, expected stop count, scheduled timestamp/seconds, origin hour, delay, coordinates, quality flag and origin actual/planned gaps |

Coordinates use WGS84 EPSG:4326. All comparisons use America/New_York, while source epoch timestamps remain available for tracing. GTFS times beyond 24:00 retain their service-day offsets. The week has no daylight-saving transition. Repeated-stop loop schedules fail explicitly rather than receiving ambiguous joins.

## Ingestion

The adapter verifies every source checksum before building a complete scheduled-stop grid for captured, exact-matching, calendar-active trips. It applies the correct archived schedule to each date. Repeated trip/stop events use the earliest non-null agency stop timestamp; duplicate source counts remain in provenance. Unknown telemetry is retained as a scheduled call without an invented delay. Unmatched source rows are recorded separately and do not inflate the scheduled grid.

Normalized raw files are staged and renamed only after the import succeeds. Their manifest records fresh hashes, dates and expected grid size. Validation checks uniqueness, ordered schedules, relationships, coordinates and status/timestamp consistency. Arrival payloads outside -3,600 to +14,400 seconds are quarantined while the scheduled call stays unknown. The rule may exclude a genuine extreme disruption and requires interpretation; it is not proof that the underlying source is erroneous.

Source event counts, unmatched source rows, scheduled-grid rows and invalid arrival payloads have different denominators. Their totals must not be added as if they were disjoint categories. The dashboard quality panel and execution evidence show current values. Synthetic fixtures are isolated to tests. No weather, passenger counts or artificial delay enrichment is mixed into the weekly dataset.

## KPIs

| Metric | Formula / interpretation |
|---|---|
| Sample on-time % | Observed calls with -60 <= actual minus scheduled <= 300 s / valid observed calls ×100. Project threshold, not an official MBTA KPI. |
| Median / p90 / mean delay | Valid stop-detection delay in seconds; negative means early relative to this archived schedule. Continuous percentile interpolation. |
| Late / early call % | Delay >300 s / delay <-60 s, respectively, divided by valid observed calls. |
| Observed origin headway CV | Population SD / mean of consecutive observed origin gaps within route/direction/origin stop/service day. Computed before filters; missing intervening trips can inflate gaps. |
| Sample planned median headway | Median consecutive scheduled-origin gap within the same groups, limited to selected captured trips. Not full-timetable scheduled frequency. |
| Full-trip telemetry % | Selected trip instances with every scheduled stop observed / selected distinct trip instances ×100. Not proof of operational trip completion. |
| Observed stop coverage % | Distinct observed stops / distinct scheduled stops in selection ×100. Not population access or complete telemetry coverage. |
| Unknown telemetry % | Scheduled calls without a trusted stop detection / selected scheduled calls ×100. Includes repaired invalid arrivals. |
| Sample scheduled trips | Selected matching scheduled origin records. Service supply proxy only; no passenger demand estimate. |
| Missed-trip % | Unavailable because cancellation labels are absent. Never reported as zero. |


## Limitations

One historical week includes weekdays and a weekend but cannot establish seasonal or network-wide performance. The agency has already processed these events; fallback arrival semantics and added trips can differ from raw vehicle detections. Exact matching excludes unplanned or unmatched service. Missing events cannot prove cancellations, and sampled origins do not represent the full timetable's supply. Negative delays require scrutiny of schedule alignment and source semantics.

Maps show real stop coordinates without invented track geometry. Direction and origin stop are separated in headway windows. Filtered metrics describe selected trips and are not official MBTA KPI reports. Scenarios assume cycle time, headway and unchanged variation; no causal improvement, passenger demand, measured wait savings or predictive accuracy is claimed.
