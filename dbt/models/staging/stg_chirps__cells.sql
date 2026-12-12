-- The CHIRPS grid cells as squares, so they can be intersected with county boundaries.
select
    cell_row::int as cell_row,
    cell_col::int as cell_col,
    lon::double precision as lon,
    lat::double precision as lat,
    st_makeenvelope(lon::double precision - cell_size_deg::double precision / 2, lat::double precision - cell_size_deg::double precision / 2,
                    lon::double precision + cell_size_deg::double precision / 2, lat::double precision + cell_size_deg::double precision / 2,
                    4326)::geometry(Polygon, 4326) as geom
from {{ source('raw', 'chirps_grid') }}
