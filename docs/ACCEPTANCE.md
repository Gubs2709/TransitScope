# Dashboard acceptance checks

Latest automatic results are stored in artifacts/browser_checks.json, tests.xml and execution evidence. Actual Chromium screenshots accompany those results. Manual team and instructor acceptance are separate.

| Scenario | Expected result |
|---|---|
| Initial full week | Eight routes, seven daily chart bars, 13 KPI cards and totals matching the API |
| Date selectors | Exactly 8–14 May 2023; no other dates can be selected |
| Date validation | Reversed, malformed, repeated and unavailable dates return readable errors; API/export reject invalid ranges |
| Routes and directions | Every route and each direction filters successfully; Reset restores full totals |
| Departure hours | Complete selected trips remain together; after-midnight service hours are exposed when present |
| CSV export | Real download with source attribution; unapplied edits disable export |
| Empty selection | Visible zero trips, unavailable reliability, explained empty charts/map/table |
| Measured zero | 0%, 0 seconds and zero CV remain visible, not replaced by missing-value text |
| Missing values | Unavailable without stray percent/time suffixes; cancellation rate never invented |
| Scenario feasible/infeasible | 20→15 minute headway, 60-minute cycle: four vehicles feasible, three infeasible |
| Scenario invalid inputs | Blank, non-finite, out-of-range and fractional vehicle inputs rejected |
| Request failure/recovery | Error displayed, stale export disabled, Reset or Apply can recover |
| Definitions | Details toggle opens and closes |
| Mobile and keyboard | No horizontal overflow at 390px; labelled controls and visible keyboard focus |
| Source failure | Checksum rejection preserves the last successful UI snapshot |
| Spark | Full weekly parity, saved plan and partitioned Parquet after successful run |

Run scripts/browser_check.py against the live local server. Deterministic browser responses cover empty, missing, zero and failed-request states; real network responses cover actual routes, dates, filters, export and scenarios. Inspect screenshots and rehearse on the presentation laptop before signing off.
