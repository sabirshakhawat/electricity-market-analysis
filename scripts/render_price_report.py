"""Render a self-contained electricity price dashboard from the SQL outputs."""

from html import escape

SECTORS = {"RES": "Residential", "COM": "Commercial", "IND": "Industrial"}


def records(dataset):
    columns, rows = dataset
    return [dict(zip(columns, row, strict=True)) for row in rows]


def signed(value):
    return "Unavailable" if value is None else f"{value:+.2f}%"


def sector_charts(trends, latest_month):
    """Build one chart per sector using the same scale for price comparisons."""
    recent = sorted({r["month_start"] for r in trends})[-12:]
    ceiling = max(
        float(r["weighted_price_cents_per_kwh"])
        for r in trends
        if r["month_start"] in recent
    )
    charts = []
    for code, label in SECTORS.items():
        rows = [
            r for r in trends if r["sector_code"] == code and r["month_start"] in recent
        ]
        current = next(r for r in rows if r["month_start"] == latest_month)
        bars = []
        for r in rows:
            month = r["month_start"]
            price = float(r["weighted_price_cents_per_kwh"])
            bars.append(
                '<div class="month"><div class="bar" '
                f'style="--height:{price / ceiling:.5f}" '
                f'title="{month:%b %Y} · {price:.2f} ¢/kWh" role="img" '
                f'aria-label="{month:%b %Y}, {price:.2f} cents per kilowatt-hour">'
                "</div>"
                f"<small>{month:%b}</small></div>"
            )
        charts.append(
            f'<article><h3>{label}</h3><p class="metric">'
            f"{current['weighted_price_cents_per_kwh']:.2f} ¢/kWh</p>"
            f"<p>{signed(current['price_yoy_pct'])} year over year · "
            f"{current['benchmark_geographies']}/51 geographies in benchmark</p>"
            f'<div class="chart">{"".join(bars)}</div></article>'
        )
    return "".join(charts)


def write_report(datasets, path, source):
    trends = records(datasets["sector_trends"])
    scorecard = records(datasets["latest_scorecard"])
    latest = max(r["month_start"] for r in scorecard)
    commercial = sorted(
        (r for r in scorecard if r["sector_code"] == "COM"),
        key=lambda r: (r["price_rank"], r["state_name"]),
    )
    high, low = commercial[0], commercial[-1]
    price_field = "price_cents_per_kwh"
    spread = high[price_field] - low[price_field]
    moves = [r for r in commercial if r["price_yoy_pct"] is not None]
    largest = max(moves, key=lambda r: r["price_yoy_pct"])
    table = "".join(
        f'<tr><td>{r["price_rank"]}</td><th scope="row">{escape(r["state_name"])}</th>'
        f"<td>{r[price_field]:.2f}</td><td>{r['benchmark_gap']:+.2f}</td>"
        f"<td>{signed(r['price_yoy_pct'])}</td></tr>"
        for r in commercial
    )
    path.write_text(
        f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>U.S. electricity price monitor</title>
<style>
  * {{ box-sizing: border-box }}
  body {{ color: #172e33; background: #f5f7f3; font: 16px/1.55 system-ui, sans-serif;
    margin: 0 auto; max-width: 1080px; padding: 32px 18px 60px }}
  h1 {{ font-size: clamp(2rem, 6vw, 3.5rem); line-height: 1.1; margin: .3em 0 }}
  h2 {{ margin-top: 1.8em }}
  h3, .metric {{ margin: 0 }}
  .metric {{ font-size: 1.65rem; font-weight: 700 }}
  .grid {{ display: grid; gap: 14px;
    grid-template-columns: repeat(auto-fit,minmax(min(270px,100%),1fr)) }}
  article, .insight, .table {{ padding: 18px; background: white;
    border: 1px solid #d7e0da; border-radius: 10px }}
  .chart {{ display: flex; gap: 3px; height: 122px }}
  .month {{ flex: 1; display: flex; flex-direction: column; justify-content: flex-end;
    text-align: center; font-size: .76rem }}
  .bar {{ height: calc(100px * var(--height)); background: #17665d;
    border-radius: 3px 3px 0 0 }}
  .table {{ overflow-x: auto }}
  table {{ border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums }}
  td, th {{ padding: .45rem .6rem;
    border-bottom: 1px solid #d7e0da; text-align: right }}
  th[scope=row], th:nth-child(2) {{ text-align: left }}
  footer {{ margin-top: 28px; color: #40575a }}
</style>
<main>
  <header><p>{latest:%B %Y} · 50 states and District of Columbia</p>
  <h1>U.S. electricity price monitor</h1>
  <p>{escape(source)}</p></header>
  <section class="insight">
    <h2 style="margin-top:0">Commercial electricity prices</h2>
    <p><strong>{escape(high["state_name"])}</strong> had the highest reported average
    at {high[price_field]:.2f} ¢/kWh. The gap to {escape(low["state_name"])}, at
    {low[price_field]:.2f} ¢/kWh, was {spread:.2f} ¢/kWh.</p>
    <p><strong>{escape(largest["state_name"])}</strong> led the year-over-year
    comparison at {signed(largest["price_yoy_pct"])}. This flags a market for
    further investigation of local rates and costs.</p>
  </section>
  <h2>Sales-weighted prices by sector</h2>
  <p>Last 12 reported months. The charts share a zero baseline and price scale.</p>
  <div class="grid">{sector_charts(trends, latest)}</div>
  <h2>Commercial price rankings</h2>
  <div class="table"><table>
    <thead><tr><th>Rank</th><th>Geography</th><th>Price (¢/kWh)</th>
    <th>Gap to benchmark (¢/kWh)</th><th>YoY change</th></tr></thead>
    <tbody>{table}</tbody>
  </table></div>
  <footer>
    <p>Source <a href="https://www.eia.gov/opendata/">EIA Open Data</a>.
    Prices are nominal reported retail averages. State averages cannot determine a
    specific facility's bill. Benchmarks use total revenue divided by total sales
    for geographies reporting both measures with positive sales.
    Year-over-year change compares the same calendar
    month. Publication dates lag the calendar.</p>
    <p><a href="state_prices.csv">State history CSV</a> ·
    <a href="sector_trends.csv">Sector benchmark CSV</a> ·
    <a href="latest_scorecard.csv">Scorecard CSV</a></p>
  </footer>
</main>
</html>
""",
        encoding="utf-8",
    )
