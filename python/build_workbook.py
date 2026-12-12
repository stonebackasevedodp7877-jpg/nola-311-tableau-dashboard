"""Build a packaged Tableau workbook (.twbx) from data/nola311_tableau.csv.

What it does
1. Loads the CSV into a Tableau Hyper extract with Tableau's own Hyper API.
2. Writes the workbook XML (.twb): one data source, 3 calculated fields,
   9 worksheets, 1 dashboard with 3 filters and a click-to-filter action.
3. Zips both into tableau/NOLA_311_Dashboard.twbx, the file Tableau Desktop
   Public Edition opens and publishes to Tableau Public.

The data-source XML, the dashboard zone layout and the packaging follow
vizlumina-eng/tableau-public-pipeline (MIT License, Copyright (c) 2026 VizLumina).
The worksheet XML follows the structure Tableau 2025.3 itself saves.

Usage: python3 python/build_workbook.py
Needs: pip install tableauhyperapi pandas
"""
import tempfile
import uuid
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
from tableauhyperapi import (Connection, CreateMode, HyperProcess, Inserter, NULLABLE,
                             SqlType, TableDefinition, TableName, Telemetry)

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "nola311_tableau.csv"
# Hyper cannot create its file on some network/mounted drives, so build in a temp folder
BUILD = Path(tempfile.gettempdir()) / "nola311_tableau_build"
HYPER_NAME = "nola311_tableau.hyper"
TWB_NAME = "NOLA_311_Dashboard.twb"
TWBX = ROOT / "tableau" / "NOLA_311_Dashboard.twbx"

DS = "federated.nola311"
CONN = "hyper.nola311"
DASH = "New Orleans 311 Dashboard"
ACTION = "[Action1_FilterByRequestType]"
BLUE = "#257de0"

# (column, hyper type, tableau datatype, role, type)
COLUMNS = [
    ("Request ID", "text", "string", "dimension", "nominal"),
    ("Request Type", "text", "string", "dimension", "nominal"),
    ("Request Type Group", "text", "string", "dimension", "nominal"),
    ("Request Reason", "text", "string", "dimension", "nominal"),
    ("Agency", "text", "string", "dimension", "nominal"),
    ("Created Date", "date", "date", "dimension", "ordinal"),
    ("Year", "int", "integer", "dimension", "ordinal"),
    ("Weekday", "text", "string", "dimension", "nominal"),
    ("Hour", "int", "integer", "dimension", "ordinal"),
    ("Council District", "text", "string", "dimension", "nominal"),
    ("Outcome", "text", "string", "dimension", "nominal"),
    ("Status", "text", "string", "dimension", "nominal"),
    ("Requests", "int", "integer", "measure", "quantitative"),
    ("Is Open", "int", "integer", "measure", "quantitative"),
    ("Is Duplicate", "int", "integer", "measure", "quantitative"),
    ("Days to Close", "double", "real", "measure", "quantitative"),
    ("Closed Within 7 Days", "int", "integer", "measure", "quantitative"),
    ("Latitude", "double", "real", "measure", "quantitative"),
    ("Longitude", "double", "real", "measure", "quantitative"),
]
SQL = {"text": SqlType.text(), "int": SqlType.int(), "double": SqlType.double(), "date": SqlType.date()}

# Calculated fields: (internal name, caption, formula, datatype, default format)
CALCS = [
    ("Calculation_ShareOpen", "Share Still Open", "SUM([Is Open]) / SUM([Requests])", "real", "p0.0%"),
    ("Calculation_DuplicateRate", "Duplicate Rate", "SUM([Is Duplicate]) / SUM([Requests])", "real", "p0.0%"),
    ("Calculation_MedianDays", "Median Days to Close", "ROUND(MEDIAN([Days to Close]), 1)", "real", None),
]


def q(name):
    """Fully qualified field reference, e.g. [federated.nola311].[sum:Requests:qk]."""
    return f"[{DS}].[{name}]"


def uid():
    return "{" + str(uuid.uuid4()).upper() + "}"


