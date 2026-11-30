#!/usr/bin/env bash
# 下载回测用的公开数据到 $1（默认 ./_work/data）。数据不进仓库。
set -euo pipefail
D=${1:-_work/data}; mkdir -p "$D/sp"
for f in prices.parquet membership_intervals.parquet renames.csv; do
  curl -sL -o "$D/sp/$f" "https://github.com/Johnbrick123/sp500-data/releases/download/data/$f"
done
[ -d "$D/cta" ] || git clone -q --depth 1 https://github.com/rxj0102/congressional-trading-alpha.git "$D/cta"
# r42/r43：Kalshi 衰退合约日价缓存（fcela/frb-heat-index，MIT）
mkdir -p "$D/pmk"
curl -sL -o "$D/pmk/recession.csv" "https://raw.githubusercontent.com/fcela/frb-heat-index/main/data/predmarkets/recession.csv"
