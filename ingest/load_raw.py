"""Load the downloaded source files into the warehouse's raw schema, as delivered.

Usage: python -I ingest/load_raw.py data/raw

Every attribute is stored as text so a malformed value can never stop a load. Boundaries are stored as
WKT text. The CHIRPS rainfall grids become two tables: one row per grid cell (its centre and size) and
one row per cell and month. Each source's SHA-256 goes into raw._loads, and an unchanged source is skipped.
For the CHIRPS folder the hash covers every file in it, in name order.
"""
import csv
import hashlib
import io
import os
import re
import sys
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import psycopg
import rasterio
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def connect():
    return psycopg.connect(
        host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"],
        dbname=os.environ["WAREHOUSE_DB"], user=os.environ["WAREHOUSE_USER"],
        password=os.environ["WAREHOUSE_PASSWORD"],
    )


def sha256(paths):
    h = hashlib.sha256()
    for path in paths:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


def copy_rows(cur, table, columns, rows):
    """Replace a raw table's contents with rows of text values."""
    cols = ", ".join(f'"{c}"' for c in columns)
    cur.execute(f"drop table if exists raw.{table}")
    cur.execute(f"create table raw.{table} ({', '.join(f'{chr(34)}{c}{chr(34)} text' for c in columns)})")
    n = 0
    with cur.copy(f"copy raw.{table} ({cols}) from stdin") as cp:
        for r in rows:
            cp.write_row([None if v is None or v == "" else str(v) for v in r])
            n += 1
    return n


def csv_file(path):
    f = open(path, newline="", encoding="utf-8-sig")
    reader = csv.reader(f)
    header = [h.strip().lower() for h in next(reader)]
    return header, reader


def boundaries(path):
    """Counties (admin1) and sub-counties (admin2) in one table."""
    out = []
    with zipfile.ZipFile(path) as z:
        for level in (1, 2):
            g = gpd.read_file(io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith(f"admin{level}.geojson")))))
            for _, r in g.iterrows():
                out.append((level, r[f"adm{level}_pcode"], r[f"adm{level}_name"], r[f"adm{level}_srcid"],
                            r["adm1_pcode"] if level == 2 else None, r.geometry.wkt))
    return ["admin_level", "pcode", "name", "source_code", "parent_pcode", "geometry_wkt"], out


def worldbank(path):
    """The World Bank API's JSON: a paging header, then one record per year."""
    import json
    records = json.load(open(path))[1]
    return ["indicator", "country", "year", "value"], (
        (r["indicator"]["id"], r["countryiso3code"], r["date"], r["value"]) for r in records)


def chirps_files(folder):
    return sorted(Path(folder).glob("chirps-v3.0.*.tif"))


def chirps_grid(folder):
    """One row per cell of the (identical) grid every monthly file uses."""
    first = chirps_files(folder)[0]
    with rasterio.open(first) as r:
        rows, cols = np.indices((r.height, r.width))
        xs, ys = rasterio.transform.xy(r.transform, rows.ravel(), cols.ravel(), offset="center")
        size = r.res[0]
        transform = r.transform
    for f in chirps_files(folder):
        with rasterio.open(f) as r:
            if r.transform != transform:
                raise ValueError(f"{f.name} is on a different grid")
    return ["cell_row", "cell_col", "lon", "lat", "cell_size_deg"], (
        (int(rr), int(cc), round(x, 5), round(y, 5), size) for rr, cc, x, y in zip(rows.ravel(), cols.ravel(), xs, ys))


def chirps_monthly(folder):
    """Rainfall in millimetres for every cell and month. Cells with no data (sea) are left out."""
    def rows():
        for f in chirps_files(folder):
            y, m = re.search(r"(\d{4})\.(\d{2})\.tif$", f.name).groups()
            with rasterio.open(f) as r:
                a = r.read(1)
            rr, cc = np.nonzero(a > -9999)
            for i, j, v in zip(rr, cc, a[rr, cc]):
                yield f"{y}-{m}-01", int(i), int(j), round(float(v), 3), f.name
    return ["month", "cell_row", "cell_col", "rain_mm", "file_name"], rows()


SOURCES = [
    ("wfp_food_prices_ken.csv", "wfp_prices", csv_file),
    ("wfp_markets_ken.csv", "wfp_markets", csv_file),
    ("ken-rainfall-subnat-full.csv", "wfp_rainfall_subnational", csv_file),
    ("ken_admin_boundaries.geojson.zip", "admin_boundaries", boundaries),
    ("worldbank_cpi_ken.json", "worldbank_cpi", worldbank),
    ("chirps", "chirps_grid", chirps_grid),
    ("chirps", "chirps_monthly", chirps_monthly),
]


def main(raw_dir):
    raw_dir = Path(raw_dir)
    with connect() as conn, conn.cursor() as cur:
        cur.execute("create table if not exists raw._loads (source text, table_name text, sha256 text, bytes bigint,"
                    " file_count int, row_count bigint, loaded_at timestamptz default now(), primary key (source, table_name))")
        for source, table, reader in SOURCES:
            path = raw_dir / source
            files = chirps_files(path) if path.is_dir() else [path] if path.exists() else []
            if not files:
                print(f"skip  {source}: not downloaded")
                continue
            digest = sha256(files)
            cur.execute("select sha256 from raw._loads where source = %s and table_name = %s", (source, table))
            if (row := cur.fetchone()) and row[0] == digest:
                print(f"same  {source} -> raw.{table}")
                continue
            columns, rows = reader(path)
            n = copy_rows(cur, table, columns, rows)
            cur.execute("insert into raw._loads (source, table_name, sha256, bytes, file_count, row_count)"
                        " values (%s, %s, %s, %s, %s, %s) on conflict (source, table_name) do update set"
                        " sha256 = excluded.sha256, bytes = excluded.bytes, file_count = excluded.file_count,"
                        " row_count = excluded.row_count, loaded_at = now()",
                        (source, table, digest, sum(f.stat().st_size for f in files), len(files), n))
            conn.commit()
            print(f"load  {source} -> raw.{table}: {n:,} rows from {len(files)} file(s)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "data" / "raw")
