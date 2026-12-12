#!/usr/bin/env bash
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
# Shiller 月度数据（CAPE=PE10、长期利率；GitHub datasets/s-and-p-500），r298 用
[ -s "$W/shiller.csv" ] || curl -sL -o "$W/shiller.csv" "https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv"
