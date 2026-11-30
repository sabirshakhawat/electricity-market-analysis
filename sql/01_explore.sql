-- Inspect the typed records and establish their reporting range.
select *
from analytics.retail_monthly
order by month_start, state_code, sector_code
limit 20;

select min(month_start) as first_month, max(month_start) as last_month,
       count(*) as observations, count(distinct state_code) as geographies
from analytics.retail_monthly;

-- Compare sector coverage. The project includes 50 states plus DC.
select sector_code, count(*) as observations,
       count(distinct month_start) as reporting_months,
       count(distinct state_code) as geographies
from analytics.retail_monthly
group by sector_code
order by sector_code;

-- A healthy snapshot returns zero rows. Duplicate keys can inflate totals.
select month_start, state_code, sector_code, count(*) as copies
from analytics.retail_monthly
group by month_start, state_code, sector_code
having count(*) > 1
order by month_start, state_code, sector_code;

-- Surface incomplete months or unexpected sector codes. The loader separately
-- checks for calendar gaps and validates every code in the full history.
select month_start,
       count(distinct case when sector_code = 'RES' then state_code end) as residential,
       count(distinct case when sector_code = 'COM' then state_code end) as commercial,
       count(distinct case when sector_code = 'IND' then state_code end) as industrial,
       count(*) as observations
from analytics.retail_monthly
group by month_start
having residential <> 51 or commercial <> 51 or industrial <> 51
    or observations <> 153
order by month_start;

-- Null is missing; zero is a reported value. Count them separately so the
-- analyst can decide whether a metric is usable before aggregating.
select sector_code,
       count(*) - count(price_cents_per_kwh) as missing_price,
       count(case when price_cents_per_kwh = 0 then 1 end) as zero_price,
       count(*) - count(sales_million_kwh) as missing_sales,
       count(case when sales_million_kwh = 0 then 1 end) as zero_sales,
       count(*) - count(revenue_million_dollars) as missing_revenue,
       count(case when revenue_million_dollars = 0 then 1 end) as zero_revenue,
       count(*) - count(customers) as missing_customers,
       count(case when customers = 0 then 1 end) as zero_customers
from analytics.retail_monthly
group by sector_code
order by sector_code;
