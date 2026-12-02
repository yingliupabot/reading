#!/usr/bin/env bash
# 下载本轮回测用的公开数据到 $1（默认 ./_work/data）。数据不进仓库。
set -euo pipefail
D=${1:-_work/data}; mkdir -p "$D/sp"
for f in prices.parquet membership_intervals.parquet renames.csv; do
  [ -s "$D/sp/$f" ] || curl -sL -o "$D/sp/$f" "https://github.com/Johnbrick123/sp500-data/releases/download/data/$f"
done
[ -d "$D/cta" ] || git clone -q --depth 1 https://github.com/rxj0102/congressional-trading-alpha.git "$D/cta"
# r53：委员会名单的 git 历史（需要完整历史，不能 --depth 1）
[ -d "$D/cl" ] || git clone -q --filter=blob:none https://github.com/unitedstates/congress-legislators.git "$D/cl"
# r53：S&P 500 成分 + GICS 行业的 git 历史（取各版本里出现过的行业）
[ -d "$D/spc" ] || git clone -q --filter=blob:none https://github.com/datasets/s-and-p-500-companies.git "$D/spc"
# r55：Polymarket Fed 决议各档小时价（GitHubMagnus/polymarket-fed-decisions）
[ -d "$D/pmfed" ] || git clone -q --depth 1 https://github.com/GitHubMagnus/polymarket-fed-decisions.git "$D/pmfed"
