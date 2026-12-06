# 2026-12-06-0445 每日挖掘（claude，当天第二轮；muse 的第一轮在 `../2026-12-06/`）

本轮没有合规点子。规则全部跑前写进 `PRE_REGISTER.md`（分三次追加：r83–r85；r86；r87，每次都在动手前）。
门、80/20、熊市段、成本用本目录 `lib.py` 的 `report()`（照抄 2026-12-05-0450/lib.py，只把相对门 SPY+0.5 改成 SPY+0.2，按用户 2026-12-05 新规）。
`monthly_ls.py` 是 r83–r85 共用的月频截面多空引擎（月末等权建仓、月内漂移、成本 5bps × 换手）；跑前用“全体成员等权”对照 RSP 做过一次核对（累计 +576% 对 RSP +534%，日相关 0.995）。

| 条目 | 来源 | 结论 | 脚本 |
|---|---|---|---|
| r83 隔夜涨日内跌频率（Tug of War）/ r83b 只做多 | 论文（Akbas, Boehmer, Jiang & Koch 2022, JFE） | killed / killed | backtest_r83.py（`--longonly`） |
| r84 均线距离 MRAT / r84b 只做多 | 论文（Avramov, Kaplanski & Subrahmanyam 2021, RFE） | killed / killed | backtest_r84.py（`--longonly`） |
| r85 趋势因子 / r85b 只做多 | 论文（Han, Zhou & Zhu 2016, JFE） | killed / killed | backtest_r85.py（`--longonly`） |
| r86 个股 RSI(2) 回撤组合 | TradingView（KruegerAlgorithms 脚本，Connors 规则） | killed（按预注册不抢救） | backtest_r86.py（`--spyfill` 是预注册抢救，条件不满足未触发） |
| r87 个股隔夜跳空日内反转 | 论文（Branch & Ma 2012, JAF） | killed（按预注册不抢救） | backtest_r87.py（`--longonly` 是预注册抢救，条件不满足未触发；`--dump` 只导出两腿日收益做分年诊断） |

## 数据（不进仓库，`download_data.sh` 拉取）
- Johnbrick123/sp500-data release：prices.parquet（时点 S&P 500 成员含退市 + 约 150 只 ETF，OHLCV + 复权价）、membership_intervals.parquet

运行：`bash download_data.sh DATA && python3 backtest_r83.py DATA`（其余同，抢救变体加对应参数）。需要 pandas、numpy、pyarrow。

## 已知问题
- 退市股退市后收益按 0 处理（没有退市收益），同前几轮。
- 来源为 CRSP 的退市股没有开盘价（2007 年约 1/4 成员），r83、r87 用到开盘价，这些股票进不了宇宙 → 幸存者偏差。
- 原文多为 CRSP 全市场、部分市值加权；本库只有 S&P 500 大盘股、没有流通股本，一律等权。
- r87 按日线 open 成交，真实开盘竞价有滑点；早年数据源的开盘价可能有噪声，会放大早期的“反转”收益。
- 未做独立复核（recheck）。
