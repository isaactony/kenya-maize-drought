{% set ref_year = var('real_price_year') %}
-- Maize prices per kilogram for every series and month from its first to its last quote, with gaps
-- left empty. Real prices restate each year's shillings in {{ ref_year }} shillings using the annual CPI,
-- so years without a CPI figure have no real price.
with bounds as (
    select series_id, min(month) as first_month, max(month) as last_month from {{ ref('int_price_series_monthly') }} group by 1
),
spine as (
    select b.series_id, gs::date as month
    from bounds b, generate_series(b.first_month, b.last_month, interval '1 month') gs
),
series as (
    select distinct series_id, series_name, kind, county_code from {{ ref('price_series') }}
),
cpi as (
    select c.year, c.cpi, r.cpi as cpi_ref
    from {{ ref('stg_worldbank__cpi') }} c
    cross join (select cpi from {{ ref('stg_worldbank__cpi') }} where year = {{ ref_year }}) r
),
prices as (
    select
        sp.series_id, s.series_name, s.kind, s.county_code, c.county_name, sp.month,
        p.price_per_kg, p.quotes, p.markets,
        p.price_per_kg * cpi.cpi_ref / cpi.cpi as real_price_per_kg
    from spine sp
    join series s using (series_id)
    join {{ ref('counties') }} c using (county_code)
    left join {{ ref('int_price_series_monthly') }} p using (series_id, month)
    left join cpi on cpi.year = extract(year from sp.month)
)
select
    p.*,
    round((p.price_per_kg / nullif(lag(p.price_per_kg, 12) over w, 0) - 1)::numeric, 3) as change_on_year,
    r.share_of_normal_3m as county_rain_share_3m,
    r.share_of_normal_6m as county_rain_share_6m,
    r.share_of_normal_12m as county_rain_share_12m
from prices p
left join {{ ref('mart_county_rainfall_monthly') }} r using (county_code, month)
window w as (partition by p.series_id order by p.month)
