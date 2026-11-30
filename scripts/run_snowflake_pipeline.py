"""Validate EIA history, publish to Snowflake, and build the analyst report."""

import argparse
import csv
import json
import os
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from dotenv import load_dotenv
from refresh_workspace import ROOT, SECTORS, STATES, fetch_retail_sales
from render_price_report import write_report

from eia_pipeline.config import get_settings

SQL = ROOT / "sql/snowflake"
# Names and positions are shared by the raw insert and local snapshot adapter.
FIELDS = (
    "period",
    "stateid",
    "sectorid",
    "stateDescription",
    "sectorName",
    "price",
    "sales",
    "revenue",
    "customers",
)
VIEWS = sorted(SQL.glob("0[2-5]_*.sql"))


def validate(rows):
    """Require every state/sector for every month in this bounded extraction."""
    keys = set()
    months = set()
    for row in rows:
        period, state, sector = (row[field] for field in FIELDS[:3])
        month = date.fromisoformat(period + "-01")
        if (
            period != month.strftime("%Y-%m")
            or state not in STATES
            or sector not in SECTORS
        ):
            raise ValueError(f"Unexpected observation key: {(period, state, sector)}")
        key = (period, state, sector)
        if key in keys:
            raise ValueError(f"Duplicate observation: {key}")
        keys.add(key)
        months.add(12 * month.year + month.month)
        if not row["stateDescription"] or not row["sectorName"]:
            raise ValueError(f"Missing geography or sector name for {key}")
        for field in ("price", "sales", "revenue", "customers"):
            raw_value = row[field]
            if raw_value is None and field != "price":
                continue  # Preserve source-reported gaps through SQL and CSV.
            try:
                value = Decimal(str(raw_value))
            except InvalidOperation:
                raise ValueError(f"Invalid {field} for {key}") from None
            if not value.is_finite() or value < 0 or (field == "price" and value == 0):
                raise ValueError(f"Invalid {field} for {key}")
            if field == "customers" and value != value.to_integral_value():
                raise ValueError(f"Customer count is not an integer for {key}")
    start = 12 * 2019 + 1
    if not months or min(months) != start or len(months) != max(months) - start + 1:
        raise ValueError("Source is empty or has gaps in the monthly history")
    # All keys are unique and within the allowed grid, so this count proves
    # coverage of the complete month × geography × sector grid.
    if len(keys) != len(months) * len(STATES) * len(SECTORS):
        raise ValueError("One or more state/sector/month combinations are missing")
    if len(months) < 13:
        raise ValueError("At least 13 months are required for a YoY comparison")


def report_data(cursor, expected_rows):
    """Query the published models and catch join fan-out before committing."""
    for view in ("eia_retail_monthly", "eia_state_prices"):
        actual = cursor.execute(f"select count(*) from {view}").fetchone()[0]
        if actual != expected_rows:
            raise ValueError(f"{view}: expected {expected_rows} rows, found {actual}")
    datasets = {}
    for name, view, order in (
        ("state_prices", "eia_state_prices", "month_start, sector_code, state_code"),
        ("sector_trends", "eia_sector_trends", "month_start, sector_code"),
        (
            "latest_scorecard",
            "eia_latest_scorecard",
            "sector_code, price_rank, state_code",
        ),
    ):
        cursor.execute(f"select * from {view} order by {order}")
        columns = [field[0].lower() for field in cursor.description]
        datasets[name] = (columns, cursor.fetchall())
    if len(datasets["latest_scorecard"][1]) != len(STATES) * len(SECTORS):
        raise ValueError(
            "The latest scorecard does not cover all geographies and sectors"
        )
    trend_columns, trends = datasets["sector_trends"]
    price_index = trend_columns.index("weighted_price_cents_per_kwh")
    if any(row[price_index] is None for row in trends):
        raise ValueError("At least one month and sector has no usable benchmark")
    return datasets


