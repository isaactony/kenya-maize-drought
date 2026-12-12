"""Fetch Kenya's window from every CHIRPS v3.0 monthly Africa GeoTIFF.

The source files are LZW-compressed strips, so reading a window over HTTP only pulls the rows that cross
Kenya. Each month is saved as a small GeoTIFF in the output folder, unchanged apart from the crop.

    python -I ingest/fetch_chirps.py data/raw/chirps 1991-01 2026-10
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import rasterio
from rasterio.windows import from_bounds

BASE = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/africa/tifs"
BOUNDS = (33.5, -5.0, 42.0, 5.5)  # west, south, east, north, a margin around Kenya
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_MAX_RETRY="5",
           GDAL_HTTP_RETRY_DELAY="3")


def months(start, end):
    y, m = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    while (y, m) <= (ey, em):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def fetch(out, y, m):
    name = f"chirps-v3.0.{y}.{m:02d}.tif"
    target = out / name
    if target.exists():
        return name, "kept"
    with rasterio.Env(**ENV), rasterio.open(f"/vsicurl/{BASE}/{name}") as src:
        win = from_bounds(*BOUNDS, src.transform).round_offsets().round_lengths()
        data = src.read(1, window=win)
        profile = src.profile | {"width": data.shape[1], "height": data.shape[0], "transform": src.window_transform(win),
                                 "nodata": -9999.0, "blockysize": data.shape[0], "tiled": False}
    tmp = target.with_suffix(".part")
    with rasterio.open(tmp, "w", **profile) as dst:
        dst.write(data, 1)
    tmp.rename(target)
    return name, "fetched"


def main(out, start, end):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jobs = list(months(start, end))
    done = 0
    with ThreadPoolExecutor(6) as pool:
        for name, status in pool.map(lambda ym: fetch(out, *ym), jobs):
            done += 1
            if done % 24 == 0 or done == len(jobs):
                print(f"{done}/{len(jobs)} {name} {status}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
