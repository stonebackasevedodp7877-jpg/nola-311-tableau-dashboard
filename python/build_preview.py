"""Draw dashboard/dashboard_preview.png: a static preview of the Tableau dashboard
layout, drawn with matplotlib from the same CSV. The live, clickable version is on
Tableau Public; this image is only for the README.

Usage: python3 python/build_preview.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e5e5e5"

d = pd.read_csv(ROOT / "data" / "nola311_tableau.csv", parse_dates=["Created Date"], low_memory=False)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK})
fig = plt.figure(figsize=(13, 10), dpi=110, facecolor="white")
gs = fig.add_gridspec(4, 12, height_ratios=[0.55, 0.55, 2.2, 2.2], hspace=0.65, wspace=3.2,
                      left=0.13, right=0.98, top=0.9, bottom=0.06)
fig.text(0.03, 0.965, "New Orleans 311: what residents ask for, and how fast the city responds",
         fontsize=17, weight="bold", color=INK)
fig.text(0.03, 0.94, "188,919 service requests, Jan 2024 to Dec 2025.   Filters in Tableau: Year · Council District · Request Type   (static preview drawn in Python)",
         fontsize=10, color=MUTED)


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


# KPI tiles
kpis = [("Requests", f"{len(d):,}"),
        ("Median days to close", f"{d['Days to Close'].median():.1f}"),
        ("Still open", f"{d['Is Open'].mean():.1%}"),
        ("Duplicates", f"{d['Is Duplicate'].mean():.1%}")]
for i, (label, value) in enumerate(kpis):
    ax = fig.add_subplot(gs[0:2, i * 3:(i + 1) * 3])
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, fill=False, ec=GRID))
    ax.text(0.06, 0.72, label, fontsize=11, weight="bold", color=INK, transform=ax.transAxes)
    ax.text(0.06, 0.22, value, fontsize=26, weight="bold", color=INK, transform=ax.transAxes)

# Requests by type
ax = fig.add_subplot(gs[2, 0:5])
t = d.groupby("Request Type Group")["Requests"].sum().sort_values()
ax.barh(t.index, t.values, color=BLUE, height=0.65)
for y, v in enumerate(t.values):
    ax.text(v + 1500, y, f"{v:,}", va="center", fontsize=8, color=INK)
ax.set_title("What residents ask for (click a bar to filter)", loc="left", weight="bold", color=INK)
ax.set_xlim(0, t.max() * 1.2)
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:.0f}K"))
clean(ax)

# Requests per month
ax = fig.add_subplot(gs[2, 5:12])
m = d.set_index("Created Date")["Requests"].resample("MS").sum()
ax.plot(m.index, m.values, color=BLUE, lw=2)
ax.set_title("Requests per month", loc="left", weight="bold", color=INK)
ax.set_ylim(0, m.max() * 1.15)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
peak = m.idxmax()
ax.annotate(f"Sep 2024: {m.max():,}\n(month of Hurricane Francine)", (peak, m.max()), xytext=(10, -2),
            textcoords="offset points", fontsize=8, color=MUTED, va="top")
ax.grid(axis="y", color=GRID, lw=0.8)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.tick_params(length=0)

# Median days by type
ax = fig.add_subplot(gs[3, 0:4])
s = d.groupby("Request Type Group")["Days to Close"].median().sort_values()
ax.barh(s.index, s.values, color=BLUE, height=0.65)
for y, v in enumerate(s.values):
    ax.text(v + 6, y, f"{v:.1f}", va="center", fontsize=8, color=INK)
ax.set_xlim(0, s.max() * 1.18)
ax.set_title("Median days to close, by type", loc="left", weight="bold", color=INK)
clean(ax)

# Outcome
ax = fig.add_subplot(gs[3, 4:8])
o = d.groupby("Outcome")["Requests"].sum().sort_values()
ax.barh(o.index, o.values, color=BLUE, height=0.65)
for y, v in enumerate(o.values):
    ax.text(v + 1500, y, f"{v:,}", va="center", fontsize=8, color=INK)
ax.set_xlim(0, o.max() * 1.3)
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:.0f}K"))
ax.set_title("What happened to each request", loc="left", weight="bold", color=INK)
clean(ax)

# Share still open by district
ax = fig.add_subplot(gs[3, 8:12])
k = d.groupby("Council District")["Is Open"].mean()
ax.bar(k.index, k.values, color=BLUE, width=0.6)
for x, v in enumerate(k.values):
    ax.text(x, v + 0.008, f"{v:.1%}", ha="center", fontsize=8, color=INK)
ax.set_ylim(0, k.max() * 1.2)
ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
ax.set_title("Share still open, by council district", loc="left", weight="bold", color=INK)
ax.grid(axis="y", color=GRID, lw=0.8)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
ax.tick_params(length=0)

fig.text(0.03, 0.015, "Source: City of New Orleans open data, 311 OPCD Calls (public domain). Median days use only requests with a trustworthy close date. Iris Meng.",
         fontsize=8, color=MUTED)
out = ROOT / "dashboard" / "dashboard_preview.png"
out.parent.mkdir(exist_ok=True)
fig.savefig(out, facecolor="white")
print("Wrote", out.relative_to(ROOT))