def snowflake_connection():
    """Read a service user's key pair settings without printing credentials."""
    import snowflake.connector

    names = (
        "ACCOUNT",
        "USER",
        "ROLE",
        "WAREHOUSE",
        "DATABASE",
        "SCHEMA",
        "PRIVATE_KEY",
    )
    settings = {name.lower(): os.getenv(f"SNOWFLAKE_{name}") for name in names}
    missing = [
        f"SNOWFLAKE_{name.upper()}" for name, value in settings.items() if not value
    ]
    if missing:
        raise ValueError("Missing configuration: " + ", ".join(missing))
    # Guard against accidental use of the account's shared/default schema.
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", settings["schema"]):
        raise ValueError("Use an unquoted Snowflake schema identifier")
    if settings["schema"].upper() in {"PUBLIC", "INFORMATION_SCHEMA"}:
        raise ValueError("Use a dedicated Snowflake schema for the pipeline")
    return snowflake.connector.connect(
        **settings,
        authenticator="SNOWFLAKE_JWT",
        autocommit=True,
        login_timeout=30,
        network_timeout=120,
        session_parameters={
            "QUERY_TAG": "eia_electricity_prices",
            "STATEMENT_TIMEOUT_IN_SECONDS": 120,
        },
    )


def load_snowflake(rows, connection):
    """Stage validated rows, then swap data in a single DML transaction."""
    with connection.cursor() as cursor:
        # Snowflake DDL commits implicitly, so keep definitions and temporary
        # staging outside the replacement transaction.
        cursor.execute((SQL / "01_storage.sql").read_text())
        for view in VIEWS:
            cursor.execute(view.read_text())
        cursor.execute("create temporary table eia_retail_incoming like eia_retail_raw")
        # Send bounded JSON batches as bind values. FLATTEN yields one row per
        # array element, and the original payload remains available for audits.
        projections = ", ".join(
            f"""nullif(f.value:"{field}"::varchar, 'null')""" for field in FIELDS
        )
        for offset in range(0, len(rows), 500):
            cursor.execute(
                f"insert into eia_retail_incoming select {projections}, "
                "f.value, current_timestamp() "
                "from table(flatten(input => parse_json(%s))) f",
                (json.dumps(rows[offset : offset + 500]),),
            )
        cursor.execute("begin")
        try:
            old_end = cursor.execute(
                "select max(period) from eia_retail_raw"
            ).fetchone()[0]
            if old_end and max(row["period"] for row in rows) < old_end:
                raise ValueError("Incoming history ends before the published history")
            cursor.execute("delete from eia_retail_raw")
            cursor.execute(
                "insert into eia_retail_raw select * from eia_retail_incoming"
            )
            datasets = report_data(cursor, len(rows))
        except Exception:
            cursor.execute("rollback")
            raise
        cursor.execute("commit")
    return datasets


def run_snapshot(path, expected_rows):
    """Exercise the same analysis SQL offline using a saved EIA response."""
    import duckdb

    with duckdb.connect() as db:
        # Read the JSON with explicit types, then let the shared views cast
        # and name the measures the same way as the Snowflake path.
        db.execute(
            """
            create table eia_retail_raw as
            select period, stateid as state_code, sectorid as sector_code,
                stateDescription as state_name, sectorName as sector_name,
                price, sales, revenue, customers
            from read_json(?, columns = {
                period: 'VARCHAR', stateid: 'VARCHAR', sectorid: 'VARCHAR',
                stateDescription: 'VARCHAR', sectorName: 'VARCHAR', price: 'VARCHAR',
                sales: 'VARCHAR', revenue: 'VARCHAR', customers: 'VARCHAR'
            })
            """,
            [str(path)],
        )
        for view in VIEWS:
            db.execute(view.read_text())
        return report_data(db, expected_rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--snapshot", type=Path, help="Use saved EIA rows and local DuckDB"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "exports/snowflake")
    args = parser.parse_args()

    if args.snapshot:
        rows = json.loads(args.snapshot.read_text())
        validate(rows)
        datasets = run_snapshot(args.snapshot, len(rows))
        source = "Saved EIA snapshot · local DuckDB verification"
    else:
        load_dotenv(ROOT / ".env")
        with snowflake_connection() as connection:
            rows = fetch_retail_sales(get_settings().eia_api_key)
            validate(rows)
            datasets = load_snowflake(rows, connection)
        source = "Snowflake · EIA Open Data API"

    # Export only after validation and SQL publication succeed. CSV files can
    # also be opened in Tableau. The HTML report works directly in a browser.
    args.output.mkdir(parents=True, exist_ok=True)
    for name, (columns, records) in datasets.items():
        with (args.output / f"{name}.csv").open(
            "w", newline="", encoding="utf-8"
        ) as file:
            writer = csv.writer(file)
            writer.writerow(columns)
            writer.writerows(records)
    write_report(datasets, args.output / "index.html", source)
    print(f"Validated {len(rows):,} observations. Report: {args.output / 'index.html'}")


if __name__ == "__main__":
    main()
