-- The rainfall built here against WFP's own CHIRPS v2 indicators for the counties WFP publishes:
-- three-month rainfall as a share of normal, correlated over every month both have.
with wfp as (
    select c.county_code, date_trunc('month', w.dekad_start)::date as month, w.pct_3m / 100 as wfp_share
    from {{ ref('stg_wfp__rainfall') }} w
    join {{ ref('stg_boundaries__counties') }} c on c.source_code = w.source_code
    where extract(day from w.dekad_start) = 21 and w.version = 'final' and w.pct_3m is not null
)
select
    r.county_code,
    r.county_name,
    round(corr(w.wfp_share, r.share_of_normal_3m)::numeric, 3) as correlation,
    count(*) as months
from wfp w
join {{ ref('mart_county_rainfall_monthly') }} r using (county_code, month)
group by 1, 2
