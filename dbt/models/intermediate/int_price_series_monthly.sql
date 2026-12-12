-- One price per series and month. Camp series combine several markets, so they take the median.
select
    series_id,
    series_name,
    kind,
    county_code,
    month,
    percentile_cont(0.5) within group (order by price_per_kg) as price_per_kg,
    count(*) as quotes,
    string_agg(distinct market, ', ' order by market) as markets
from {{ ref('int_price_quotes') }}
group by series_id, series_name, kind, county_code, month
