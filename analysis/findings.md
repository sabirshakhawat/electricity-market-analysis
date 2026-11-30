# Electricity market findings

For each finding record:

- Business question and intended decision.
- SQL filename and reporting period.
- Metric definition and grain.
- Observed result with units.
- Data-quality checks performed.
- Interpretation and potential business action.
- Limitations and alternative explanations.

## September 2026 snapshot

The EIA extraction contains 14,229 observations for January 2019 through
September 2026. Each row covers a month, one of the 50 states or DC, and one
customer sector. These results came from the shared SQL models run in DuckDB
against a fresh EIA extract.

- **Commercial price levels vary substantially.** Hawaii led at 45.06¢/kWh,
  while North Dakota was lowest at 7.79¢/kWh. The 37.27¢/kWh spread supports
  using location-specific assumptions in an initial facility-cost screen.
- **High rates and fast increases coincided in Hawaii.** Hawaii's commercial
  price rose 28.41% compared with September 2025, the largest percentage rise
  among the included geographies. The sales-weighted commercial benchmark
  rose 2.49% to 14.27¢/kWh, using all 51 geographies for September 2026.
- **Sector benchmarks tell different stories.** Residential prices were
  18.17¢/kWh, up 0.66% year over year. Industrial prices were lower at
  9.52¢/kWh, but rose faster at 6.92%.

Coverage and key checks passed for the full monthly grid. The rank comes from
`eia_latest_scorecard`, and the benchmark comes from `eia_sector_trends`
using matched revenue and positive sales. State averages are nominal prices.
They support screening and prioritization. A facility estimate still needs
its utility tariff, demand charges, and load profile. These results do not
identify what caused the observed price changes.
