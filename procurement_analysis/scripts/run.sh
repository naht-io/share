#!/usr/bin/env bash
# Reproduce the full analysis. Usage: scripts/run.sh /path/to/kerndaten_csv_dump_YYYYMMDD_HHMM.csv
# Requires: python>=3.10, pandas, duckdb, scipy, rapidfuzz   (pip install pandas duckdb scipy rapidfuzz)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p out leads
python3 scripts/load.py "$1"        # CSV -> kd.duckdb (table raw)
python3 scripts/clean.py            # awards / mods tables + quality flags
python3 scripts/analysis.py         # out/01..09 screens
python3 scripts/growth2.py          # out/07b refined growth screen
python3 scripts/similar.py          # out/05b near-identical direct awards
python3 scripts/leads.py            # leads/LNN_*.csv underlying records + _summary.csv
