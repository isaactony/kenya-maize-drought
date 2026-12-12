-- Every problem found in the sources, one row per case.
with dup_units as (
    select k.market, k.month, k.price_per_kg as per_kg_quote, b.price_per_kg as bag_quote_per_kg
    from {{ ref('stg_wfp__prices') }} k
    join {{ ref('stg_wfp__prices') }} b on b.market = k.market and b.month = k.month and b.pricetype = k.pricetype
    where k.pricetype = 'Wholesale' and k.commodity like 'Maize%' and k.unit = 'KG'
      and b.commodity like 'Maize%' and b.unit = '90 KG' and b.commodity not like '%flour%'
),
market_points as (
    select m.market, m.county_name_wfp, c.county_name as county_by_point
    from {{ ref('stg_wfp__markets') }} m
    left join {{ ref('stg_boundaries__counties') }} c on st_contains(c.geom, st_setsrid(st_point(m.lon, m.lat), 4326))
    where m.lat is not null
),
gaps as (
    select series_name, month from {{ ref('mart_maize_prices_monthly') }} where price_per_kg is null
)
select 'Price quotes with no market coordinates' as issue, 'WFP prices' as source,
       market || ': ' || count(*) || ' quotes' as detail
from {{ ref('stg_wfp__prices') }} where lat is null group by market

union all
select 'Per-kg and per-bag wholesale quotes differ by more than 25%', 'WFP prices',
       market || ', ' || to_char(month, 'Mon YYYY') || ': ' || round(per_kg_quote, 1) || ' a kg against '
       || round(bag_quote_per_kg, 1) || ' a kg from the 90 kg bag'
from dup_units where abs(bag_quote_per_kg / per_kg_quote - 1) > 0.25

union all
select 'Market coordinates fall in a different county from the one WFP gives', 'WFP markets',
       market || ': ' || county_name_wfp || ' in the file, ' || coalesce(county_by_point, 'no county') || ' by its coordinates'
from market_points
where county_by_point is null
   or regexp_replace(lower(county_name_wfp), '[^a-z]', '', 'g') <> regexp_replace(lower(county_by_point), '[^a-z]', '', 'g')

union all
select 'Months missing inside a price series', 'WFP prices',
       series_name || ': ' || count(*) || ' months, ' || to_char(min(month), 'Mon YYYY') || ' to ' || to_char(max(month), 'Mon YYYY')
from gaps group by series_name

union all
select 'Series switches market or unit', 'WFP prices',
       series_name || ': ' || old_source || ' to ' || new_source || ' from ' || to_char(switch_month, 'Mon YYYY')
from {{ ref('mart_series_splices') }}

union all
select 'Rainfall figure still preliminary', 'WFP rainfall', count(*) || ' dekads from ' || to_char(min(dekad_start), 'DD Mon YYYY')
from {{ ref('stg_wfp__rainfall') }} where version <> 'final' having count(*) > 0

union all
select 'No consumer price index for the year, so no real price', 'World Bank CPI', y::text
from generate_series(2006, extract(year from current_date)::int) y
where y not in (select year from {{ ref('stg_worldbank__cpi') }})
  and y <= (select extract(year from max(month)) from {{ ref('stg_wfp__prices') }})
