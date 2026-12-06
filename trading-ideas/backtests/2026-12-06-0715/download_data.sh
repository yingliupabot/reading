#!/usr/bin/env bash
# 下载本轮回测用的公开数据到 $1（默认 ./_work/data）。数据不进仓库。
set -euo pipefail
D=${1:-_work/data}; mkdir -p "$D/sp"
for f in prices.parquet membership_intervals.parquet renames.csv; do
  [ -s "$D/sp/$f" ] || curl -sL -o "$D/sp/$f" "https://github.com/Johnbrick123/sp500-data/releases/download/data/$f"
done
