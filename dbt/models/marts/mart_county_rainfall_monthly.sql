{% set y0, y1 = var('normal_from_year'), var('normal_to_year') %}
-- Monthly rainfall for every county against its 1991-2020 normal, with three- and six-month totals.
with r as (
    select county_code, month, rain_mm, extract(month from month)::int as month_of_year
    from {{ ref('int_county_rainfall_monthly') }}
),
normals as (
    select county_code, month_of_year, avg(rain_mm) as normal_mm
    from r where extract(year from month) between {{ y0 }} and {{ y1 }}
    group by county_code, month_of_year
),
joined as (
    select r.county_code, r.month, r.month_of_year, r.rain_mm, n.normal_mm
    from r join normals n using (county_code, month_of_year)
)
select
    j.county_code,
    c.county_name,
    j.month,
    round(j.rain_mm::numeric, 1) as rain_mm,
    round(j.normal_mm::numeric, 1) as normal_mm,
    round((j.rain_mm / nullif(j.normal_mm, 0))::numeric, 3) as share_of_normal,
    round((sum(j.rain_mm) over w3)::numeric, 1) as rain_3m_mm,
    round((sum(j.normal_mm) over w3)::numeric, 1) as normal_3m_mm,
    round((sum(j.rain_mm) over w3 / nullif(sum(j.normal_mm) over w3, 0))::numeric, 3) as share_of_normal_3m,
    round((sum(j.rain_mm) over w6 / nullif(sum(j.normal_mm) over w6, 0))::numeric, 3) as share_of_normal_6m,
    round((sum(j.rain_mm) over w12 / nullif(sum(j.normal_mm) over w12, 0))::numeric, 3) as share_of_normal_12m
from joined j
join {{ ref('counties') }} c using (county_code)
window
    w3 as (partition by j.county_code order by j.month rows between 2 preceding and current row),
    w6 as (partition by j.county_code order by j.month rows between 5 preceding and current row),
    w12 as (partition by j.county_code order by j.month rows between 11 preceding and current row)
