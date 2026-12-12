"""Turn the cleaned 311 table from project 2 into one Tableau-ready CSV.

Input : the cleaned table from github.com/stonebackasevedodp7877-jpg/nola-311-analysis
        (data/clean/nola311_clean.csv, 188,919 rows)
Output: data/nola311_tableau.csv          one row per request, Tableau-friendly column names
        data/nola311_tableau_sample_2000.csv  random sample for GitHub
        results/kpi_check.txt             the numbers the dashboard should show

Usage: python3 python/prepare_tableau_data.py <path to nola311_clean.csv>
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TOP_N = 8  # request types shown by name; the rest become "Other"


def main(src):
    d = pd.read_csv(src, low_memory=False)

    # Keep the biggest request types by name and group the long tail,
    # so every bar chart stays readable without a Top-N filter.
    top = d["request_type"].value_counts().head(TOP_N).index
    group = d["request_type"].where(d["request_type"].isin(top), "Other")

    ok = d["close_quality"].eq("ok")  # only trustworthy close dates count for speed
    days = d["days_to_close"].where(ok)

    out = pd.DataFrame({
        "Request ID": d["service_request"],
        "Request Type": d["request_type"],
        "Request Type Group": group,
        "Request Reason": d["request_reason"],
        "Agency": d["responsible_agency"],
        "Created Date": pd.to_datetime(d["created_at"]).dt.strftime("%Y-%m-%d"),
        "Year": d["created_year"].astype(int),
        "Weekday": d["created_weekday"],
        "Hour": d["created_hour"].astype(int),
        "Council District": d["council_district"],
        "Outcome": d["outcome"],
        "Status": d["request_status"].map({"Closed": "Closed", "Pending": "Still open"}),
        "Requests": 1,
        "Is Open": d["request_status"].eq("Pending").astype(int),
        "Is Duplicate": d["outcome"].eq("Duplicate").astype(int),
        "Days to Close": days.round(2),
        "Closed Within 7 Days": (days <= 7).astype("Int64").where(ok),
        "Latitude": d["latitude"],
        "Longitude": d["longitude"],
    })

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "results").mkdir(exist_ok=True)
    out.to_csv(ROOT / "data" / "nola311_tableau.csv", index=False)
    out.sample(2000, random_state=11).sort_values("Created Date").to_csv(
        ROOT / "data" / "nola311_tableau_sample_2000.csv", index=False)

    # Numbers the finished dashboard must match (checked against project 2)
    lines = []
    def add(label, value):
        lines.append(f"{label:<45}{value}")
    add("Rows", f"{len(out):,}")
    add("Total requests", f"{out['Requests'].sum():,}")
    for y in (2024, 2025):
        add(f"Requests {y}", f"{(out['Year'] == y).sum():,}")
    add("Median days to close (trusted close dates)", f"{out['Days to Close'].median():.1f}")
    add("Share still open", f"{out['Is Open'].mean():.1%}")
    add("Share duplicate", f"{out['Is Duplicate'].mean():.1%}")
    add("Closed within 7 days (trusted close dates)", f"{out['Closed Within 7 Days'].astype(float).mean():.1%}")
    lines.append("")
    lines.append("By Request Type Group: requests, median days, % open, % duplicate")
    g = out.groupby("Request Type Group").agg(
        requests=("Requests", "sum"), median_days=("Days to Close", "median"),
        pct_open=("Is Open", "mean"), pct_dup=("Is Duplicate", "mean"))
    for name, r in g.sort_values("requests", ascending=False).iterrows():
        lines.append(f"  {name:<28}{int(r.requests):>8,}{r.median_days:>9.1f}{r.pct_open:>8.1%}{r.pct_dup:>8.1%}")
    lines.append("")
    lines.append("By Council District: requests, median days, % open")
    g = out.groupby("Council District").agg(
        requests=("Requests", "sum"), median_days=("Days to Close", "median"), pct_open=("Is Open", "mean"))
    for name, r in g.iterrows():
        lines.append(f"  {name:<28}{int(r.requests):>8,}{r.median_days:>9.1f}{r.pct_open:>8.1%}")
    lines.append("")
    lines.append("By Outcome: requests")
    for name, n in out["Outcome"].value_counts().items():
        lines.append(f"  {name:<28}{n:>8,}{n / len(out):>8.1%}")
    lines.append("")
    lines.append("Requests by month")
    m = out.assign(Month=out["Created Date"].str[:7]).groupby("Month")["Requests"].sum()
    for name, n in m.items():
        lines.append(f"  {name}{n:>8,}")
    (ROOT / "results" / "kpi_check.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:12]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "nola-311-analysis" / "data" / "clean" / "nola311_clean.csv")
