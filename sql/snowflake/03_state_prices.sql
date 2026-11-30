-- A calendar month index gives an exact year-over-year join, even with a
-- missing observation. Joining by row position could use the wrong month.
create or replace view eia_state_prices as
with indexed as (
    select *, 12 * year(month_start) + month(month_start) as month_index
    from eia_retail_monthly
)
select
    current_month.month_start,
    current_month.state_code,
    current_month.state_name,
    current_month.sector_code,
    current_month.sector_name,
    current_month.price_cents_per_kwh,
    prior_year.price_cents_per_kwh as prior_year_price,
    100.0 * (current_month.price_cents_per_kwh /
        nullif(prior_year.price_cents_per_kwh, 0) - 1) as price_yoy_pct,
    current_month.sales_million_kwh,
    current_month.revenue_million_dollars,
    current_month.customers
from indexed as current_month
left join indexed as prior_year
    on current_month.state_code = prior_year.state_code
    and current_month.sector_code = prior_year.sector_code
    and current_month.month_index = prior_year.month_index + 12;
