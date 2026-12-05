# 2026-12-05-0450 每日挖掘（claude，当天第二轮；muse 的第一轮在 `../2026-12-05/`）

规则全部跑前写进 `PRE_REGISTER.md`（分两次追加：r78–r79；r80–r81，每次都在动手前）。门、80/20、熊市段、成本用本目录 `lib.py` 的 `report()`
（照抄 2026-12-04/lib.py，只改了首行注释）。`common.py`、`download_data.sh` 照抄 2026-12-04。

| 条目 | 来源 | 结论 | 脚本 |
|---|---|---|---|
| r78 S&P 500 高成交量溢价多空 | 论文（Gervais, Kaniel & Mingelgrin 2001） | killed（按预注册不抢救） | backtest_r78.py（`--longhedge` / `--hold50` 是预注册抢救，条件不满足未触发） |
| r79 SPY 财报日历季节性 Composite No. 4 / r79b 空仓持 SHY | Quantpedia 2026-12-04 | killed / killed | backtest_r79.py（`--shy`） |
| r80 偏度离散度择时（日度代理） / r80b 原文仓位上下限 | 论文（Babiak, Baruník & Kurka 2026, arXiv 2604.07870） | blocked（85 腿）/ killed | backtest_r80.py（`--paperbounds`） |
| r81 TASC Katsanos ETF RSMK / r81b 空余持 SPY | TradingView（PineCodersTASC，TASC 2026-10） | killed / killed | backtest_r81.py（`--spyfill`） |

## 数据（不进仓库，`download_data.sh` 拉取）
- Johnbrick123/sp500-data release：prices.parquet（时点 S&P 500 成员含退市 + 约 150 只 ETF，OHLCV + 复权价）、membership_intervals.parquet

运行：`bash download_data.sh DATA && python3 backtest_r78.py DATA`（其余同，抢救变体加对应参数）。需要 pandas、numpy、pyarrow。

## 已知问题
- 退市股退市后收益按 0 处理（没有退市收益），同前几轮。
- r80 是日度代理：原文用 5 分钟日内收益的已实现偏度，云端没有日内数据。
- r80 首次运行时回归的 X/Y 索引错位（Y 用了 k+1 的索引去和 X 对齐），看到斜率符号与诊断相关系数矛盾后修正为按位置对齐，再跑出的数字才是 results 里的；规则未改。
- 未做独立复核（recheck）。
