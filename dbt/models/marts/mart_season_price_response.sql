-- For every rainy season since prices begin, the change in the real wholesale maize price from the
-- three months before the season to the six months after it ends, alongside that season's rainfall
-- and the season before it. A season is poor when Kenya as a whole, weighted by area, gets less than
-- 80% of its normal rain. Uses the average of the Nairobi, Eldoret and Kisumu wholesale series.
with seasons as (
    select
        year, season, season_order, season_label, kenya_share_of_normal, dry_counties_share_of_normal, maize_belt_share_of_normal,
        lag(kenya_share_of_normal) over (order by year, season_order) as previous_season_share,
        make_date(year, case season when 'Long rains' then 3 else 10 end, 1) as season_start
    from {{ ref('mart_seasons_national') }}
),
wholesale as (
    select month, avg(real_price_per_kg) as real_price
    from {{ ref('mart_maize_prices_monthly') }}
    where series_id in ('nairobi', 'eldoret', 'kisumu') and real_price_per_kg is not null
    group by month
),
windows as (
    select
        s.*,
        (select avg(real_price) from wholesale w
          where w.month between s.season_start - interval '3 months' and s.season_start - interval '1 month') as price_before,
        (select avg(real_price) from wholesale w
          where w.month between s.season_start + interval '3 months' and s.season_start + interval '8 months') as price_after,
        (select max(real_price) from wholesale w
          where w.month between s.season_start and s.season_start + interval '11 months') as peak_within_year
    from seasons s
)
select
    year, season, season_order, season_label,
    kenya_share_of_normal, previous_season_share, dry_counties_share_of_normal, maize_belt_share_of_normal,
    case when kenya_share_of_normal < 0.8 then 'Poor season' else 'Normal or wet season' end as rain_outcome,
    round(price_before::numeric, 1) as real_price_before,
    round(price_after::numeric, 1) as real_price_after,
    round((price_after / price_before - 1)::numeric, 3) as real_price_change,
    round(peak_within_year::numeric, 1) as real_peak_within_year
from windows
where price_before is not null and price_after is not null
