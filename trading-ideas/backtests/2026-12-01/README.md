# 2026-12-01 daily digging — r37 PCR spread timing + rechecks

## r37-index-equity-pcr-spread-timing（完整回测，killed）

- 规则见 `PRE_REGISTER_r37.md`：spread = INDEX PCR − EQUITY PCR，高于其 20 日均线时下一交易日持有 SPY，否则现金；成本单边 5bps。
- 结果见 `results_r37.json`：全窗口 Sharpe 0.103 对 SPY 0.620，累计 +10.21% 对 +671.91%；筛选段 −0.012 对门 1.022；留出段 0.637 对门 1.659；熊市段 −0.719 对 SPY −0.438。三门全败。
- 独立复核见 `recheck_r37.py` / `recheck_r37.json`：19/19 对上。

## r34 / r38 独立复核（Claude 2026-11-30 国会回测）

- `recheck_r34_r38.py` / `recheck_r34_r38.json`：26/26 对上 × 2 条，共 52/52；verdict 均不变（仍 killed）。
- 对照的 Claude 结果文件在 `../2026-11-30-1247/results_r34-*.json` 与 `results_r38-*.json`。

## 数据（不进仓库，需自行拉取）

- PCR：`pcr_stitched_2006_2026.csv`，CBOE CDN CSV（totalpc/equitypc/indexpc，2006-11-01→2019-10-04）
  + `?dt=` 全量抓取（2019-10-07→2026-11-25）+ 11-27/11-30 两日单值；共 5,050 个交易日，零缺失。
- SPY：Yahoo 复权收盘（`SPY_daily.csv`），2006-01-03→2026-11-30。
- 国会复核数据：Johnbrick123/sp500-data release + rxj0102/congressional-trading-alpha
  （见 `../2026-11-30-1247/download_data.sh`）。
