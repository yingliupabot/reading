# 2026-12-13 点子挖掘（claude，太平洋时间 04:45 起）：r347–r351

muse 当天早些已推到 r346，本轮从 r347 起编号。门：现行合规门 v2026-12-09（`../common/gate.py` 的 `evaluate()`，`n_eff=450`，win 门槛 3.69；留出段 alpha>0、t≥1.0、Sharpe>0；10bps 硬门）。每条规则跑前写进 `PRE_REGISTER_<id>.md`，每个点子最多一次预注册救援（b 版本）；交易次数按预注册口径（ETF 开仓/翻向次数，个股为新进入腿次数）<100 判 blocked、不救。分两批：r347–r350（第一批，四个经典战术资产配置，同批冻结）、r351（第二批，预注册写在第一批结果出来之后，但是不同家族、规则照搬来源）。

| 版本 | 名称 | 全窗口 t | 留出段 alpha/年（t） | 10bps 下 t | 交易次数 | 结论 |
|---|---|---|---|---|---|---|
| r347 | r347-lethargic-asset-allocation | 2.53 | -0.52%（-0.22） | 2.52 | 18 | blocked（交易 18<100，探索性） |
| r348 | r348-vaa-g4 | 1.60 | -3.94%（-1.15） | 1.27 | 150 | killed（第一关） |
| r348b | r348b-vaa-g4-top2 | 1.74 | -4.62%（-1.53） | 1.40 | 192 | killed（第一关） |
| r349 | r349-protective-asset-allocation | 1.71 | -0.41%（-0.16） | 1.48 | 238 | killed（第一关） |
| r349b | r349b-protective-asset-allocation-pf1 | 1.68 | -0.17%（-0.07） | 1.47 | 232 | killed（第一关） |
| r350 | r350-composite-dual-momentum | 0.67 | -0.86%（-0.31） | 0.58 | 118 | killed（第一关） |
| r350b | r350b-composite-dual-momentum-avg | 0.09 | -1.78%（-0.63） | 0.00 | 158 | killed（第一关） |
| r351 | r351-sp500-quarter-end-month-momentum | 0.83 | +3.12%（0.63） | 0.59 | 8064 | killed（第一关） |
| r351b | r351b-sp500-quarter-end-month-winners-vs-spy | -1.05 | -0.65%（-0.26） | -1.69 | 4109 | killed（第一关） |

结论：本轮没有合规的，也没有暂定或候选。探索性数字最高的是 r347（Keller LAA）：全窗口 t 2.53、Sharpe 1.07 对 SPY 0.74、回撤 -18.6% 对 -50.8%，但 20 年只开仓/翻向 18 次（blocked），而且留出段（2020-12 起）alpha -0.52%/年（t -0.22），按门也会死在第二关。killed 里最接近的是 r348b（VAA-G4 前 2 名），t 1.74。共同死因：留出段 alpha 为负，2022 年股债同跌、2023–26 年牛市里防守资产拖后腿。

文件：`backtest_r347_r350.py <版本>`（ETF 类：r347、r348、r348b、r349、r349b、r350、r350b）、`backtest_r351.py <版本>`（S&P 500 截面：r351、r351b）。`lib.py`、`etf_engine.py`、`xs_engine.py`、`common_run.py`、`make_rf.py` 原样沿用 2026-12-12-1245（只在文件头加了一行说明）。`recheck_r347_r351.py` 不经 gate 的回归，用 statsmodels 从 returns csv 重算全窗口与留出段 t 和 alpha，结果 `recheck_r347_r351.csv`，9 条全部对上。

数据（不入库，`_work/`）：`download_data.sh` + `make_rf.py`；r347 另加 FRED UNRATE（GitHub 副本 eitank123/InverterModel，当前 vintage）。

已知局限：r347 用的是修订后的失业率，不是当时实时可得的数值，SPY 收盘价代替 $SPX；r348 用 SPY/EFA/EEM/AGG 代替原文 VOO/VEA/VWO/BND；r349 价格面板没有 VGK 和 GSG，VGK 用 EFA 代替、GSG 去掉（N=11），窗口从 2008-05 起；r350 用 LQD 代替原文中期信用（CSJ 不在面板），窗口从 2008-06 起；r351 来源是市值加权，本库没有流通股本，改等权；借券费用 GC 0.5%/年假设值；FF5+Mom 回归只对 win/暂定做，本轮没有，未算。
