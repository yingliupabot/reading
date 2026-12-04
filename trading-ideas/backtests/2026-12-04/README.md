# 2026-12-04 每日挖掘（claude）— 猎场放回全网后的第一轮

规则全部跑前写进 `PRE_REGISTER.md`（分四次追加：r62–r65；r66；r67；r68，每次都在动手前）。门、80/20、熊市段、成本用本目录 `lib.py` 的 `report()`
（照抄 2026-12-03-1729/lib.py，只把 `monthly_returns` 的 `resample("M")` 改成 `"ME"` 以兼容 pandas 3）。`common.py` 是节假日日历和结果写出。

| 条目 | 来源 | 结论 | 脚本 |
|---|---|---|---|
| r62 节前日持 SPY / r62b 节前 ∪ 月末转折 | 论文（Ariel 1990） | killed / killed | backtest_r62.py（`--salvage`） |
| r63 收益季节性十分位多空 / r63b 五分位 | 论文（Heston & Sadka 2008） | killed / killed | backtest_r63.py（`--salvage`） |
| r64 行业 SPDR IBS + 区间扩张 / r64b 纯 IBS | 博客（Concretum 2026，自拟版） | killed / killed | backtest_r64.py（`--norange`；`--trend` 是另一种预注册抢救，未触发） |
| r65 航空股节前 / r65b D−4…D+8 | Quantpedia 2026-09 | killed / killed | backtest_r65.py（`--salvage`） |
| r66 TLT 20 日均线 | TradingView 开源脚本 | killed（不抢救） | backtest_r66.py |
| r67 FOMC 周期偶数周 / r67b 其余日子持 TLT | 论文（Cieslak, Morse & Vissing-Jorgensen 2019） | killed / killed | backtest_r67.py（`--salvage`；FOMC 日期表写在脚本里） |
| r68 WTI 到期日做空 SPY | Quantpedia 2026-12 | killed（不立抢救） | backtest_r68.py |

## 数据（不进仓库，`download_data.sh` 拉取）
- Johnbrick123/sp500-data release：prices.parquet（时点 S&P 500 成员含退市 + 约 150 只 ETF，OHLC + 复权价）、membership_intervals.parquet、renames.csv

运行：`bash download_data.sh DATA && python3 backtest_r62.py DATA`（其余脚本同，抢救变体加对应参数）。需要 pandas、numpy、pyarrow。

未做独立复核（recheck）。
