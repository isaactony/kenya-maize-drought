select
    market_id::int as market_id,
    market,
    admin1 as province,
    admin2 as county_name_wfp,
    latitude::double precision as lat,
    longitude::double precision as lon
from {{ source('raw', 'wfp_markets') }}
