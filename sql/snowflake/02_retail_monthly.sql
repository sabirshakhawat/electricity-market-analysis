-- Grain: one calendar month, state/DC, and customer sector.
-- Cast in SQL so analysts can see the unit and type of each published measure.
create or replace view eia_retail_monthly as
select
    cast(period || '-01' as date) as month_start,
    state_code,
    state_name,
    sector_code,
    sector_name,
    cast(price as decimal(20, 6)) as price_cents_per_kwh,
    cast(sales as decimal(20, 6)) as sales_million_kwh,
    cast(revenue as decimal(20, 6)) as revenue_million_dollars,
    cast(customers as bigint) as customers
from eia_retail_raw;
