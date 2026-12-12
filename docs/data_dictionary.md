# Data dictionary: `data/nola311_tableau.csv`

One row per New Orleans 311 service request created 2024-01-01 to 2025-12-31: **188,919 rows**.
Built by `python/prepare_tableau_data.py` from the cleaned table of [nola-311-analysis](https://github.com/stonebackasevedodp7877-jpg/nola-311-analysis).

| Column | Type | Meaning |
|---|---|---|
| Request ID | text | the city's request number, e.g. `2024-1058393` |
| Request Type | text | broad category (36 values), e.g. `Trash/Recycling` |
| Request Type Group | text | the 8 largest request types by name, everything else `Other`, so charts stay readable |
| Request Reason | text | detail inside the type, e.g. `Request a Large Item Pick Up` |
| Agency | text | city department that owns the request; `Unknown` when blank |
| Created Date | date | day the request was made |
| Year | whole number | 2024 or 2025 (used as a discrete filter) |
| Weekday / Hour | text / whole number | when the request was made |
| Council District | text | A-E, or `Unknown` |
| Outcome | text | 8 groups: Resolved, Invalid / no action, Still open, Referred elsewhere, Duplicate, Closed no result recorded, Needs more information, Unknown |
| Status | text | `Closed` or `Still open` (on the 11 Dec 2026 download) |
| Requests | whole number | always 1; `SUM(Requests)` counts requests |
| Is Open | 0/1 | 1 if still open |
| Is Duplicate | 0/1 | 1 if the outcome is Duplicate |
| Days to Close | number | days from created to closed; **blank** unless the close date is trustworthy (`close_quality = ok` in project 2) |
| Closed Within 7 Days | 0/1 | 1 if Days to Close ≤ 7; blank when Days to Close is blank |
| Latitude / Longitude | number | map point; blank when the source had 0,0 |

## Calculated fields in the workbook
| Field | Formula |
|---|---|
| Share Still Open | `SUM([Is Open]) / SUM([Requests])` |
| Duplicate Rate | `SUM([Is Duplicate]) / SUM([Requests])` |
| Median Days to Close | `ROUND(MEDIAN([Days to Close]), 1)` |
