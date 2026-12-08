# Dataset card

## Provenance

The application now uses **MassDOT / MBTA historical GTFS and GTFS-Realtime archive data**, not generated delays. The primary source is the agency's [LAMP repository](https://github.com/mbta/lamp), pinned to commit `88a4ad2bf79b23b1f951eb9921f91edd16937758`. Exact file URLs and Git blob checksums are in `data/source/mbta/upstream_sources.json`. Normalized raw CSV checksums are in `data/raw/manifest.json`.

Two archived vehicle-position partitions, dated 2023-05-08, hours 12 and 13 UTC, contain 326,267 broadcast rows. They are published in LAMP's `tests/test_files/SPRINGBOARD` archive samples; their test-distribution context and possible upstream curation are disclosed. We keep 30,529 unique rail vehicle states for that service date. Recorded vehicle timestamps span 11:42:18–13:59:56 UTC (07:42:18–09:59:56 America/New_York), including older states present in the first captured snapshot. This is not two hours of complete network observation.

Of 393 captured trip IDs, 253 match the archived GTFS tables and active service calendar exactly. These selected trips cover seven routes, 221 scheduled stops and 4,703 scheduled stop calls. Red Line records do not match this particular static version and are excluded/quarantined; no substitute timetable is invented. Route totals describe selected trips only, not all service scheduled on that date.

GTFS static routes/stops/trips/stop_times/calendar/calendar_dates use archived version key 1682375024. Coordinates are WGS84 EPSG:4326; timestamps are interpreted in America/New_York. Original Unix seconds remain in the source vehicle export. Normalized observation times are local ISO wall times on a date without a DST transition. The parser supports GTFS times beyond 24:00 as service-day offsets.

Data provider attribution: **MassDOT / MBTA**. Independent student application; no endorsement, affiliation, logos or agency branding. Data is subject to the [MassDOT Developers License Agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf). Data is not relicensed as MIT or CC0. The repository software licence is retained separately in `data/source/mbta/LICENSE.lamp.txt`.

## Fields

| Input | Key fields and interpretation |
|---|---|
| vehicle_positions.csv | vehicle.current_status/current_stop_sequence/stop_id/timestamp; vehicle.trip.direction_id/route_id/start_date/start_time/trip_id. Selected original feed fields; repeated identical vehicle states deduplicated across snapshots. |
| routes.csv / routes.txt | Original route_id, agency_id, names, mode and additional GTFS metadata. Seven matching routes after normalization. |
| stops.csv / stops.txt | Original stop_id/name/latitude/longitude/parent station and metadata. No invented coordinates. |
| trips.csv / trips.txt | trip_id, route_id, service_id, direction_id, headsign, block and other original GTFS fields. |
| stop_times.csv / stop_times.txt | trip_id, stop_id, arrival/departure HH:MM:SS, source stop_sequence and other GTFS metadata. |
| calendar and calendar_dates | Weekday/date bounds with add/remove exceptions; only active services included. |
| observations.csv | service_date/trip_id/stop_id, earliest STOPPED_AT local timestamp, observed/unknown status, source provenance. |
| Cleaned additions | Route/direction, normalized stop rank, original sequence, expected trip stop count, scheduled timestamp/seconds, origin departure hour, delay seconds, stop metadata, quality flag, origin actual/planned headways. |

IDs are strings; coordinate ranges and nondecreasing stop sequences are validated. The restricted importer requires unique trip-stop keys and does not support repeated-stop loop trips. It fails explicitly if required static metadata is missing.

## Ingestion

No arrival timestamp is generated. The adapter selects the earliest recorded `STOPPED_AT` timestamp per service date/trip/stop. This is an AVL stop-detection proxy, not a predicted future arrival or a guaranteed door-open time. First detection can occur after arrival when a capture begins mid-dwell; observations are interval-censored by the archive window.

Source vehicle states join the matching archived schedule, and the service calendar is checked for 8 May 2023. A scheduled-call grid is built only for selected captured trips with exact schedule matches. Absent detections become unknown telemetry. The source has no reliable cancellation labels, so missed-trip rate is unavailable; missing records are never called cancelled.

The normalized observation file has 5,917 rows: a 4,703-call grid plus 1,214 unmatched detected stop events. Validation quarantines those unmatched events. Seven additional arrival payloads outside -3,600 to +14,400 seconds are quarantined; their scheduled calls remain in the clean grid as unknown with a quality flag. Thus 1,221 quarantined payloads overlap the grid in seven repaired cases. Accepted/cleaned grid count is 4,703, with 2,927 valid observed calls. This distinction prevents denominator loss and explains why counts are not simply additive.

Raw inputs are immutable after import and protected by SHA256. Source exports and original upstream Git blob identities are retained for audit. `scripts/fetch_mbta.py` can reacquire the pinned files with optional PyArrow; offline operation needs no download. No weather, events, passenger counts or synthetic enrichments are supplied. The synthetic generator is retained exclusively for isolated tests and optional demonstrations.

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

The sample covers one morning and selected rail trips, not a representative city or daily network survey. Static-version mismatches exclude 140 captured trip IDs. The schedule alignment audit has a high early-call fraction; inspect schedule version and feed semantics before drawing operational conclusions. The earliest available detection may be censored, and repeated observations are not independent passengers or trips. No causal congestion conclusion follows from delay clusters.

Maps show actual stop coordinates only; no track/road geometry is invented. Directions and different origins are kept separate when computing headways. Route summaries still pool selected directions unless the user filters them. No population coverage, passenger counts, validated forecast, cancellation rate or ROI is inferred. Fleet/headway scenarios are assumptions, clearly separated from observed schedule/position data. An agency-wide performance study requires broader aligned archives and telemetry reconciliation.
