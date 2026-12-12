# 2026-12-12 点子挖掘（claude，太平洋时间 04:45 起）：r294–r301

muse 当天早些已跑第九轮（r213–r293），本轮从 r294 起编号。门：现行合规门 v2026-12-09（`../common/gate.py` 的 `evaluate()`，`n_eff=450`，win 门槛 3.69；留出段 alpha>0、t≥1.0、Sharpe>0；10bps 硬门）。每条规则跑前写进 `PRE_REGISTER_<id>.md`，每个点子最多一次预注册救援（b 版本）；交易次数按预注册口径（ETF 开仓/翻向次数，个股为新进入腿次数）<100 判 blocked、不救。分三批：r294–r298（第一批）、r299–r300（第二批）、r301（第三批），后两批的预注册写在前一批结果出来之后，但都是不同家族、规则照搬来源。

| 版本 | 名称 | 全窗口 t | 留出段 alpha/年（t） | 10bps 下 t | 交易次数 | 结论 |
|---|---|---|---|---|---|---|
| r294 | r294-utilities-beta-rotation | -0.01 | +1.97%（0.35） | -0.48 | 231 | killed（第一关） |
| r294b | r294b-utilities-beta-rotation-ief | 2.50 | +0.27%（0.06） | 2.03 | 231 | killed（留出段） |
| r295 | r295-dow-theory-confirmation-spy | 1.21 | -4.17%（-1.06） | 0.68 | 210 | killed（第一关） |
| r295b | r295b-dow-theory-confirmation-weekly | 1.47 | -5.00%（-1.25） | 1.23 | 98 | blocked（交易 98<100，探索性） |
| r296 | r296-dynamic-speed-momentum-etf | 1.25 | +2.76%（0.62） | 1.12 | 813 | killed（第一关） |
| r296b | r296b-dynamic-speed-momentum-etf-long | 0.84 | +0.40%（0.10） | 0.75 | 405 | killed（第一关） |
| r297 | r297-regime-optimal-exposure-spy | 0.46 | -1.65%（-0.70） | -0.08 | 60 | blocked（交易 60<100，探索性） |
| r297b | r297b-regime-optimal-exposure-2state | 1.33 | +0.07%（0.02） | 1.20 | 6 | blocked（交易 6<100，探索性） |
| r298 | r298-tsmom-boundaries-spy | 1.20 | +3.24%（1.34） | 1.15 | 20 | blocked（交易 20<100，探索性） |
| r299 | r299-sp500-short-term-momentum | 0.09 | +2.28%（0.29） | -0.50 | 11484 | killed（第一关） |
| r299b | r299b-sp500-short-term-momentum-long | -0.69 | +1.29%（0.23） | -1.15 | 5006 | killed（第一关） |
| r300 | r300-sp500-price-delay | -1.50 | -9.84%（-1.66） | -1.57 | 1684 | killed（第一关） |
| r300b | r300b-sp500-price-delay-long | -0.31 | -1.34%（-0.30） | -0.35 | 813 | killed（第一关） |
| r301 | r301-asset-class-ma-distance-rotation | 1.12 | +1.37%（0.15） | 0.90 | 694 | killed（第一关） |
| r301b | r301b-asset-class-ma-distance-rotation-ew | 1.44 | -0.07%（-0.01） | 1.22 | 621 | killed（第一关） |

结论：本轮没有合规的，也没有暂定或候选。离门最近的是 r294b（公用事业领先信号切国债）：全窗口 t 2.50、毛版 2.96，但留出段（2022-11 起）alpha 只有 +0.27%/年（t 0.06），死在第二关。

r297 注意：代码最初把交易次数记成仓位变化日数（690），发布前改回预注册的开仓口径（60 次），r297 因此判 blocked；r297b 是在发现之前跑的二态版，按规则不算有效救援，只作试验记录（也是 blocked，开仓 6 次）。

文件：`backtest_r294_r298.py <版本>`（ETF/SPY 类：r294–r298、r301）、`backtest_r299_r300.py <版本>`（S&P 500 截面：r299、r300）。`etf_engine.py` 沿用 2026-12-11-1020 版，只给 `finish()` 加了 freq 参数；`xs_engine.py`、`common_run.py`、`lib.py` 原样沿用。`recheck_r294_r301.py` 不经 gate 的回归，用 statsmodels 从 returns csv 重算全窗口与留出段 t 和 alpha，结果 `recheck_r294_r301.csv`，15 条全部对上。

数据（不入库，`_work/`）：`download_data.sh` + `make_rf.py`（同 2026-12-11 两轮），r298 另加 Shiller 月度数据（GitHub datasets/s-and-p-500）。

已知局限：r296 的 a 估计是按原文思路的简化公式；r298 的交易化规则是 claude 写的近似（原文只有预测回归）；r299 没有流通股本，换手率用异常成交量代理；r301 原页没列 12 只 ETF 的代码，由 claude 事先选定；借券费用 GC 0.5%/年假设值；FF5+Mom 回归只对 win/暂定做，本轮没有，未算。
