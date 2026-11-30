-- Rank geographies inside each sector for the same published month.
-- DENSE_RANK gives equal prices the same rank. Keep the spread in cents/kWh,
-- while the year-over-year column in the source view stays a percentage.
create or replace view eia_latest_scorecard as
select
    p.*,
    dense_rank() over (
        partition by p.sector_code order by p.price_cents_per_kwh desc
    ) as price_rank,
    t.weighted_price_cents_per_kwh as benchmark_cents_per_kwh,
    p.price_cents_per_kwh - t.weighted_price_cents_per_kwh as benchmark_gap
from eia_state_prices p
join eia_sector_trends t
    on p.month_start = t.month_start and p.sector_code = t.sector_code
where p.month_start = (select max(month_start) from eia_retail_monthly);
