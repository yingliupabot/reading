# 2026-12-15 13:11 PT — 现金利息口径更正（r493 / quant-100 096）

用户 2026-12-15 批准：自建权重的多空策略，闲置现金按「1 − 多头敞口」计国库券利息，做空回款不计息
（散户 rebate = 0）；借券费下限 0.5%/年不变。此前 `../2026-12-15/backtest_batch1.py` 的 `finish()` 按
「1 − 净敞口」算。纯多头策略两种口径相同。规则见仓库根 `AGENT.md`「现金利息口径」一条。

这不是新的预注册试验：r493 的规则、参数、窗口、分割点（见 `../2026-12-15/PRE_REGISTER_batch3.md`）一律没动，
只换现金计息口径重跑。

| | 旧口径（1 − 净敞口） | 新口径（1 − 多头敞口） |
|---|---|---|
| 档位 | 候选 | killed |
| 全窗口 alpha（年化） | +2.05% | +1.48% |
| t_ols / t_nw（门 3.69） | 2.62 / 2.73 | 1.89 / 1.93 |
| 留出段 alpha（年化）/ t | +1.72% / 1.31 | +0.79% / 0.61 |
| 10bps 档 t | 2.45 | 1.72 |
| 全窗口 Sharpe（rf=0） | 1.02 | 0.87 |
| 累计收益 | +111.4% | +88.1% |
| 最大回撤 | −5.2% | −6.5% |
| 计息资金占比（平均） | 90% | 65% |

平均敞口：多头 35%、空头 24%、总 59%、净 10%。

文件：
- `rerun_q096_cash_long.py`：主流程重跑（复用 `../2026-12-15/` 的规则与 `common_bt`、`gate.evaluate`，n_eff=450，5/10/20bps），只替换 `finish()`；同时跑纯多头对照 q099。
- `results_q096_cash_net.json` / `results_q096_cash_long.json`：旧 / 新口径的 gate 输出（旧口径与 `../2026-12-15/results_q096.json` 逐位相同）。
- `results_q099_cash_net.json` / `results_q099_cash_long.json`：纯多头对照，两口径逐位相同。
- `summary_cash_convention.json`：汇总。
- `recheck_q096_cash_long.py` / `.json`：独立复核，不 import gate.py 和共用库；net、long 两口径的 alpha、t_ols、t_nw、留出段 t 与主流程一致；另给作者口径（1 − 总敞口）对照，t 约 1.15。

数据不进仓库：需要 `../2026-12-15/_work/` 下的 panel24.csv、ff5_daily.csv、ff5_monthly.csv（由 `../2026-12-15/fetch_panel.py` 等下载）。
