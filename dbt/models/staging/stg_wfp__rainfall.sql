-- WFP's own CHIRPS-based indicators, kept to cross-check the county rainfall built here. Only the
-- counties WFP publishes at admin level 1 are used. r3q is the last three months as a percentage of WFP's average.
select
    date::date as dekad_start,
    pcode as source_code,
    r3h::double precision as rain_3m_mm,
    r3h_avg::double precision as normal_3m_mm,
    r3q::double precision as pct_3m,
    version
from {{ source('raw', 'wfp_rainfall_subnational') }}
where adm_level = '1'
