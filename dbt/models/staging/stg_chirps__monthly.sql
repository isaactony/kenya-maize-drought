{{ config(materialized='table', post_hook=["create index on {{ this }} (cell_row, cell_col)", "analyze {{ this }}"]) }}
select
    month::date as month,
    cell_row::int as cell_row,
    cell_col::int as cell_col,
    rain_mm::real as rain_mm
from {{ source('raw', 'chirps_monthly') }}
