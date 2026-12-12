-- Every WFP price quote, typed, with the price restated per kilogram where the unit is a weight.
select
    p.date::date as price_date,
    date_trunc('month', p.date::date)::date as month,
    p.market_id::int as market_id,
    p.market,
    p.admin1 as province,
    p.admin2 as county_name_wfp,
    p.latitude::double precision as lat,
    p.longitude::double precision as lon,
    p.category,
    p.commodity,
    p.unit,
    p.priceflag,
    p.pricetype,
    p.currency,
    p.price::numeric as price,
    p.usdprice::numeric as price_usd,
    u.kg as unit_kg,
    p.price::numeric / u.kg as price_per_kg
from {{ source('raw', 'wfp_prices') }} p
left join {{ ref('units') }} u on u.unit = p.unit
