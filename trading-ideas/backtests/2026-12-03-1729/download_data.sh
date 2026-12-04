#!/usr/bin/env bash
# 下载本轮回测用的公开数据到 $1（默认 ./_work/data）。数据不进仓库。
set -euo pipefail
D=${1:-_work/data}; mkdir -p "$D/sp" "$D/pcr"
for f in prices.parquet membership_intervals.parquet renames.csv; do
  [ -s "$D/sp/$f" ] || curl -sL -o "$D/sp/$f" "https://github.com/Johnbrick123/sp500-data/releases/download/data/$f"
done
# r57：两院 PTR + 议员名单 + 成分股（含总部所在地）的 git 历史
[ -d "$D/cta" ] || git clone -q --depth 1 https://github.com/rxj0102/congressional-trading-alpha.git "$D/cta"
[ -d "$D/spc" ] || git clone -q --filter=blob:none https://github.com/datasets/s-and-p-500-companies.git "$D/spc"
[ -d "$D/cl" ] || git clone -q --filter=blob:none https://github.com/unitedstates/congress-legislators.git "$D/cl"
# r58：CBOE 官方 equitypc.csv 的 GitHub 公开副本（2006-11-01→2019-10-04），两份互相核对
curl -sL -o "$D/pcr/equitypc_a.csv" "https://raw.githubusercontent.com/jonaslffr-ship-it/trading-library/HEAD/06-macro-context/figures/data/equitypc.csv"
curl -sL -o "$D/pcr/equitypc_b.csv" "https://raw.githubusercontent.com/achl0902-web/back-testing/HEAD/qld/data/macro/CBOE_EQUITYPC.csv"
# r59：Kalshi KXFED 阶梯日价（fcela/frb-heat-index）
mkdir -p "$D/fcela/data/predmarkets"
curl -sL -o "$D/fcela/data/predmarkets/fed_funds.csv" "https://raw.githubusercontent.com/fcela/frb-heat-index/main/data/predmarkets/fed_funds.csv"
