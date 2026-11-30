-- Which geographies have the highest commercial price in the latest month?
select state_name, price_rank, price_cents_per_kwh, benchmark_gap, price_yoy_pct
from eia_latest_scorecard
where sector_code = 'COM'
order by price_rank, state_name;

-- Which commercial prices are rising fastest, compared to the same month a year ago?
select state_name, month_start, price_cents_per_kwh, prior_year_price, price_yoy_pct
from eia_latest_scorecard
where sector_code = 'COM' and price_yoy_pct is not null
order by price_yoy_pct desc, state_name
limit 10;

-- Compare the sales-weighted price across customer sectors over time.
select month_start, sector_code, weighted_price_cents_per_kwh, price_yoy_pct
from eia_sector_trends
order by month_start, sector_code;
