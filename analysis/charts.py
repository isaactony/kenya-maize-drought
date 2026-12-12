"""Draw the article's charts and maps from the warehouse.

Usage: python -I analysis/charts.py docs/charts

Colours: one blue for prices, orange to mark poor seasons (always with a label), and a red-grey-blue
red scale for rainfall below normal. Every chart has a plain title and a source line.
"""
import os
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402
import pandas as pd  # noqa: E402
import psycopg  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

INK, INK_2, RULE = "#191919", "#666666", "#e3e3e0"
BLUE, ORANGE, MUTED, GREY = "#2370cd", "#f47230", "#b6d5f8", "#c9c9c6"
DIVERGING = ["#b4462f", "#e98a6f", "#e6e6e3"]
RAIN = "Rainfall: CHIRPS v3.0, against the 1991-2020 normal."
PRICE = "Prices: WFP, deflated with the World Bank's consumer price index for Kenya."

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 10, "text.color": INK, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
    "axes.edgecolor": RULE, "figure.dpi": 100, "savefig.dpi": 200,
})


def query(sql):
    with psycopg.connect(host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"],
                         dbname=os.environ["WAREHOUSE_DB"], user=os.environ["WAREHOUSE_USER"],
                         password=os.environ["WAREHOUSE_PASSWORD"]) as conn:
        return pd.read_sql(sql, conn)


def titles(fig, title, subtitle, source):
    h = fig.get_figheight()
    fig.text(0.02, 1 - 0.12 / h, title, fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 1 - 0.42 / h, subtitle, fontsize=10, color=INK_2, va="top")
    fig.text(0.02, 0.015, source, fontsize=8, color=INK_2, va="bottom")


def plain_axes(ax, grid_axis="y"):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis=grid_axis, color=RULE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def poor_seasons():
    return query("select year, season, season_label, kenya_share_of_normal from marts.mart_seasons_national"
                 " where kenya_share_of_normal < 0.8 and year >= 2006 order by year, season_order")


def price_line(out):
    p = query("select month, real_price_per_kg from marts.mart_maize_prices_monthly"
              " where series_id = 'nairobi' and real_price_per_kg is not null order by month")
    p["month"] = pd.to_datetime(p["month"])
    fig, ax = plt.subplots(figsize=(9, 4.8))
    fig.subplots_adjust(left=0.07, right=0.97, top=0.8, bottom=0.12)
    for _, s in poor_seasons().iterrows():
        start = pd.Timestamp(int(s.year), 3 if s.season == "Long rains" else 10, 1)
        ax.axvspan(start, start + pd.DateOffset(months=3), color=ORANGE, alpha=0.18, linewidth=0)
    ax.plot(p.month, p.real_price_per_kg, color=BLUE, linewidth=2)
    for when, label in [("2009-05-01", "2009"), ("2011-07-01", "2011"), ("2017-06-01", "2017"), ("2023-05-01", "2022-23")]:
        row = p.loc[p.month == when]
        if len(row):
            ax.annotate(label, (row.month.iloc[0], row.real_price_per_kg.iloc[0]), xytext=(0, 6),
                        textcoords="offset points", ha="center", fontsize=9, color=INK)
    plain_axes(ax)
    ax.set_ylim(0, 120)
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.legend(handles=[Patch(color=ORANGE, alpha=0.35, label="Rainy season with under 80% of normal rain")],
              loc="upper right", frameon=False, fontsize=9)
    titles(fig, "Wholesale maize in Nairobi, shillings per kg",
           "Monthly, in 2025 shillings. Shaded bands are failed rainy seasons", PRICE + " " + RAIN)
    fig.savefig(out / "nairobi-real-price.png", facecolor="white")
    plt.close(fig)


def season_bars(out):
    s = query("select season_label, kenya_share_of_normal from marts.mart_seasons_national"
              " where year >= 2006 order by year, season_order")
    fig, ax = plt.subplots(figsize=(9, 4.6))
    fig.subplots_adjust(left=0.07, right=0.98, top=0.8, bottom=0.2)
    colors = [ORANGE if v < 0.8 else MUTED for v in s.kenya_share_of_normal]
    ax.bar(range(len(s)), s.kenya_share_of_normal * 100, color=colors, width=0.75)
    ax.axhline(100, color=INK_2, linewidth=0.8)
    for i, (lab, v) in enumerate(zip(s.season_label, s.kenya_share_of_normal)):
        if v < 0.8:
            ax.text(i, v * 100 + 3, f"{v:.0%}", ha="center", fontsize=7.5, color=INK)
    ticks = [i for i, lab in enumerate(s.season_label) if lab.endswith("long rains") and int(lab[:4]) % 2 == 0]
    ax.set_xticks(ticks, [s.season_label[i][:4] for i in ticks])
    plain_axes(ax)
    ax.set_yticks([0, 50, 100, 150, 200], ["0%", "50%", "100%", "150%", "200%"])
    ax.legend(handles=[Patch(color=ORANGE, label="Under 80% of normal"), Patch(color=MUTED, label="80% or more")],
              loc="upper left", frameon=False, fontsize=9, ncol=2)
    titles(fig, "Rain in Kenya's two rainy seasons",
           "Each season's rainfall across the country as a share of its 1991-2020 normal, long rains then short rains",
           RAIN + " Weighted by county area.")
    fig.savefig(out / "seasons-share-of-normal.png", facecolor="white")
    plt.close(fig)


