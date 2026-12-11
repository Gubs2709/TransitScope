# Requirements and user stories

## Functional

| ID | Planner story / feature | Measurable acceptance |
|---|---|---|
| F1 | I need traceable schedule and movement data | Seven daily source URLs, source/raw checksums and applicable archived feeds present |
| F2 | I need defensible joins | Exact calendar-active joins on each of seven service dates; unmatched events quarantined |
| F3 | I need trustworthy timestamps | Implausible payloads quarantined and retained as unknown scheduled calls |
| F4 | I need drill-down | Only available dates selectable; invalid ranges rejected; route/direction/hour filters, reset and CSV agree |
| F5 | I need reliability and quality together | At least eight defined KPIs; unknown telemetry separate; missed trips unavailable |
| F6 | I need actionable comparisons | Baseline/proposed headways and cycle/fleet inputs; 15 min/60 min needs 4 vehicles |
| F7 | I need reproducible big-data processing | Explicit Spark window/join/SQL/Parquet run; shared outputs match reference |
| F8 | I need safe recovery | Corrupt raw input fails without replacing the previous UI snapshot |
| F9 | I need inspectable evidence | Filtered provenance-labelled CSV, logs, report and tests included |

## Non-functional

| ID | Requirement | Acceptance |
|---|---|---|
| N1 | Reproducibility | Python 3.10/3.11, Java 11/17, pinned dependencies, checksummed weekly sources and archived schedule versions |
| N2 | Laptop performance | Target warm filtered handler <2 s on a 4-core/8 GB laptop; measure first import, cold load and subsequent processing separately |
| N3 | Privacy/security | No passenger records/secrets; loopback-only server; allowlisted static paths |
| N4 | Reliability | Atomic UI snapshot; explicit failures, quality flags and logs |
| N5 | Usability | Labelled native controls, keyboard focus, responsive layout and empty states |
| N6 | Transparency | Observations, missing data, unavailable labels and hypothetical scenarios distinguished |

Automated and manual evidence are separate. In-memory HTTP tests do not certify browser rendering. Spark source code is not counted as executed Spark evidence until the full command passes. Targets are not certified SLAs.
