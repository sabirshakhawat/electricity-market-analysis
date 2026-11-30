# Scheduled electricity price monitor

## How data moves

1. GitHub Actions checks for an EIA release or historical revision on Thursdays
   at 14:23 UTC. A manual run uses the same entry point.
2. `scripts/refresh_workspace.py` fetches every API page from January 2019 onward
   for the 50 states plus DC and the residential, commercial, and industrial sectors.
3. `scripts/run_snowflake_pipeline.py` checks counts, unique keys, contiguous
   months, complete geography and sector coverage, and measure types. A null
   revenue, sales, or customer count remains null. Invalid prices block publication.
4. Snowflake receives the source JSON in a temporary table. A transaction replaces
   the raw history and checks the resulting SQL views before commit. This bounded
   full refresh handles source revisions and makes reruns repeatable.
5. The pipeline exports three CSV files and an offline HTML dashboard. The Actions
   artifact is uploaded after the database and reporting steps succeed.

| SQL model | What a row represents | Purpose |
| --- | --- | --- |
| `eia_retail_raw` | Month, geography, sector | EIA payload and load timestamp |
| `eia_retail_monthly` | Month, geography, sector | Typed measures in explicit units |
| `eia_state_prices` | Month, geography, sector | Reported price and same-month prior-year comparison |
| `eia_sector_trends` | Month, sector | Revenue divided by sales and benchmark coverage |
| `eia_latest_scorecard` | Latest month, geography, sector | State rank and gap to the sector benchmark |

The benchmark uses matched revenue and sales with positive sales, weighted by
kWh sold. It exposes the count of contributing geographies. Comparing weighted
prices between months can reflect changes in sales mix or source coverage.
The prices are in cents/kWh, the benchmark gap is also in cents/kWh, and the
year-over-year change is a relative percentage. The results are descriptive
and a facility estimate still needs utility tariffs and its own load profile.

## Provision the Snowflake target

Use an existing account and create a dedicated database/schema or select a
dedicated schema in an existing project database. An administrator should
provide a small auto-suspending warehouse and a project-specific runtime role.
The [admin setup SQL](../sql/snowflake/admin_setup.sql) provides a starting point.
The role needs USAGE on the warehouse, database, and schema, plus CREATE TABLE
and CREATE VIEW on the schema. Use the same role across runs so it owns the
objects it refreshes. Example grants, replacing the identifiers with your own:

```sql
grant usage on warehouse EIA_WH to role EIA_PIPELINE_ROLE;
grant usage on database EIA_DB to role EIA_PIPELINE_ROLE;
grant usage on schema EIA_DB.RETAIL to role EIA_PIPELINE_ROLE;
grant create table, create view on schema EIA_DB.RETAIL to role EIA_PIPELINE_ROLE;
grant role EIA_PIPELINE_ROLE to user EIA_PIPELINE_USER;
```

Use a Snowflake service user and enroll its RSA public key according to the
[Snowflake key pair guide](https://docs.snowflake.com/en/user-guide/key-pair-auth).
Use a dedicated, rotatable private key for this workflow. The connector inputs
are listed in the [Snowflake connector guide](https://docs.snowflake.com/en/developer-guide/python-connector/python-connector-connect).

## Activate GitHub Actions

Under Settings → Secrets and variables → Actions, add:

- **Secrets** `EIA_API_KEY` and `SNOWFLAKE_PRIVATE_KEY` (the private key PEM).
- **Variables** `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_ROLE`,
  `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE`, and `SNOWFLAKE_SCHEMA`.

Choose **Run workflow** on **Electricity prices in Snowflake** and verify that
the run publishes the **electricity-price-report** artifact. Set
`ENABLE_SNOWFLAKE_SCHEDULE=true` after that first successful run. This flag
gates scheduled Snowflake work, including warehouse use. GitHub may disable
schedules on public repositories after 60 days without repository activity.
[GitHub schedule behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

Download and unzip an artifact from a successful Actions run. Open `index.html`
in a browser and keep the CSV files next to it. In Tableau, use
`state_prices.csv` for a state and sector trend, `latest_scorecard.csv` for a map
or ranking, and `sector_trends.csv` for the sales-weighted sector trend. For
direct SQL exploration, select the project database and schema in Snowsight
and run [these analyst queries](../sql/snowflake/analyst_queries.sql).

## Verify locally

```bash
python -m pip install -e '.[snowflake]'
python scripts/run_snowflake_pipeline.py
```

Local live runs read the same settings from environment variables or the
ignored `.env` file. Set them before running and avoid overlapping a local
Snowflake refresh with the scheduled workflow. GitHub serializes its own runs.

The existing DuckDB workflow saves `data/retail_sales.json`. To test the
validation, identical model SQL, CSV export, and report without an account:

```bash
python scripts/run_snowflake_pipeline.py --snapshot data/retail_sales.json
```

Open `exports/snowflake/index.html`. This mode exercises SQL in DuckDB and
labels the report as a local snapshot. Use the manual Actions run to verify
Snowflake authentication, warehouse privileges, and the live load.
