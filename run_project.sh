#!/usr/bin/env bash
# New Orleans 311 Tableau dashboard - one-command runner
#   STEP 1  clean 311 table -> data/nola311_tableau.csv, results/kpi_check.txt
#   STEP 2  Hyper extract + workbook -> tableau/NOLA_311_Dashboard.twbx
#   STEP 3  static preview -> dashboard/dashboard_preview.png
# Needs: python3 with pandas, matplotlib, tableauhyperapi
# Usage: ./run_project.sh [path/to/nola311_clean.csv]
set -euo pipefail
cd "$(dirname "$0")"
step() { printf '\n========== %s ==========\n' "$1"; }
step "STEP 1  Prepare data";   python3 python/prepare_tableau_data.py "$@" > /dev/null && echo "Saved data/ and results/kpi_check.txt"
step "STEP 2  Build workbook"; python3 python/build_workbook.py
step "STEP 3  Draw preview";   python3 python/build_preview.py
echo; echo "Done. Open tableau/NOLA_311_Dashboard.twbx in Tableau."
