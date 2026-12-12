# Build the dashboard by hand in Tableau (about 40 minutes)

Use this if `tableau/NOLA_311_Dashboard.twbx` does not open, or to practise building it yourself.
It works in **Tableau Desktop Public Edition** (free, Mac and Windows) and in the browser at **public.tableau.com → Create → Web Authoring**.

## 1. Connect the data
1. Desktop: **Connect → Text file** → `data/nola311_tableau.csv`. Web: **New Data Source → Upload from computer**.
2. Check types on the Data Source page: `Created Date` = Date; `Year` and `Hour` = Number (whole), then in the Data pane right-click them → **Convert to Dimension** and **Convert to Discrete**.
3. Desktop only: switch the connection to **Extract** (top right). Tableau Public needs an extract.

## 2. Calculated fields (Analysis → Create Calculated Field)
| Name | Formula | Format |
|---|---|---|
| Share Still Open | `SUM([Is Open]) / SUM([Requests])` | Percentage, 1 decimal |
| Duplicate Rate | `SUM([Is Duplicate]) / SUM([Requests])` | Percentage, 1 decimal |
| Median Days to Close | `ROUND(MEDIAN([Days to Close]), 1)` | Number, 1 decimal |

To set the format: right-click the field → **Default Properties → Number Format**.

## 3. Worksheets
| Sheet name | Columns | Rows | Marks | Other |
|---|---|---|---|---|
| KPI Requests | | | Text: `SUM(Requests)` | Edit the label: font 30, bold |
| KPI Median Days | | | Text: `Median Days to Close` | same |
| KPI Still Open | | | Text: `Share Still Open` | same |
| KPI Duplicates | | | Text: `Duplicate Rate` | same |
| Requests per Month | `Created Date` → right-click → **Month (continuous, green)** | `SUM(Requests)` | Line | |
| Requests by Type | `SUM(Requests)` | `Request Type Group` | Bar | Sort descending; Label on |
| Days to Close by Type | `Median Days to Close` | `Request Type Group` | Bar | Sort descending; Label on |
| Outcome | `SUM(Requests)` | `Outcome` | Bar | Sort descending; Label on |
| Still Open by District | `Council District` | `Share Still Open` | Bar | Label on |

## 4. Filters
On **Requests by Type**, drag `Year`, `Council District` and `Request Type Group` to Filters (select all values).
For each one: right-click the filter → **Show Filter**, then right-click again → **Apply to Worksheets → All Using This Data Source**.

## 5. Dashboard
1. **New Dashboard**, Size: **Fixed, 1300 × 1000**.
2. Drag in a **Text** object for the title: *New Orleans 311: what residents ask for, and how fast the city responds* and a subtitle line.
3. Add a **Horizontal** container with the three filters (set each to **Multiple Values (dropdown)**).
4. Add a Horizontal container with the four KPI sheets.
5. Row 2: **Requests by Type** (left), **Requests per Month** (right).
6. Row 3: **Days to Close by Type**, **Outcome**, **Still Open by District**.
7. Click the **Requests by Type** chart on the dashboard → the funnel icon **Use as Filter**. Now clicking a bar filters every other chart; clicking it again clears it.
8. Add a small text line at the bottom with the source and your name.

## 6. Check the numbers before you publish
With no filters, the dashboard should show: **188,919 requests**, **median 5.0 days**, **8.1% still open**, **7.2% duplicates**.
Trash/Recycling 103,670 requests, median 3.4 days. Full list: `results/kpi_check.txt`.

## 7. Publish
Desktop: **File → Save to Tableau Public As…**, sign in, name it *New Orleans 311 Dashboard*. Web: **File → Publish As**.
Then on the viz page, copy the link for the README and your resume.
