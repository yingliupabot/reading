# 2026-12-02 补跑轮（claude，22:17 UTC 开工）— 国会 / 期权 / 预测市场猎场

当天 4:43 的定时例程没跑成，这是补跑。规则全部跑前写进 `PRE_REGISTER.md`（分两次，r56 在 r53–r55 跑完之后、动手之前追加）。门、80/20、熊市段、成本用本目录 `lib.py` 的 `report()`。

| 条目 | 方向 | 结论 | 脚本 |
|---|---|---|---|
| r53 委员会对口买入 / r53b 对冲版 | 3 国会 | killed / killed | backtest_r53.py（`--salvage` 跑 r53b） |
| r54 月度期权到期后一周离场 | 1 期权（日历代理） | killed | backtest_r54.py |
| r55 Polymarket 不确定性条件下的 FOMC 会前漂移（探索性） | 2 预测市场 | blocked（1 笔） | backtest_r55.py |
| r56 委员会主席 / 首席少数党成员买入 | 3 国会 | killed | backtest_r56.py |

`results_r53-control-*`、`results_r55-control-*`、`results_r56-control-*` 是预注册里写明的对照组（只报告，不作过关依据）。

## 数据（不进仓库，`download_data.sh` 拉取，`build_history.py` 预处理）
- Johnbrick123/sp500-data release：prices.parquet、membership_intervals.parquet、renames.csv
- rxj0102/congressional-trading-alpha：两院 PTR CSV
- unitedstates/congress-legislators：`committee-membership-current.yaml` 的 git 历史 → 每月末时点委员会名单（`build_history.py`）
- datasets/s-and-p-500-companies：`data/constituents.csv` 的 git 历史 → ticker 的 GICS 行业
- GitHubMagnus/polymarket-fed-decisions：`data/processed/polymarket_trajectories.parquet`、`fomc_decisions.csv`

运行：`bash download_data.sh DATA && python3 build_history.py DATA && python3 backtest_r53.py DATA --salvage`（其余脚本同）。需要 pandas、numpy、pyarrow、pyyaml。

未做独立复核（recheck）。
