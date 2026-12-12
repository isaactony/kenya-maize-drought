"""Export the article's download files from the marts. Usage: python -I analysis/export_csv.py <out dir>"""
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

EXPORTS = {
    "county_seasons": """select county_code, county_name, year, season, season_label, round(rain_mm::numeric, 1) as rain_mm,
        round(normal_mm::numeric, 1) as normal_mm, round(share_of_normal::numeric, 3) as share_of_normal, is_poor, rank_driest
        from marts.mart_county_seasons order by county_code, year, season""",
    "county_rainfall_monthly": """select county_code, county_name, month, round(rain_mm::numeric, 1) as rain_mm,
        round(normal_mm::numeric, 1) as normal_mm, round(share_of_normal::numeric, 3) as share_of_normal,
        round(share_of_normal_3m::numeric, 3) as share_of_normal_3m, round(share_of_normal_12m::numeric, 3) as share_of_normal_12m
        from marts.mart_county_rainfall_monthly order by county_code, month""",
    "maize_prices_monthly": """select series_id, series_name, kind, county_name, month, round(price_per_kg::numeric, 2) as price_per_kg,
        round(real_price_per_kg::numeric, 2) as real_price_per_kg_2025, quotes, markets
        from marts.mart_maize_prices_monthly order by series_id, month""",
    "season_price_response": """select year, season, season_label, round(kenya_share_of_normal::numeric, 3) as kenya_share_of_normal,
        round(maize_belt_share_of_normal::numeric, 3) as maize_belt_share_of_normal,
        round(dry_counties_share_of_normal::numeric, 3) as dry_counties_share_of_normal, rain_outcome,
        round(real_price_before::numeric, 2) as real_price_before, round(real_price_after::numeric, 2) as real_price_after,
        round(real_price_change::numeric, 3) as real_price_change
        from marts.mart_season_price_response order by year, season_order""",
    "series_splices": "select * from marts.mart_series_splices order by series_id",
    "data_quality_issues": "select * from marts.mart_data_quality_issues order by issue, source",
    "counties": """select county_code, county_name, round(area_km2::numeric, 0) as area_km2, round(normal_annual_mm::numeric, 0) as normal_annual_mm,
        dryness_rank, is_dry_county, is_maize_belt from marts.dim_county order by county_code""",
}


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with psycopg.connect(host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"], dbname=os.environ["WAREHOUSE_DB"],
                         user=os.environ["WAREHOUSE_USER"], password=os.environ["WAREHOUSE_PASSWORD"]) as conn:
        for name, sql in EXPORTS.items():
            with conn.cursor() as cur, open(out / f"{name}.csv", "wb") as f:
                with cur.copy(f"copy ({sql}) to stdout with csv header") as copy:
                    for chunk in copy:
                        f.write(chunk)
            print(name, sum(1 for _ in open(out / f"{name}.csv")) - 1, "rows")


if __name__ == "__main__":
    main(sys.argv[1])
