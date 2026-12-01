#!/usr/bin/env bash
# 下载本轮回测用的公开数据到 $1（默认 ./_work/data）。数据不进仓库。
set -euo pipefail
D=${1:-_work/data}; mkdir -p "$D/sp"
for f in prices.parquet membership_intervals.parquet renames.csv; do
  curl -sL -o "$D/sp/$f" "https://github.com/Johnbrick123/sp500-data/releases/download/data/$f"
done
[ -d "$D/cta" ] || git clone -q --depth 1 https://github.com/rxj0102/congressional-trading-alpha.git "$D/cta"
# r48：Kalshi KXFED 各会议隐含利率阶梯日价缓存（fcela/frb-heat-index，MIT）
[ -d "$D/fcela" ] || git clone -q --depth 1 https://github.com/fcela/frb-heat-index.git "$D/fcela"
# r51：当前 S&P 500 成分的 GICS 行业映射（datasets/s-and-p-500-companies）
curl -sL -o "$D/constituents.csv" "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