# ---------------------------------------------------------------- data
def build_hyper(path):
    df = pd.read_csv(CSV, dtype=str, keep_default_na=False)
    table = TableDefinition(TableName("Extract", "Extract"),
                            [TableDefinition.Column(c, SQL[t], NULLABLE) for c, t, *_ in COLUMNS])

    def cast(v, t):
        if v == "":
            return None
        if t == "int":
            return int(float(v))
        if t == "double":
            return float(v)
        if t == "date":
            return pd.Timestamp(v).date()
        return v

    types = [t for _, t, *_ in COLUMNS]
    rows = [[cast(v, t) for v, t in zip(r, types)] for r in df[[c for c, *_ in COLUMNS]].itertuples(index=False)]
    path.parent.mkdir(parents=True, exist_ok=True)
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_dir": str(BUILD)}) as hp:
        with Connection(hp.endpoint, str(path), CreateMode.CREATE_AND_REPLACE) as con:
            con.catalog.create_schema("Extract")
            con.catalog.create_table(table)
            with Inserter(con, table) as ins:
                ins.add_rows(rows)
                ins.execute()
            n = con.execute_scalar_query('SELECT COUNT(*) FROM "Extract"."Extract"')
    return n


# ---------------------------------------------------------------- data source XML
def datasource_xml():
    rel_cols = "\n            ".join(
        f"<column caption='{c}' datatype='{dt}' name='[{c}]' role='{role}' type='{typ}' />"
        for c, _, dt, role, typ in COLUMNS)
    calcs = "".join(
        f"""
      <column caption='{cap}' datatype='{dt}' {f"default-format='{fmt}' " if fmt else ""}name='[{name}]' role='measure' type='quantitative'>
        <calculation class='tableau' formula='{escape(formula, {"'": "&apos;"})}' />
      </column>""" for name, cap, formula, dt, fmt in CALCS)
    return f"""    <datasource caption='NOLA 311 Requests' inline='true' name='{DS}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='NOLA 311 Requests' name='{CONN}'>
            <connection class='hyper' default-settings='yes' dbname='Data/Datasources/{HYPER_NAME}' schema='Extract' username='' />
          </named-connection>
        </named-connections>
        <relation connection='{CONN}' name='Extract' table='[Extract].[Extract]' type='table'>
          <columns>
            {rel_cols}
          </columns>
        </relation>
      </connection>
      <aliases enabled='yes' />{calcs}
      <group caption='Action (Request Type Group)' hidden='true' name='[Action (Request Type Group)]' name-style='unqualified' user:auto-column='sheet_link'>
        <groupfilter function='crossjoin'>
          <groupfilter function='level-members' level='[Request Type Group]' />
        </groupfilter>
      </group>
      <layout dim-ordering='alphabetic' measure-ordering='alphabetic' show-structure='true' />
    </datasource>"""


# ---------------------------------------------------------------- worksheets
COLINFO = {c: (dt, role, typ) for c, _, dt, role, typ in COLUMNS}
CALCINFO = {name: (cap, dt) for name, cap, _, dt, _ in CALCS}

# column-instance name -> (source column, derivation, instance type)
INSTANCES = {
    "sum:Requests:qk": ("Requests", "Sum", "quantitative"),
    "tmn:Created Date:qk": ("Created Date", "Month-Trunc", "quantitative"),
    "none:Request Type Group:nk": ("Request Type Group", "None", "nominal"),
    "none:Outcome:nk": ("Outcome", "None", "nominal"),
    "none:Council District:nk": ("Council District", "None", "nominal"),
    "none:Year:ok": ("Year", "None", "ordinal"),
    "usr:Calculation_ShareOpen:qk": ("Calculation_ShareOpen", "User", "quantitative"),
    "usr:Calculation_DuplicateRate:qk": ("Calculation_DuplicateRate", "User", "quantitative"),
    "usr:Calculation_MedianDays:qk": ("Calculation_MedianDays", "User", "quantitative"),
}
FILTERS = [("none:Year:ok", 1), ("none:Council District:nk", 2), ("none:Request Type Group:nk", 3)]
# columns the calculated fields read
CALC_INPUTS = {"Calculation_ShareOpen": ["Is Open", "Requests"],
               "Calculation_DuplicateRate": ["Is Duplicate", "Requests"],
               "Calculation_MedianDays": ["Days to Close"]}


