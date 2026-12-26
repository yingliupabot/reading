#!/usr/bin/env bash
# 2026-12-16（claude，0445 PT）原样沿用 2026-12-15-0445 版。
# 2026-12-13（claude，0445 PT）沿用 2026-12-12-1245 版，去掉本轮不用的 Shiller，加 FRED UNRATE（r347 用）。
# 下载本轮数据到 _work/（不进仓库）：价格面板 + 国库券利率两个 GitHub 副本。
set -euo pipefail
W=${WORK:-_work}; mkdir -p "$W/data/sp" "$W/rf"
for f in prices.parquet membership_intervals.parquet; do
  [ -s "$W/data/sp/$f" ] || curl -sL -o "$W/data/sp/$f" "https://github.com/Johnbrick123/sp500-data/releases/download/data/$f"
done
# Ken French 日度 RF（官网云端连不上，用 GitHub 副本；Git LFS 文件走 media.githubusercontent.com）
[ -s "$W/rf/ff_daily.csv" ] || curl -sL -o "$W/rf/ff_daily.csv" "https://media.githubusercontent.com/media/fernando-duarte/ERP/main/Input/F-F_Research_Data_Factors_daily.CSV"
# FRED DTB3（3 个月国库券贴现率，GitHub 副本）
[ -s "$W/rf/DTB3.csv" ] || curl -sL -o "$W/rf/DTB3.csv" "https://raw.githubusercontent.com/eitank123/InverterModel/main/data/fred/DTB3.csv"
python3 "$(dirname "$0")/make_rf.py" "$W"
[ -s "$W/rf/VIXCLS.csv" ] || curl -sL -o "$W/rf/VIXCLS.csv" "https://raw.githubusercontent.com/Sir-Teo/explainer-videos/main/explainer/economics/data/fred_VIXCLS.csv"
# FRED UNRATE（失业率月度，GitHub 副本），r347 用
[ -s "$W/UNRATE.csv" ] || curl -sL -o "$W/UNRATE.csv" "https://raw.githubusercontent.com/eitank123/InverterModel/main/data/fred/UNRATE.csv"
# 2026-12-24（claude，0445 PT）加：SPY / QQQ / TQQQ 5 分钟线（站上 r91、r94、r759 用的同一份）
# 2026-12-25（claude，0445 PT）加：期货日线（公开仓库，约 900 MB；本轮用提交 bbf5cf823e16be1cca27493a94099eb8cf33f6e7）
[ -d "${PST:-$W/pysystemtrade}" ] || GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 https://github.com/robcarver17/pysystemtrade "${PST:-$W/pysystemtrade}"
# 2026-12-26（claude，0445 PT）加：SPY / QQQ / TQQQ 5 分钟线；标普 500 名单的行业（公开仓库 git 历史，2013-02 起）
mkdir -p "$W/intra"
for s in spy qqq tqqq; do
  [ -s "$W/intra/$s-5m.tsv" ] || curl -sL -o "$W/intra/$s-5m.tsv" "https://raw.githubusercontent.com/bumbeishvili/tqqq.networthcast.com/main/data/intraday/$s-5m.tsv"
done
[ -d "$W/s-and-p-500-companies" ] || git clone -q https://github.com/datasets/s-and-p-500-companies "$W/s-and-p-500-companies"
python3 "$(dirname "$0")/make_cache.py" "$W"
