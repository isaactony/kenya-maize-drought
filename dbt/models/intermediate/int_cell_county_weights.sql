-- How much of each county every CHIRPS cell covers. A county's rainfall is the area-weighted mean of
-- the cells that overlap it, so a cell on a boundary is shared between the counties it straddles.
-- Only cells that carry data are used, which leaves out cells over the sea and Lake Victoria's open water.
with land_cells as (
    select distinct cell_row, cell_col from {{ ref('stg_chirps__monthly') }} where month = '2000-01-01'
),
cell_overlaps as (
    select
        c.county_code,
        g.cell_row,
        g.cell_col,
        st_area(st_intersection(g.geom, c.geom)::geography) as overlap_m2
    from {{ ref('stg_chirps__cells') }} g
    join land_cells l using (cell_row, cell_col)
    join {{ ref('stg_boundaries__counties') }} c on st_intersects(g.geom, c.geom)
)
select
    county_code,
    cell_row,
    cell_col,
    overlap_m2,
    overlap_m2 / sum(overlap_m2) over (partition by county_code) as weight
from cell_overlaps
where overlap_m2 > 0
