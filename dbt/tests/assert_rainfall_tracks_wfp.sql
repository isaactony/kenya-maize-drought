-- WFP publishes its own CHIRPS-based rainfall for a few counties. Its figures use CHIRPS v2 and a
-- different average, so the levels differ, but three-month rainfall as a share of normal should move
-- together. Fails for any county where the correlation is below 0.85.
select * from {{ ref('mart_rainfall_crosscheck') }} where correlation < 0.85
