# Maize prices and rainfall in Kenya

County rainfall for every month since 1991, built from CHIRPS satellite estimates, lined up against WFP's
maize prices from 2006 to 2026 to see what happens to the price after a failed rainy season.

Write-up: https://isaactony.github.io/projects/kenya-maize-drought/

## Sources

| Data | Source | Licence |
| --- | --- | --- |
| Market food prices for Kenya, 2006 to 2026, and market locations | World Food Programme via HDX | CC BY-IGO |
| Monthly rainfall for Africa at 0.05°, CHIRPS v3.0, 1991-01 to 2026-10 | Climate Hazards Center, UC Santa Barbara | see the CHC's terms |
| Rainfall indicators at subnational level (CHIRPS v2), used as a cross-check | WFP via HDX | CC BY |
| County boundaries | OCHA COD-AB via HDX | CC BY-IGO |
| Consumer price index for Kenya (FP.CPI.TOTL) | World Bank | CC BY 4.0 |

The files are not in this repository. `data/raw/SHA256SUMS` lists the exact versions used.

## How it fits together

- `ingest/fetch_chirps.py` reads each monthly CHIRPS GeoTIFF over HTTP and fetches only the 170 by 210 cell window
  that covers Kenya, about 150 KB a month instead of the whole continent.
- `ingest/load_raw.py` loads every source into a `raw` schema as text (CHIRPS as one row per cell per month,
  14.4 million rows) and records each source's SHA-256 so unchanged files are skipped.
- `dbt/` builds everything else in Postgres 16 with PostGIS 3.7:
  - `int_cell_county_weights` weights each CHIRPS cell by the area it shares with each county
  - `mart_county_rainfall_monthly` and `mart_county_seasons` compare every month and season with its 1991-2020 normal
  - `seeds/price_series.csv` says which WFP market, unit and price type make up each series over which dates,
    and `mart_series_splices` reports how the old and new series compare where they overlap
  - `mart_maize_prices_monthly` deflates prices to 2025 shillings with the World Bank CPI
  - `mart_season_price_response` compares the real wholesale price before and after every season since 2006
  - `mart_data_quality_issues` lists every problem found in the sources, one row per case
- Tests check that county weights sum to one, that every county has every month, and that three-month rainfall
  correlates at 0.85 or more with WFP's own figures in every county they publish.
- `metabase/` defines four dashboards as YAML and deploys them through the Metabase API.
- `analysis/charts.py` draws the article's charts and `analysis/export_csv.py` writes its download files.

## Running it

```bash
docker compose up -d
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -I ingest/fetch_chirps.py data/raw/chirps 1991-01 2026-10
.venv/bin/python -I ingest/load_raw.py data/raw
set -a && . ./.env && set +a && (cd dbt && ../.venv/bin/dbt build --profiles-dir .)
.venv/bin/python -I metabase/connect.py
.venv/bin/python -I metabase/deploy.py --prune
.venv/bin/python -I analysis/charts.py docs/charts
```

The WFP, HDX boundary and World Bank files go in `data/raw/` under the names in `SHA256SUMS`.
`.env` needs `WAREHOUSE_PASSWORD`, `METABASE_READER_PASSWORD`, `MB_URL` and `MB_API_KEY`.
