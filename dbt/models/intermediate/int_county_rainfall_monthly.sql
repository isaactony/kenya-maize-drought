{{ config(pre_hook=["set max_parallel_workers_per_gather = 6"]) }}
-- Area-weighted rainfall for every county and month.
select
    w.county_code,
    m.month,
    sum(w.weight * m.rain_mm) as rain_mm,
    count(*) as cells
from {{ ref('int_cell_county_weights') }} w
join {{ ref('stg_chirps__monthly') }} m using (cell_row, cell_col)
group by w.county_code, m.month
