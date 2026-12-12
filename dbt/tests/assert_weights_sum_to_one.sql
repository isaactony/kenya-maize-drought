-- Every county's cell weights must add up to one, or its rainfall would be scaled.
select county_code, sum(weight) as total
from {{ ref('int_cell_county_weights') }}
group by county_code
having abs(sum(weight) - 1) > 1e-9
