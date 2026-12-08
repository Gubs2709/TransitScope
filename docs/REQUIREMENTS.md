# Requirements and user stories

## Functional

| ID | Planner story / feature | Measurable acceptance |
|---|---|---|
| F1 | I need traceable schedule and movement data | Source URLs, pinned commit, source/raw checksums and offline exports present |
| F2 | I need defensible joins | 253 exact calendar-active trip matches; unmatched detections quarantined |
| F3 | I need trustworthy timestamps | Seven implausible payloads quarantined and retained as unknown scheduled calls |
| F4 | I need drill-down | Route/direction/date/origin-hour filters applied to charts, metrics, map and CSV |
| F5 | I need reliability and quality together | At least eight defined KPIs; unknown telemetry separate; missed trips unavailable |
| F6 | I need actionable comparisons | Baseline/proposed headways and cycle/fleet inputs; 15 min/60 min needs 4 vehicles |
| F7 | I need reproducible big-data processing | Explicit Spark window/join/SQL/Parquet run; shared outputs match reference |
| F8 | I need safe recovery | Corrupt raw input fails without replacing the previous UI snapshot |
| F9 | I need inspectable evidence | Filtered provenance-labelled CSV, logs, report and tests included |

## Non-functional

| ID | Requirement | Acceptance |
|---|---|---|
| N1 | Reproducibility | Python 3.10/3.11, Java 11/17, pinned dependencies, fixed upstream commit |
| N2 | Laptop performance | Target reference pipeline <30 s and filtered handler <2 s for bundled sample on 4-core/8 GB laptop; measure locally |
| N3 | Privacy/security | No passenger records/secrets; loopback-only server; allowlisted static paths |
| N4 | Reliability | Atomic UI snapshot; explicit failures, quality flags and logs |
| N5 | Usability | Labelled native controls, keyboard focus, responsive layout and empty states |
| N6 | Transparency | Observations, missing data, unavailable labels and hypothetical scenarios distinguished |

Automated and manual evidence are separate. In-memory HTTP tests do not certify browser rendering. Spark source code is not counted as executed Spark evidence until the full command passes. Targets are not certified SLAs.