def response_strip(out):
    r = query("select season_label, rain_outcome, real_price_change from marts.mart_season_price_response")
    fig, ax = plt.subplots(figsize=(9, 3.8))
    fig.subplots_adjust(left=0.24, right=0.97, top=0.76, bottom=0.17)
    rows = {"Normal or wet season": 0, "Poor season": 1}
    for outcome, y in rows.items():
        d = r[r.rain_outcome == outcome]
        ax.scatter(d.real_price_change * 100, [y] * len(d), s=70, color=ORANGE if y else BLUE,
                   edgecolor="white", linewidth=1.5, zorder=3, alpha=0.9)
        m = d.real_price_change.mean() * 100
        ax.plot([m, m], [y - 0.28, y + 0.28], color=INK, linewidth=2, zorder=4)
        ax.text(m, y + 0.33, f"average {m:+.0f}%", ha="center", fontsize=9)
    for _, d in r[(r.rain_outcome == "Poor season") & (r.real_price_change > 0.6)].iterrows():
        ax.annotate(d.season_label, (d.real_price_change * 100, 1), xytext=(0, -16), textcoords="offset points",
                    ha="center", fontsize=8, color=INK_2)
    ax.axvline(0, color=INK_2, linewidth=0.8)
    ax.set_yticks([0, 1], [f"After a normal or wet\nseason ({(r.rain_outcome != 'Poor season').sum()})",
                           f"After a poor season ({(r.rain_outcome == 'Poor season').sum()})"])
    ax.set_ylim(-0.6, 1.6)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%"))
    plain_axes(ax, "x")
    ax.tick_params(axis="y", colors=INK)
    titles(fig, "What happened to the maize price after each rainy season",
           "Change in the real wholesale price from the three months before a season to months three to eight after it starts",
           PRICE + " Average of Nairobi, Eldoret and Kisumu, 2006-2025.")
    fig.savefig(out / "price-change-after-seasons.png", facecolor="white")
    plt.close(fig)


def season_maps(out):
    counties = query("select county_code, st_astext(geom) as wkt from staging.stg_boundaries__counties")
    g = gpd.GeoDataFrame(counties, geometry=gpd.GeoSeries.from_wkt(counties.wkt), crs=4326)
    seasons = ["2011 long rains", "2017 long rains", "2022 long rains", "2025 short rains"]
    s = query("select county_code, season_label, share_of_normal from marts.mart_county_seasons where season_label in ("
              + ", ".join(f"'{x}'" for x in seasons) + ")")
    colors = DIVERGING[:3]
    cmap, norm = ListedColormap(colors), BoundaryNorm([0, 0.5, 0.75, 100], 3)
    fig, axes = plt.subplots(1, 4, figsize=(11, 4.6))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.78, bottom=0.17, wspace=0.02)
    for ax, label in zip(axes, seasons):
        d = g.merge(s[s.season_label == label], on="county_code")
        d.plot(ax=ax, column="share_of_normal", cmap=cmap, norm=norm, edgecolor="white", linewidth=0.4)
        ax.set_title(label[0].upper() + label[1:], fontsize=10.5, color=INK)
        ax.set_axis_off()
    labels = ["Under 50%", "50 to 75%", "75% or more"]
    fig.legend(handles=[Patch(color=c, label=lab) for c, lab in zip(colors, labels)], loc="lower center",
               ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.06))
    titles(fig, "Where the rain fell short", "Each county's seasonal rainfall as a share of its 1991-2020 normal", RAIN)
    fig.savefig(out / "season-maps.png", facecolor="white")
    plt.close(fig)


def dry_town_ratio(out):
    d = query("""with n as (select month, price_per_kg as nairobi from marts.mart_maize_prices_monthly where series_id = 'nairobi')
                 select extract(year from p.month)::int as year, p.series_name, avg(p.price_per_kg / n.nairobi) as ratio
                 from marts.mart_maize_prices_monthly p join n using (month)
                 where p.series_id in ('lodwar', 'mandera', 'marsabit', 'kitui') group by 1, 2 order by 1, 2""")
    fig, ax = plt.subplots(figsize=(9, 4.6))
    fig.subplots_adjust(left=0.07, right=0.88, top=0.8, bottom=0.12)
    for name, t in d.groupby("series_name"):
        ax.plot(t.year, t.ratio, color=GREY, linewidth=1.3)
        ax.text(t.year.iloc[-1] + 0.2, t.ratio.iloc[-1] + (0.06 if name == "Kitui" else 0), name, va="center",
                fontsize=9, color=INK_2)
    avg = d.groupby("year").ratio.mean()
    ax.plot(avg.index, avg.values, color=BLUE, linewidth=2.5)
    ax.text(avg.index[-1] + 0.2, avg.values[-1] - 0.12, "Average", va="center", fontsize=9, color=INK, fontweight="bold")
    for y in (2009, 2011, 2017):
        ax.annotate(str(y), (y, avg[y]), xytext=(0, -16), textcoords="offset points", ha="center", fontsize=8.5)
    ax.axhline(1, color=INK_2, linewidth=0.8)
    plain_axes(ax)
    ax.set_ylim(0.5, 2.8)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.1f}×"))
    titles(fig, "Maize in dry-county towns against Nairobi",
           "Retail price per kg in each town as a multiple of the Nairobi wholesale price, yearly average",
           "Prices: WFP, nominal shillings. The four town series end in December 2020.")
    fig.savefig(out / "dry-towns-vs-nairobi.png", facecolor="white")
    plt.close(fig)


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    price_line(out)
    season_bars(out)
    response_strip(out)
    season_maps(out)
    dry_town_ratio(out)
    print("charts written to", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "docs" / "charts")
