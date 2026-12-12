-- Kenya's two rainy seasons for every county and year: the long rains (March to May) and the short
-- rains (October to December), each against the county's 1991-2020 normal for the same months.
with s as (
    select
        county_code,
        county_name,
        extract(year from month)::int as year,
        case when extract(month from month) between 3 and 5 then 'Long rains'
             when extract(month from month) between 10 and 12 then 'Short rains' end as season,
        rain_mm,
        normal_mm
    from {{ ref('mart_county_rainfall_monthly') }}
),
totals as (
    select county_code, county_name, year, season, sum(rain_mm) as rain_mm, sum(normal_mm) as normal_mm, count(*) as months
    from s where season is not null
    group by 1, 2, 3, 4
)
select
    county_code,
    county_name,
    year,
    season,
    case season when 'Long rains' then 1 else 2 end as season_order,
    year || ' ' || lower(season) as season_label,
    rain_mm,
    normal_mm,
    round(rain_mm / nullif(normal_mm, 0), 3) as share_of_normal,
    rain_mm / nullif(normal_mm, 0) < {{ var('poor_season_share') }} as is_poor,
    rank() over (partition by county_code, season order by rain_mm / nullif(normal_mm, 0)) as rank_driest
from totals
where months = 3
