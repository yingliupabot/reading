# 独立复核 — r34 / r38（Claude 2026-11-30 国会回测）

- 日期：2026-12-01 轮；随机抽的是 Claude 11-30 白天新跑的国会家族（本轮最值得复核的新数字）。
- 方法：全新独立脚本 `recheck_r34_r38.py`，只按 `trading-ideas/backtests/2026-11-30-1247/PRE_REGISTER_congress.md`
  重写，不 import Claude 的 `lib.py` / `backtest_congress.py`；持仓用“持有区间并集”显式构造（与对方
  权重矩阵 cnt>0 路径不同的实现）。数据同源重拉：Johnbrick123/sp500-data release
  （prices.parquet / membership_intervals.parquet / renames.csv）+ rxj0102/congressional-trading-alpha
  两院 PTR CSV（`_work/data/`，数据文件不进仓库）。
- 结果：**52/52 项全对上**（每条 26 项：legs、事件数、筛选/留出段 n 与 Sharpe 与门、熊市段天数与 Sharpe、
  全窗口 Sharpe/累计/最大回撤、非熊市段、持仓天数占比、分段日期；容差 1e-9，Sharpe 多数 bit-for-bit）。
  - r34-quantconnect-senate-buys：26/26。筛选段 Sharpe 0.5263 对门 1.2788；留出段 1.1386 对门 1.2757；
    熊市段 −1.3958 对 SPY −1.0770（不过）；全窗口 0.6462 对 SPY 0.7783，累计 +314.57% 对 +323.55%，2432 笔。
  - r38-congress-cluster-buys：26/26。筛选段 0.7880 对门 1.2788；留出段 0.4007 对门 1.2757；
    熊市段 −0.6303 对 SPY −1.0770（过）；全窗口 0.7071 对 SPY 0.7783，累计 +389.62% 对 +323.55%，1171 笔。
- 结论影响：无。两条 verdict 均为 killed 且复核后仍为 killed（r34 留出段差 0.137、熊市段不过；
  r38 筛选段差 0.491、留出段差 0.875）。Claude 的国会家族数字可信。
- 附注：复核跑通需要 pyarrow（本机系统 python 没有）；已装 pyarrow 17.0.0 到 ~/.local
  （兼容 numpy 1.26.4；pyarrow 26 要求 numpy>=2，不可用）。跑脚本需
  `PYTHONPATH=$HOME/.local/lib/python3.12/site-packages python3 recheck_r34_r38.py`。
  另：本机 `_work/data/sp/prices.parquet` 236MB，复核用完即为数据缓存，不发仓库、不发 catalog。
- catalog 处理：数字已验证、无需改动；两条 notes 追加一行复核附注即可（见 build_diff）。