def dependencies(instances):
    cols, seen = [], set()
    def add_col(c):
        if c in seen:
            return
        seen.add(c)
        if c in CALCINFO:
            cap, dt = CALCINFO[c]
            formula = next(f for n, _, f, _, _ in CALCS if n == c)
            fmt = next(f for n, _, _, _, f in CALCS if n == c)
            cols.append(f"""<column caption='{cap}' datatype='{dt}' {f"default-format='{fmt}' " if fmt else ""}name='[{c}]' role='measure' type='quantitative'>
              <calculation class='tableau' formula='{escape(formula, {"'": "&apos;"})}' />
            </column>""")
            for inp in CALC_INPUTS[c]:
                add_col(inp)
        else:
            dt, role, typ = COLINFO[c]
            cols.append(f"<column caption='{c}' datatype='{dt}' name='[{c}]' role='{role}' type='{typ}' />")
    for inst in instances:
        add_col(INSTANCES[inst][0])
    inst_xml = [f"<column-instance column='[{INSTANCES[i][0]}]' derivation='{INSTANCES[i][1]}' name='[{i}]' pivot='key' type='{INSTANCES[i][2]}' />"
                for i in sorted(set(instances))]
    return "\n            ".join(sorted(cols) + inst_xml)


def worksheet(name, title, mark, rows="", cols="", text=None, sort=None, label_bars=True,
              action_target=True, label_fmt=None):
    used = [i for i in INSTANCES if f"[{i}]" in rows + cols or i == text or (sort and i in sort)]
    used += [f for f, _ in FILTERS]
    filters = "\n          ".join(
        f"""<filter class='categorical' column='{q(f)}' filter-group='{g}'>
            <groupfilter function='level-members' level='[{f}]' user:ui-enumeration='all' user:ui-marker='enumerate' />
          </filter>""" for f, g in FILTERS)
    slices = [q(f) for f, _ in FILTERS]
    if action_target:
        filters += f"""
          <filter class='categorical' column='{q("Action (Request Type Group)")}'>
            <groupfilter function='crossjoin' user:ui-action-filter='{ACTION}' user:ui-enumeration='all' user:ui-marker='enumerate'>
              <groupfilter function='level-members' level='[Request Type Group]' />
            </groupfilter>
          </filter>"""
        slices.append(q("Action (Request Type Group)"))
    sort_xml = ""
    if sort:
        dim, measure, shelf = sort
        sort_xml = f"""
          <shelf-sorts>
            <shelf-sort-v2 dimension-to-sort='{q(dim)}' direction='DESC' is-on-innermost-dimension='true' measure-to-sort-by='{q(measure)}' shelf='{shelf}' />
          </shelf-sorts>"""
    slices_xml = "\n            ".join(f"<column>{s}</column>" for s in slices)
    if text:
        size = "30" if mark == "Text" else "9"
        encodings = f"""<encodings>
              <text column='{q(text)}' />
            </encodings>
            <customized-label>
              <formatted-text>
                <run bold='true' fontcolor='#191919' fontsize='{size}'>&lt;{q(text)}&gt;</run>
              </formatted-text>
            </customized-label>"""
    else:
        encodings = "<encodings />"
    mark_style = f"""
                <format attr='mark-color' value='{BLUE}' />
                <format attr='mark-labels-show' value='{"true" if label_bars else "false"}' />
                <format attr='mark-labels-cull' value='true' />""" if mark != "Text" else """
                <format attr='mark-labels-show' value='true' />"""
    return f"""    <worksheet name='{name}'>
      <layout-options>
        <title>
          <formatted-text>
            <run bold='true' fontcolor='#191919' fontsize='11'>{escape(title)}</run>
          </formatted-text>
        </title>
      </layout-options>
      <table>
        <view>
          <datasources>
            <datasource caption='NOLA 311 Requests' name='{DS}' />
          </datasources>
          <datasource-dependencies datasource='{DS}'>
            {dependencies(used)}
          </datasource-dependencies>
          {filters}{sort_xml}
          <slices>
            {slices_xml}
          </slices>
          <aggregation value='true' />
        </view>
        <style />
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view>
              <breakdown value='auto' />
            </view>
            <mark class='{mark}' />
            {encodings}
            <style>
              <style-rule element='mark'>{mark_style}
              </style-rule>
            </style>
          </pane>
        </panes>
        <rows>{rows}</rows>
        <cols>{cols}</cols>
      </table>
      <simple-id uuid='{uid()}' />
    </worksheet>
"""


