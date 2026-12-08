# User acceptance

Automated browser scenarios and five screenshots passed in GitHub Actions run 48085338944. All 18 tests and the full Spark/HTTP path also passed. Manual team acceptance and instructor sign-off are separate.

Automatic tests exercise transformations, raw failure recovery, direct source timestamp traceability, rules and pipeline-to-handler integration. Missing PySpark causes explicit skips. Browser/network checks require a socket-enabled runtime; CI is configured to run them. Actual user sign-off is still a team action.

| Scenario | Steps | Expected |
|---|---|---|
| Overview | Run pipeline/server; open dashboard | Historical MBTA attribution, engine/time, 253 selected trips, seven route rows, quality and limitations |
| Route drill-down | Select Blue; Apply | 51 sample scheduled trips; CSV retains MBTA provenance |
| Direction | Select direction 1 | Selected Blue trip count below 51; no opposite-direction rows |
| Departure-hour drill-down | Set hours 8–8 or 9–9 | All stops of trips departing in that hour stay together |
| Empty state | Choose dates outside 2023-05-08 | N/A metrics/no-data chart; no invented zero reliability |
| Feasible scenario | Baseline 20, proposed 15, cycle 60, fleet 4 | Required fleet 4; proposal feasible; assumptions displayed |
| Infeasible scenario | Change fleet to 3 | Proposal explicitly infeasible |
| Missing cancellation labels | Inspect card/export | Unavailable/null, never zero |
| Input bounds | Set proposed headway 0 | Clear range error |
| Keyboard/mobile | Tab controls and narrow viewport | Visible focus, readable layout, usable controls |
| Failure recovery | Alter copied raw fixture; rerun | Checksum failure; old UI snapshot retained |
| Spark evidence | Run --engine spark | Plan, parity, Parquet and engine=spark after success |

Capture overview, route filter and both scenario outcomes under `artifacts/screenshots/`. `scripts/browser_check.py` automates those captures with optional Playwright. The team must inspect them and record acceptance results before submission; no planner/instructor acceptance has been invented.
