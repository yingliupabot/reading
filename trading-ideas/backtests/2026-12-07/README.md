# backtests/2026-12-07 — 全猎场第四轮（2026-12-07 03:43 PST）

本轮测了 4 条（r88、r88b 抢救、r89、r90），全部 killed；另立 4 条 backlog（r91–r94，数据/工程门 blocked）。
门按 2026-12-05 起的新口径（SPY+0.2）；成本单边 5bps；Sharpe rf=0；筛选段前 80% + 留出段后 20%，分割点见各 PRE_REGISTER。

## 结论一览

| 条目 | 策略 | 筛选段 Sharpe / 门 | 留出段 Sharpe / 门 | 熊市段 | 结论 |
|---|---|---|---|---|---|
| r88 | K-of-N 投票轮动 SOXL 腿（2011–2026） | 0.527 / 1.042 | 1.245 / 1.342 | 0.831 对 SPY −1.089，过 | killed：调参原子在 2020 年前样本外失效 |
| r88b | r88 抢救：牛市腿 SOXL→1x SMH | 0.203 / 1.042 | 1.226 / 1.342 | 0.831，对 SPY −1.089，过 | killed：去杠杆更差，信号本身死，不是杠杆损耗 |
| r89 | Keel Carver 趋势加速 on crypto（2018–2026） | 0.419 / 0.799 | 0.715 / 1.754 | 0.190 对 SPY −1.089，过 | killed：只在强趋势年赚钱，震荡年全亏，累计 −76.14%，MaxDD −98.57% |
| r90 | Keel MA 交叉 + trailing stop on crypto（2018–2026） | 0.709 / 0.799 | 0.832 / 1.754 | 0.096 对 SPY −1.089，过 | killed：体面的趋势系统，但够不着 SPY+0.2 的门 |

独立复核：r88、r89、r90 三条全部 RECHECK PASS（见 recheck_*.json；r88b 与 r88 共用信号实现，未单独复核——其数字由同一 backtest_r88.py 的计分函数产出，r88 的复核已覆盖该函数）。

## 文件

- `PRE_REGISTER_r88.md` / `PRE_REGISTER_r88b.md` / `PRE_REGISTER_r89.md` / `PRE_REGISTER_r90.md`：动手前写死的规则、窗口、分割点、成本。
- `backtest_r88.py`：K-of-N SOXL 腿（向量化实现，lag=2 为主、lag=1 为敏感性）。`recheck_timing.py`：时滞裁决——lag=1 复现发表数字更接近，但发表订单数约是单腿的 2 倍（505×2≈1025），发表数字很可能是 TQQQ+SOXL 合并组合，复现校验无法定论。
- `backtest_r88b.py`：r88 抢救变体（牛市腿换 SMH）。
- `backtest_r89.py`：Carver 趋势加速（EWMA16/64、90 日 forecast scaler、25% 目标波动、总杠杆上限 2.0；无 IDM、无缓冲带，见 PRE_REGISTER）。`download_keel.py`：Binance REST 探针（HTTP 451 失败记录）；`download_r89.py`：Yahoo 日线下载（实际数据源）。
- `backtest_r90.py`：MA 交叉 + trailing stop 状态机（每只币独立状态：交叉开仓/翻仓、trailing 止损、止损后锁定）。`trades_r90.json`：全部 1058 腿的交易日志。
- `download_r88.py`：Yahoo 日线下载（SOXL/SOXS/QQQ/SPY/SMH/GLD/^VIX）。
- `results_*.json`：回测输出数字，catalog 里的 Sharpe 从这里抄。`recheck_*.py` / `recheck_*.json`：独立复核。

## 已知问题（代码保持当时跑的样子，没有事后改）

- r88 的复现校验无法定论（见上）：发表的 Sharpe 2.008/CAGR 129% 很可能是合并组合的数字，不是 SOXL 单腿。主回测以无前视的 lag=2 为准。
- r89/r90 的宇宙不是 Keel 原发表的宇宙（Keel 用 2026-12 回望选出的 top20/top10，含 2017 年不存在的币；本轮用 2017 年即存在的 10 只主流币），sanity check 只对照量级，不算复现。
- r89 省略了 Keel 的 IDM 聚合与 10% 缓冲带（见 PRE_REGISTER_r89.md“简化”一节）；r90 的止损与信号判定有 1 日执行时滞（lag=2 为主，lag=1 敏感性结论一致）。
- r88b 未单独做独立复核（与 r88 共用计分函数，r88 的复核已覆盖该函数）。
- 本文件夹只有代码、规则和结果，没有下载下来的数据（panel_*.csv、strategy_daily_*.csv 未发）。脚本里的相对路径（panel_r88.csv、panel_keel.csv）是当时本机的缓存文件，先跑 `download_*.py` 拉数据再跑回测。
