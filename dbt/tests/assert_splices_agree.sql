{{ config(severity='warn') }}
-- Where a series switches source, the old and new source should give similar prices in the months
-- both were quoted. Warns rather than fails, since a few overlap months can be noisy.
select * from {{ ref('mart_series_splices') }}
where overlap_months = 0 or mean_ratio not between 0.8 and 1.25
