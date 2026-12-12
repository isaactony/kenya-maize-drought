-- Every county needs a rainfall figure for every month of CHIRPS data.
with expected as (
    select c.county_code, m.month
    from {{ ref('counties') }} c, (select distinct month from {{ ref('stg_chirps__monthly') }}) m
)
select e.* from expected e
left join {{ ref('int_county_rainfall_monthly') }} r using (county_code, month)
where r.rain_mm is null
