-- Use total revenue / total sales for the 50 states plus DC. This weights by
-- electricity sold. AVG(state price) would weight every geography equally.
-- Both EIA measures are in millions. Multiply dollars/kWh by 100 for cents/kWh.
-- Use paired revenue and sales to keep a missing denominator from inflating
-- the benchmark. Expose how many geographies contributed.
create or replace view eia_sector_trends as
with monthly as (
    select
        month_start,
        sector_code,
        12 * year(month_start) + month(month_start) as month_index,
        100.0 * sum(case when sales_million_kwh > 0 then revenue_million_dollars end) /
            nullif(sum(case when revenue_million_dollars is not null
                and sales_million_kwh > 0 then sales_million_kwh end), 0)
            as weighted_price_cents_per_kwh,
        sum(sales_million_kwh) as sales_million_kwh,
        count(case when revenue_million_dollars is not null and sales_million_kwh > 0
            then 1 end) as benchmark_geographies
    from eia_retail_monthly
    group by month_start, sector_code
)
select
    m.month_start,
    m.sector_code,
    m.weighted_price_cents_per_kwh,
    100.0 * (m.weighted_price_cents_per_kwh /
        nullif(p.weighted_price_cents_per_kwh, 0) - 1) as price_yoy_pct,
    m.sales_million_kwh,
    m.benchmark_geographies
from monthly as m
left join monthly as p
    on m.sector_code = p.sector_code
    and m.month_index = p.month_index + 12;
