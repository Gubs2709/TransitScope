# TransitScope Team Contributions and Work Allocation

**Project:** TransitScope — Urban Mobility Analytics and Public Transport Reliability Platform  
**Team:** Group 3 · Big Data Analytics ESE · Project 3  
**Repository:** [JayaDatla/bigdataese](https://github.com/JayaDatla/bigdataese)

The project work is divided equally among five members, with **20% responsibility per member**. The allocation below covers requirements, data engineering, Spark processing, analytics, frontend development, testing and documentation. It is the requested equal allocation for team review, rather than a reconstruction of individual Git authorship. Members should confirm their completed work before submitting it as an individual contribution record. AI assistance remains disclosed in [AI_DISCLOSURE.md](AI_DISCLOSURE.md).

## Equal contribution summary

| Team member | Primary responsibility | Share |
|---|---|---|
| MUGUNTHAN T | Business understanding, requirements and project documentation | 20% |
| DATLA JAYA SURYA VARMA | Data sourcing, historical schedule integration and data quality | 20% |
| DARSHAN PREMRAJ | Spark processing, pipeline integration and reproducibility | 20% |
| FAUSTENA S | Reliability analytics, decision rules and analytical evaluation | 20% |
| VISHWA KARTHICK S | Dashboard, API, usability and system verification | 20% |
| **Total** | **Complete project scope** | **100%** |

Shares represent overall responsibility and effort across implementation, review, documentation and presentation preparation; they are not calculated from lines of code or commit counts.

## Individual work responsibilities

### MUGUNTHAN T

**Area: Business understanding, requirements and project documentation**

- Define the transport operations planner's problem, project objectives, scope and six business questions.
- Organize functional and non-functional requirements, user stories and acceptance criteria.
- Explain the architecture, operating workflow, project limitations and future improvements in the project documentation.
- Coordinate report structure and rubric coverage, and prepare the project introduction and closing presentation material.

**Associated work:** [proposal](PROPOSAL.md), [requirements](REQUIREMENTS.md), [engineering notes](ENGINEERING.md), [submission checklist](CHECKLIST.md), [report generator](../scripts/build_report.py) and [demo script](DEMO_SCRIPT.md).

### DATLA JAYA SURYA VARMA

**Area: Data sourcing, historical schedule integration and data quality**

- Manage the pinned MassDOT/MBTA historical GTFS and vehicle-position sources, attribution and provenance.
- Align vehicle observations with exact trip/stop identifiers and calendar-active schedules.
- Normalize observed timestamps and preserve the source and raw layers for traceability.
- Review checksums, schema and relational validation, unmatched-event quarantine and unknown-telemetry handling.
- Document field definitions, source limitations and data-quality outcomes.

**Associated work:** [weekly source acquisition](../scripts/fetch_mbta_week.py), [weekly importer](../mobility/import_week.py), [validation](../mobility/validate.py), [I/O helpers](../mobility/io.py), [dataset card](DATASET_CARD.md), `data/source/mbta_week/` and `data/weekly/raw/`.

### DARSHAN PREMRAJ

**Area: Spark processing, pipeline integration and reproducibility**

- Manage typed Spark ingestion, relational joins and route/direction/origin/service-day headway windows.
- Integrate Spark SQL aggregates, route-partitioned Parquet output and saved query plans.
- Maintain the pipeline sequence from validation through analytics to atomic dashboard snapshot publication.
- Review Python/Spark metric parity and failure behavior before publishing outputs.
- Document dependencies, execution commands, runtime evidence and reproducible setup.

**Associated work:** [Spark engine](../mobility/spark_engine.py), [pipeline](../mobility/pipeline.py), [configuration](../mobility/config.py), [runbook](RUNBOOK.md), `requirements.txt`, `.github/workflows/` and Spark execution artifacts.

### FAUSTENA S

**Area: Reliability analytics, decision rules and analytical evaluation**

- Define and review on-time percentage, delay summaries, headway variation, coverage and unknown-call metrics.
- Analyze route, direction, stop and time patterns within the historical sample.
- Maintain baseline/proposed headway comparisons, integer fleet requirements, feasibility checks and illustrative waiting estimates.
- Review known-value metric tests and feasible/infeasible scenario arithmetic.
- Explain why missing telemetry cannot establish cancellations and why scenario estimates do not demonstrate measured service improvements.

**Associated work:** [analytics](../mobility/analytics.py), [decision rules](../mobility/decision.py), analytical and scenario cases in [project tests](../tests/test_project.py), and metric/scenario explanations in the dataset card and report.

### VISHWA KARTHICK S

**Area: Dashboard, API, usability and system verification**

- Manage the local dashboard and read-only API connecting processed data to the user interface.
- Review route/direction/date/hour filters, KPI cards, reliability rankings, stop map, temporal charts and CSV export.
- Integrate scenario controls, source attribution, missing-data labels and useful error/empty states.
- Coordinate API and browser verification, screenshot capture and manual acceptance scenarios.
- Review teammate setup instructions and submission packaging for a reproducible demonstration.

**Associated work:** [server](../mobility/server.py), `web/`, [browser checks](../scripts/browser_check.py), integration cases in [project tests](../tests/test_project.py), [acceptance scenarios](ACCEPTANCE.md), [teammate guide](../TEAMMATE_GUIDE.md) and [submission packaging](../scripts/build_zip.py).

## Shared team work

All five members share responsibility for reviewing the integrated application, checking documentation against actual outputs, rehearsing the demonstration and preparing for individual viva questions. Each member should understand the source limitations, the difference between the Python and Spark paths, and the meaning of the displayed metrics.

For presentation preparation, use the same allocation: MUGUNTHAN T covers the problem and scope; DATLA JAYA SURYA VARMA covers sources and quality; DARSHAN PREMRAJ covers the pipeline and Spark; FAUSTENA S covers metrics and decision scenarios; VISHWA KARTHICK S covers the dashboard and verification. All members participate in questions and final review.

Instructor approval, manual acceptance sign-off, video recording and live presentation retain their separate completion status in the submission checklist.
