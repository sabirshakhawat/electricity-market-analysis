# EIA Electricity Market Analysis

The electricity price monitor pulls monthly retail data from the EIA API,
validates coverage, publishes to Snowflake, and generates an HTML dashboard
and Tableau-ready CSVs from SQL views. GitHub Actions defines a weekly refresh
and a manual run. A Snowflake service user and repository settings are required
to activate it. See the [Snowflake runbook](docs/07_snowflake_pipeline.md).

The [local SQL workspace](docs/06_sql_first_workflow.md) remains available for
practice. The original charter and learning roadmap below capture the earlier
design. The deployed design in the runbook uses Snowflake SQL and GitHub Actions.

## A Guided End-to-End Analytics Pipeline Project

The project compares electricity prices across states and sectors. It shows
the latest rankings, calendar-aligned year-over-year changes, and trends in
the sales-weighted price. The dashboard and CSVs are generated from the same
SQL results so the story is traceable back to the source.

The pipeline—not a one-time notebook—is the main portfolio artifact.

## Project Story

**Audience:** an analyst supporting a multi-state commercial operator, facilities team, energy buyer, or site-selection team.

**Decision supported:** compare state electricity markets on cost, demand, growth, volatility, and generation mix so the organization can identify markets that merit deeper investigation.

**Core source:** EIA Open Data API v2.

**Later enrichment:** weather and temperature data, added only after the core EIA pipeline works reliably.

## Documentation Map

Read these documents in order:

1. [Project charter and architecture](docs/01_project_charter_and_architecture.md) — what we are building, who it serves, and how data moves through the system.
2. [Data sources, questions, and metrics](docs/02_data_sources_business_questions_and_metrics.md) — what the EIA data means and which analytical questions we will answer.
3. [Technology stack and source-file guide](docs/03_technology_stack_and_source_file_guide.md) — the responsibility of every tool, folder, and planned source file.
4. [Learning and implementation roadmap](docs/04_learning_and_implementation_roadmap.md) — the order in which we will build the project and what you should learn in each phase.
5. [Beginner code-learning templates](docs/05_beginner_code_learning_templates.md) — reusable patterns for understanding and writing API, database, dbt, test, and orchestration code.
6. [Local environment setup](docs/00_environment_setup.md) — how the isolated Python environment, dependencies, secrets, and checks work.

## Our Working Method

For each implementation step, we will use the same sequence:

1. State the problem in plain language.
2. Locate the step in the overall architecture.
3. Define the input and expected output.
4. Learn the minimum syntax needed.
5. Write a small version together.
6. Inspect the result instead of assuming it worked.
7. Add an error case or test.
8. Connect the small version to the pipeline.
9. Record what changed and why.

Code examples will distinguish between:

- **Concept:** what the code is trying to accomplish.
- **Syntax:** what the Python or SQL symbols mean.
- **Project role:** where the code belongs in the architecture.
- **Verification:** how we know it worked.
- **Failure behavior:** what should happen when it does not work.

## Initial Scope

### Version 1: retail electricity market

- Monthly electricity price, sales, revenue, and customer counts.
- U.S. states and District of Columbia.
- Residential, commercial, and industrial sectors.
- Historical backfill followed by incremental monthly updates.
- State comparisons, trends, growth, seasonality, and volatility.

### Version 2: generation mix

- Monthly generation by state and energy source.
- Renewable, fossil, nuclear, and other generation categories.
- Generation share and changes in market composition.

### Version 3: automation and publication

- Scheduled orchestration.
- dbt transformations and blocking data-quality tests.
- Tableau dashboard refresh after successful upstream tasks.

### Version 4: weather enrichment

- Temperature and weather measures aligned by state and month.
- Weather-normalized interpretation of demand and seasonality.
- This phase is intentionally excluded from the first implementation.

## Current Status

The local workspace and report can run against an EIA snapshot. The Snowflake
workflow requires account setup and a successful manual run before activation.

## Authoritative References

- [EIA Open Data](https://www.eia.gov/opendata/)
- [EIA API v2 technical documentation](https://www.eia.gov/opendata/documentation.php)
- [EIA electricity data](https://www.eia.gov/electricity/data.php)
