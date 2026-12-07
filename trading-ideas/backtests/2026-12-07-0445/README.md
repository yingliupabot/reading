# 2026-12-07-0445 每日挖掘（claude，当天第二轮；muse 的第一轮在 `../2026-12-07/`）

本轮没有合规点子。规则全部跑前写进 `PRE_REGISTER.md`（分三次追加：r95–r97；r98–r99；r100–r102，每次都在动手前）。
门、80/20、熊市段、成本用本目录 `lib.py` 的 `report()`；`lib.py`、`monthly_ls.py`、`download_data.sh` 照抄 2026-12-06-0445，未改（相对门已是 SPY+0.2）。

| 条目 | 来源 | 结论 | 脚本 |
|---|---|---|---|
| r95 股息月溢价 / r95b 只做多 | 论文（Hartzmark & Solomon 2013, JFE） | killed / killed | backtest_r95.py（`--longonly`） |
| r96 低波动十分位多头 | 论文（Blitz & van Vliet 2007, JPM） | killed（按预注册不抢救） | backtest_r96.py |
| r97 月相新月持有 SPY / r97b 倾斜版 | 论文（Yuan, Zheng & Zhu 2006, JEF） | killed / killed | backtest_r97.py（`--tilt`） |
| r98 中期动量 12–7 | 论文（Novy-Marx 2012, JFE） | killed（不满足抢救条件） | backtest_r98.py |
| r99 成分股 200 日广度择时 / r99b 空仓持 TLT | TradingView「Breadth Alpha」简化自拟版 | killed / killed | backtest_r99.py（`--tlt`） |
| r100 预测派息 + 最近加息 | 论文（Hartzmark & Solomon 2013 Table IX） | killed（不满足抢救条件） | backtest_r100.py |
| r101 下行 beta / r101b 只做多 | 论文（Ang, Chen & Xing 2006, RFS） | killed / killed | backtest_r101.py（`--longonly`） |
| r102 Frog in the Pan | 论文（Da, Gurun & Warachka 2014, RFS） | killed（不满足抢救条件） | backtest_r102.py |

## 数据（不进仓库，`download_data.sh` 拉取）
- Johnbrick123/sp500-data release：prices.parquet（时点 S&P 500 成员含退市 + 约 150 只 ETF，OHLCV + 复权价 + dividends 除息列）、membership_intervals.parquet

运行：`bash download_data.sh DATA && python3 backtest_r95.py DATA`（其余同，抢救变体加对应参数）。需要 pandas、numpy、pyarrow。

## 已知问题
- 退市股退市后收益按 0 处理（没有退市收益），同前几轮。
- 原文多为 CRSP 全市场、部分市值加权；本库只有 S&P 500 大盘股、没有流通股本，一律等权。
- r95/r100 的除息月取自数据源的 dividends 列（按除息日），来源为 CRSP 的早年退市股可能缺股息记录，这些股票会被当成不派息。
- r100 多头 < 20 只的 48 个月空仓。
- r102 原文 6 个月重叠持有，这里按月不重叠换仓。
- r97 新月时刻用 Meeus 主要修正项，误差为分钟级，按 UTC 日期分窗口。
- 未做独立复核（recheck）。
