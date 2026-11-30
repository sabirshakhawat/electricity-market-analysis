-- 1. Where are commercial prices highest in the latest reported month?
-- Rank by price within one month and sector. Equal prices share a rank.
select month_start, state_code, state_name, price_cents_per_kwh,
       dense_rank() over (order by price_cents_per_kwh desc) as price_rank
from analytics.retail_monthly
where sector_code = 'COM' and price_cents_per_kwh is not null
  and month_start = (select max(month_start) from analytics.retail_monthly)
order by price_rank, state_code;

-- 2. Which ten geographies had the largest commercial price increases?
-- The model matches the same calendar month one year earlier. Show the
-- input prices alongside the percentage so the reader can verify it.
select month_start, state_code, state_name, price_cents_per_kwh,
       previous_year_price, price_yoy_percent
from analytics.market_trends
where sector_code = 'COM' and price_yoy_percent > 0
  and month_start = (select max(month_start) from analytics.retail_monthly)
order by price_yoy_percent desc, state_code
limit 10;

-- 3. How do commercial electricity sales vary by calendar month across years?
-- SUM is the total sold across the 50 states and DC, in million kWh. The
-- month number makes January comparable across years. Incomplete totals stay
-- null, and coverage makes the reason visible to Tableau or a SQL reader.
with monthly_sales as (
    select month_start, count(*) as source_rows,
           count(distinct case when sales_million_kwh is not null
                               then state_code end) as geographies_reporting,
           sum(sales_million_kwh) as sales_million_kwh
    from analytics.retail_monthly
    where sector_code = 'COM'
    group by month_start
)
select month_start, year(month_start) as calendar_year,
       month(month_start) as calendar_month, geographies_reporting,
       case when source_rows = 51 and geographies_reporting = 51
            then sales_million_kwh end as commercial_sales_million_kwh
from monthly_sales
order by calendar_month, calendar_year;

-- 4. Which commercial prices varied most over the last 12 reported months?
-- Use population standard deviation because these 12 months are the entire
-- window being described. Its unit is cents/kWh. Require 12 distinct calendar
-- months with prices, so missing months or duplicates cannot skew comparisons.
with latest as (
    select max(month_start) as last_month from analytics.retail_monthly
), recent as (
    select sales.*
    from analytics.retail_monthly as sales
    cross join latest
    where sales.sector_code = 'COM' and sales.price_cents_per_kwh is not null
      and 12 * year(latest.last_month) + month(latest.last_month)
          - (12 * year(sales.month_start) + month(sales.month_start))
          between 0 and 11
)
select state_code, state_name, min(month_start) as window_start,
       max(month_start) as window_end, count(*) as priced_months,
       avg(price_cents_per_kwh) as mean_price_cents_per_kwh,
       stddev_pop(price_cents_per_kwh) as volatility_cents_per_kwh
from recent
group by state_code, state_name
having count(*) = 12 and count(distinct month_start) = 12
order by volatility_cents_per_kwh desc, state_code;

-- 5. Does reported price reconcile to revenue divided by sales?
-- Both measures are in millions. Multiply dollars/kWh by 100 to get cents.
-- Show uncheckable rows separately through the status field. Use EIA's
-- two-decimal reported price precision for comparison and retain the raw gap.
-- A difference warrants investigation of source rounding and methodology.
with implied as (
    select month_start, state_code, state_name, sector_code, price_cents_per_kwh,
           sales_million_kwh, revenue_million_dollars,
           case when sales_million_kwh > 0 and revenue_million_dollars is not null
                then 100.0 * revenue_million_dollars / nullif(sales_million_kwh, 0)
           end as implied_cents_per_kwh
    from analytics.retail_monthly
), comparisons as (
    select *, abs(implied_cents_per_kwh - price_cents_per_kwh) as absolute_gap,
           case when implied_cents_per_kwh is null or price_cents_per_kwh is null
                    then 'not comparable'
                when round(implied_cents_per_kwh, 2) = round(price_cents_per_kwh, 2)
                    then 'matches at 2 decimals'
                else 'review difference' end as reconciliation_status
    from implied
)
select *
from comparisons
order by case when reconciliation_status = 'not comparable' then 1 else 0 end,
         absolute_gap desc nulls last, month_start, state_code, sector_code;
