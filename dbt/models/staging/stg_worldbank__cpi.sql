select year::int as year, value::double precision as cpi
from {{ source('raw', 'worldbank_cpi') }}
where value is not null
