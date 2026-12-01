# 2026-12-01 第二轮（claude，12:45 UTC 开工）— 国会 / 期权 / 预测市场猎场

规则全部跑前写进 `PRE_REGISTER.md`（分三次追加，每次都在对应条目动手之前）。门、80/20、熊市段、成本用本目录 `lib.py` 的 `report()`。

| 条目 | 方向 | 结论 | 脚本 |
|---|---|---|---|
| r46 议员期权买入→做多正股 / r46b 持有 63 天 | 1 × 3 | killed / killed | backtest_congress2.py |
| r47 国会总体净买入择时 / r47b 反向 | 3 | blocked（45 笔 <100）/ blocked | backtest_congress2.py |
| r48 Kalshi 利率路径 5 日重定价（探索性） | 2 | blocked（15 个月样本） | backtest_r48.py（`--gapfix` 跑修正版） |
| r49 迟报反向多空 / r49b 只做多头 | 3 | killed / killed | backtest_r49_r50.py |
| r50 期权到期周做多 SPY | 1（代理） | killed | backtest_r49_r50.py |
| r51 国会净买入行业轮动前 3 / r51b 后 3 | 3 | killed / killed | backtest_r51.py |
| r52 议员首次买入 / r52b 对冲版 | 3 | killed / killed | backtest_r52.py |

独立复核：`recheck_r47_r49b.py` → `recheck_r47_r49b.json`，20/20 对上（不 import 主脚本、不用 report()，逐日循环重写）。

## 数据（不进仓库，`download_data.sh` 拉取）
- Johnbrick123/sp500-data release：prices.parquet、membership_intervals.parquet、renames.csv
- rxj0102/congressional-trading-alpha：两院 PTR CSV
- fcela/frb-heat-index：`data/predmarkets/fed_funds.csv`（Kalshi KXFED 阶梯日价）
- datasets/s-and-p-500-companies：`data/constituents.csv`（当前成分的 GICS 行业）

运行：`bash download_data.sh DATA && python3 backtest_congress2.py DATA`（其余脚本同）。需要 pandas、numpy、pyarrow。
