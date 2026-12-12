-- Each season across the country: how many counties had a poor season, and rainfall in the ten
-- dry counties, the maize belt and the whole country, each weighted by area.
select
    s.year,
    s.season,
    s.season_order,
    s.season_label,
    count(*) filter (where s.is_poor) as counties_poor,
    count(*) filter (where s.is_poor and d.is_dry_county) as dry_counties_poor,
    round(sum(s.rain_mm * d.area_km2) filter (where d.is_dry_county)
          / sum(s.normal_mm * d.area_km2) filter (where d.is_dry_county), 3) as dry_counties_share_of_normal,
    round(sum(s.rain_mm * d.area_km2) filter (where d.is_maize_belt)
          / sum(s.normal_mm * d.area_km2) filter (where d.is_maize_belt), 3) as maize_belt_share_of_normal,
    round(sum(s.rain_mm * d.area_km2) / sum(s.normal_mm * d.area_km2), 3) as kenya_share_of_normal
from {{ ref('mart_county_seasons') }} s
join {{ ref('dim_county') }} d using (county_code)
group by 1, 2, 3, 4
