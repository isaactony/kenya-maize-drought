{% set y0, y1 = var('normal_from_year'), var('normal_to_year') %}
-- Counties with their area and normal annual rainfall. The ten driest by 1991-2020 rainfall are
-- grouped as the dry counties used throughout. The maize belt is five western and Rift Valley counties
-- that grow a large share of Kenya's maize (seeds/maize_belt.csv).
with annual as (
    select county_code, extract(year from month) as year, sum(rain_mm) as rain_mm
    from {{ ref('int_county_rainfall_monthly') }}
    where extract(year from month) between {{ y0 }} and {{ y1 }}
    group by 1, 2
),
normal as (
    select county_code, avg(rain_mm) as normal_annual_mm from annual group by 1
)
select
    c.county_code,
    c.county_name,
    round((st_area(c.geom::geography) / 1e6)::numeric) as area_km2,
    round(n.normal_annual_mm::numeric) as normal_annual_mm,
    rank() over (order by n.normal_annual_mm) as dryness_rank,
    rank() over (order by n.normal_annual_mm) <= 10 as is_dry_county,
    m.county_code is not null as is_maize_belt
from {{ ref('stg_boundaries__counties') }} c
join normal n using (county_code)
left join {{ ref('maize_belt') }} m using (county_code)