SHEETS = [
    # name, kwargs
    ("KPI Requests", dict(title="Requests", mark="Text", text="sum:Requests:qk")),
    ("KPI Median Days", dict(title="Median days to close", mark="Text", text="usr:Calculation_MedianDays:qk")),
    ("KPI Still Open", dict(title="Still open", mark="Text", text="usr:Calculation_ShareOpen:qk")),
    ("KPI Duplicates", dict(title="Duplicates", mark="Text", text="usr:Calculation_DuplicateRate:qk")),
    ("Requests per Month", dict(title="Requests per month", mark="Line",
                                rows=q("sum:Requests:qk"), cols=q("tmn:Created Date:qk"), label_bars=False)),
    ("Requests by Type", dict(title="What residents ask for (click a bar to filter)", mark="Bar",
                              rows=q("none:Request Type Group:nk"), cols=q("sum:Requests:qk"),
                              sort=("none:Request Type Group:nk", "sum:Requests:qk", "rows"),
                              action_target=False)),
    ("Days to Close by Type", dict(title="Median days to close, by type", mark="Bar",
                                   rows=q("none:Request Type Group:nk"), cols=q("usr:Calculation_MedianDays:qk"),
                                   sort=("none:Request Type Group:nk", "usr:Calculation_MedianDays:qk", "rows"))),
    ("Outcome", dict(title="What happened to each request", mark="Bar",
                     rows=q("none:Outcome:nk"), cols=q("sum:Requests:qk"),
                     sort=("none:Outcome:nk", "sum:Requests:qk", "rows"))),
    ("Still Open by District", dict(title="Share still open, by council district", mark="Bar",
                                    rows=q("usr:Calculation_ShareOpen:qk"), cols=q("none:Council District:nk"))),
]


# ---------------------------------------------------------------- dashboard
W, H = 1300, 1000


def text_zone(zid, x, y, w, h, runs):
    body = "\n                ".join(runs)
    return f"""<zone h='{h}' id='{zid}' type-v2='text' w='{w}' x='{x}' y='{y}'>
              <formatted-text>
                {body}
              </formatted-text>
              <zone-style>
                <format attr='padding' value='6' />
              </zone-style>
            </zone>"""


def sheet_zone(zid, name, x, y, w, h):
    return f"""<zone h='{h}' id='{zid}' name='{name}' w='{w}' x='{x}' y='{y}'>
              <zone-style>
                <format attr='border-color' value='#e5e5e5' />
                <format attr='border-style' value='solid' />
                <format attr='border-width' value='1' />
                <format attr='margin' value='4' />
              </zone-style>
            </zone>"""


def filter_zone(zid, param, x, y, w, h):
    return f"""<zone h='{h}' id='{zid}' mode='checkdropdown' name='Requests by Type' param='{q(param)}' type-v2='filter' values='relevant' w='{w}' x='{x}' y='{y}' />"""


def flow(zid, direction, x, y, w, h, children):
    body = "\n            ".join(children)
    return f"""<zone h='{h}' id='{zid}' param='{direction}' type-v2='layout-flow' w='{w}' x='{x}' y='{y}'>
            {body}
          </zone>"""


def dashboard_xml():
    # heights in per-mille of the dashboard (100000 = full height)
    TITLE, FILT, KPI, ROW2, ROW3 = 9000, 7000, 14000, 33000, 33000
    NOTE = 100000 - TITLE - FILT - KPI - ROW2 - ROW3
    y = 0
    title = text_zone(11, 0, y, 100000, TITLE, [
        "<run bold='true' fontcolor='#191919' fontsize='18'>New Orleans 311: what residents ask for, and how fast the city responds</run>",
        "<run fontcolor='#666666' fontsize='10'>&#10;188,919 service requests, Jan 2024 to Dec 2025. Use the filters, or click a request type to filter every chart.</run>"])
    y += TITLE
    fw = 100000 // 3
    filters = flow(20, "horz", 0, y, 100000, FILT, [
        filter_zone(21, "none:Year:ok", 0, y, fw, FILT),
        filter_zone(22, "none:Council District:nk", fw, y, fw, FILT),
        filter_zone(23, "none:Request Type Group:nk", 2 * fw, y, 100000 - 2 * fw, FILT)])
    y += FILT
    kw = 100000 // 4
    kpis = flow(30, "horz", 0, y, 100000, KPI, [
        sheet_zone(31 + i, n, i * kw, y, kw if i < 3 else 100000 - 3 * kw, KPI)
        for i, n in enumerate(["KPI Requests", "KPI Median Days", "KPI Still Open", "KPI Duplicates"])])
    y += KPI
    row2 = flow(40, "horz", 0, y, 100000, ROW2, [
        sheet_zone(41, "Requests by Type", 0, y, 42000, ROW2),
        sheet_zone(42, "Requests per Month", 42000, y, 58000, ROW2)])
    y += ROW2
    row3 = flow(50, "horz", 0, y, 100000, ROW3, [
        sheet_zone(51, "Days to Close by Type", 0, y, 36000, ROW3),
        sheet_zone(52, "Outcome", 36000, y, 34000, ROW3),
        sheet_zone(53, "Still Open by District", 70000, y, 30000, ROW3)])
    y += ROW3
    note = text_zone(60, 0, y, 100000, NOTE, [
        "<run fontcolor='#666666' fontsize='9'>Source: City of New Orleans open data, 311 OPCD Calls (public domain). Cleaning: github.com/stonebackasevedodp7877-jpg/nola-311-analysis. Median days use only requests with a trustworthy close date. Built by Iris Meng.</run>"])
    main = flow(10, "vert", 0, 0, 100000, 100000, [title, filters, kpis, row2, row3, note])
    return f"""  <dashboards>
    <dashboard enable-sort-zone-taborder='true' name='{DASH}'>
      <style />
      <size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' sizing-mode='fixed' />
      <zones>
        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>
          {main}
          <zone-style>
            <format attr='background-color' value='#ffffff' />
            <format attr='margin' value='8' />
          </zone-style>
        </zone>
      </zones>
      <simple-id uuid='{uid()}' />
    </dashboard>
  </dashboards>
"""


