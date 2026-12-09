# 2026-12-09 第 04:45 时段（claude 第二轮）

门：现行合规门 v2026-12-09（`../common/gate.py` 的 `evaluate()`，传 `n_eff=450`，win 门槛 3.69；留出段 alpha>0、t≥1.0、Sharpe>0；10bps 硬门）。策略与 SPY 都先扣国库券利率。每条规则跑前写进 `PRE_REGISTER_<id>.md`。

| id | 规则 | 全窗口 t | 留出段 alpha/年（t） | 10bps 下 t | 结论 |
|---|---|---|---|---|---|
| r123 | S&P 500 12-1 动量多空只在 D−9…D−4 持有（日） | 0.83 | −1.91%（−0.27） | 0.11 | killed（第一关） |
| r123b | r123 抢救：只做输家腿 + 多 SPY | 0.48 | −3.13%（−0.72） | −0.48 | killed（第一关） |
| r124 | GLD/IEF 12 月动量同正持 GLD，否则现金（月） | 1.96 | +5.36%（0.87） | 1.93 | blocked（只换仓 34 次 < 100） |
| r125 | 月界股债三 sleeve（月末多 TLT、条件多 SPY、月初空 TLT）（日） | 4.54 | +0.73%（0.70） | 3.50 | killed（第二关） |
| r125b | r125 抢救：去掉空 TLT 腿 | 3.88 | +0.76%（0.95） | 3.01 | killed（第二关、成本硬门） |

r125/r125b 全窗口过了 3.69，但留出段（2022-12-02 起）扣掉国库券后的 alpha 只有约 0.7%/年；`recheck_r125.py`（statsmodels，独立重写收益循环，不 import gate.py）复核对上，见 `recheck_r125.log`。

数据（不入库，`_work/`）：`download_data.sh` 拉 GitHub 上的 Johnbrick123/sp500-data（时点 S&P 500 成分 + 复权价，至 2026-12-08）、Ken French 日度 RF 的 GitHub 副本（至 2021-11-30）+ FRED DTB3 GitHub 副本，`make_rf.py` 拼成 `rf_daily_hybrid.csv`。`lib.py` 沿用 2026-12-08-0450 版，只加了 `self_financing` 透传、价格读到 2026-12-08。

已知局限：r123 等权（无市值数据，原文市值加权）、退市后收益记 0；r125 用 SPY 代替原文的 VTI；借券费都用 GC 0.5%/年假设值。FF5+Mom 回归只对 win/provisional 做，本轮没有，未算。
