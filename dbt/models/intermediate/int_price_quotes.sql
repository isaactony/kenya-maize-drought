-- The quotes that make up each price series. A series can change market or unit over time (WFP
-- renamed several wholesale markets and moved to 90 kg bags in 2021), so the seed gives each source
-- series the dates it is used for.
select
    s.series_id,
    s.series_name,
    s.kind,
    s.county_code,
    p.month,
    p.market,
    p.commodity,
    p.unit,
    p.price,
    p.price_per_kg
from {{ ref('stg_wfp__prices') }} p
join {{ ref('price_series') }} s
  on s.market = p.market and s.commodity = p.commodity and s.unit = p.unit
 and s.pricetype = p.pricetype and s.priceflag = p.priceflag
 and p.price_date between s.valid_from and s.valid_to
