# Weekly execution verification

Verification run: https://github.com/JayaDatla/bigdataese/actions/runs/48813044787

Source: seven real MBTA service dates, 8–14 May 2023; 240,771 original agency stop-event rows. Current data and tests supersede the earlier two-hour sample verification.

- 50 tests passed, zero failures and zero skips.
- Full weekly Spark execution passed reference-metric parity and wrote the query plan and partitioned Parquet.
- Live HTTP health and filtered dashboard requests succeeded.
- Chromium completed 51 checks, including every route/date, directions, hours, reset, CSV downloads, scenarios, date bounds, missing/zero/empty/error states, keyboard controls and mobile layout.
- 11 strict artifact audit groups passed.
- 10,556 exact calendar-active trip instances, 189,859 scheduled calls and 163,348 trusted observed calls.
- 76,931 unmatched source rows remain separate; 108 invalid arrival payloads remain unknown scheduled calls.

Execution artifacts: run_evidence.json, tests.xml, browser_checks.json, spark_metrics.json, submission_audit.json and screenshots. The project report and handoff ZIP are regenerated from this run. The workflow conclusion also confirms successful evidence publication; inspect that conclusion before treating a run as fully complete.

Personal contribution reports are stored only in local_reports/ on the user's laptop; that directory is ignored and excluded from project ZIPs. Instructor approval, manual acceptance, contribution confirmation, video and viva remain team actions.