def actions_xml():
    return f"""  <actions>
    <action caption='Filter by request type' name='{ACTION}'>
      <activation auto-clear='true' type='on-select' />
      <source dashboard='{DASH}' type='sheet' worksheet='Requests by Type' />
      <command command='tsc:tsl-filter'>
        <param name='special-fields' value='all' />
        <param name='target' value='{DASH}' />
      </command>
    </action>
  </actions>
"""


def windows_xml():
    ws = "".join(f"""    <window class='worksheet' hidden='true' name='{name}'>
      <cards>
        <edge name='left'>
          <strip size='160'>
            <card type='pages' />
            <card type='filters' />
            <card type='marks' />
          </strip>
        </edge>
        <edge name='top'>
          <strip size='2147483647'>
            <card type='columns' />
          </strip>
          <strip size='2147483647'>
            <card type='rows' />
          </strip>
          <strip size='2147483647'>
            <card type='title' />
          </strip>
        </edge>
      </cards>
      <simple-id uuid='{uid()}' />
    </window>
""" for name, _ in SHEETS)
    vps = "\n        ".join(f"""<viewpoint name='{name}'>
          <zoom type='entire-view' />
        </viewpoint>""" for name, _ in SHEETS)
    return f"""  <windows source-height='30'>
{ws}    <window class='dashboard' maximized='true' name='{DASH}'>
      <viewpoints>
        {vps}
      </viewpoints>
      <active id='-1' />
      <simple-id uuid='{uid()}' />
    </window>
  </windows>
"""


MANIFEST = """<document-format-change-manifest>
    <AccessibleZoneTabOrder />
    <AnimationOnByDefault />
    <AutoCreateAndUpdateDSDPhoneLayouts />
    <MarkAnimation />
    <ObjectModelEncapsulateLegacy />
    <ObjectModelExtractV2 />
    <ObjectModelTableType />
    <SchemaViewerObjectModel />
    <SetMembershipControl />
    <SheetIdentifierTracking />
    <SortTagCleanup />
    <_.fcp.VConnDownstreamExtractsWithWarnings.true...VConnDownstreamExtractsWithWarnings />
    <WindowsPersistSimpleIdentifiers />
  </document-format-change-manifest>"""


def build_twb():
    sheets = "".join(worksheet(n, **kw) for n, kw in SHEETS)
    return f"""<?xml version='1.0' encoding='utf-8' ?>

<!-- build 20261.26.0410.0924                               -->
<workbook original-version='18.1' source-build='2026.1.1 (20261.26.0410.0924)' source-platform='mac' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  {MANIFEST}
  <preferences>
    <preference name='ui.encoding.shelf.height' value='24' />
    <preference name='ui.shelf.height' value='26' />
  </preferences>
  <datasources>
{datasource_xml()}
  </datasources>
{actions_xml()}  <worksheets>
{sheets}  </worksheets>
{dashboard_xml()}{windows_xml()}</workbook>
"""


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    hyper = BUILD / HYPER_NAME
    n = build_hyper(hyper)
    print(f"Hyper extract: {n:,} rows")
    twb = BUILD / TWB_NAME
    twb.write_text(build_twb(), encoding="utf-8")
    with zipfile.ZipFile(TWBX, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(twb, arcname=TWB_NAME)
        z.write(hyper, arcname=f"Data/Datasources/{HYPER_NAME}")
    print(f"Wrote {TWBX.relative_to(ROOT)} ({TWBX.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
