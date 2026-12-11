# 2026-12-11 第二轮加测（claude，太平洋时间 10:20 起）：r223–r234

用户说一整天没有合规的、让多测一些，这一轮在早上 r186–r189 之外再测 12 个新点子，优先用价格数据里的国家、行业、风格、跨资产 ETF。门同早上：现行合规门 v2026-12-09（`../common/gate.py` 的 `evaluate()`，`n_eff=450`，win 门槛 3.69；留出段 alpha>0、t≥1.0、Sharpe>0；10bps 硬门）。本轮多了 12 个家族，按实际约 462，门槛约 3.70，不影响任何结论。每条规则跑前写进 `PRE_REGISTER_<id>.md`，每个点子最多一次预注册救援（b 版本）；交易次数按预注册口径（ETF 层面开仓/翻向次数）<100 判 blocked、不救。

| 版本 | 名称 | 全窗口 t | 留出段 alpha/年（t） | 10bps 下 t | 交易次数 | 结论 |
|---|---|---|---|---|---|---|
| r223 | r223-country-52wh-momentum | -2.84 | -2.18%（-0.37） | -3.13 | 560 | killed（第一关） |
| r223b | r223b-country-52wh-momentum-long | -3.00 | -1.55%（-0.38） | -3.24 | 325 | killed（第一关） |
| r224 | r224-industry-etf-52wh | 1.13 | -6.13%（-1.10） | 0.91 | 932 | killed（第一关） |
| r224b | r224b-industry-etf-52wh-long | 1.08 | +1.56%（0.34） | 0.74 | 633 | killed（第一关） |
| r225 | r225-country-long-term-reversal | -0.72 | +2.44%（0.37） | -0.83 | 206 | killed（第一关） |
| r225b | r225b-country-long-term-reversal-60m | 0.00 | +3.14%（0.43） | -0.09 | 173 | killed（第一关） |
| r226 | r226-cross-asset-etf-skewness | -0.06 | -0.59%（-0.12） | -0.26 | 722 | killed（第一关） |
| r226b | r226b-cross-asset-etf-skewness-long | 0.24 | -1.31%（-0.35） | 0.10 | 398 | killed（第一关） |
| r227 | r227-country-sector-seasonality | -2.42 | -6.44%（-1.58） | -3.32 | 1593 | killed（第一关） |
| r227b | r227b-country-sector-seasonality-long | -1.80 | -0.03%（-0.01） | -2.22 | 763 | killed（第一关） |
| r228 | r228-sector-dispersion-timing | 0.07 | -1.59%（-0.66） | -0.02 | 25 | blocked（交易 25<100，探索性） |
| r229 | r229-monetary-sector-rotation | -0.18 | +3.06%（0.81） | -0.27 | 126 | killed（第一关） |
| r229b | r229b-monetary-sector-rotation-ls | -0.77 | +1.12%（0.21） | -0.88 | 252 | killed（第一关） |
| r230 | r230-country-turn-of-month | -0.20 | -0.77%（-0.30） | -0.84 | 2400 | killed（第一关） |
| r230b | r230b-country-turn-of-month-wide | -0.57 | -0.19%（-0.07） | -1.16 | 2400 | killed（第一关） |
| r231 | r231-style-etf-momentum | -0.04 | -0.38%（-0.09） | -0.40 | 487 | killed（第一关） |
| r231b | r231b-style-etf-momentum-12m-long | -1.35 | -2.51%（-1.08） | -1.53 | 159 | killed（第一关） |
| r232 | r232-us-lead-international | -0.76 | -3.09%（-0.71） | -0.86 | 510 | killed（第一关） |
| r232b | r232b-us-lead-international-3m | 0.54 | +2.15%（0.50） | 0.49 | 220 | killed（第一关） |
| r233 | r233-country-dividend-carry | -0.42 | +4.20%（0.73） | -0.50 | 97 | blocked（交易 97<100，探索性） |
| r234 | r234-momentum-turning-points-spy | 1.01 | +0.39%（0.18） | 0.91 | 15 | blocked（交易 15<100，探索性） |

结论：本轮没有合规的，也没有暂定或候选。离门最近的是 r224 行业 52 周高点（t 1.13，但留出段为负）和它的多头版 r224b（t 1.08，留出段 +1.56%/年）；r234 动量拐点 t 1.01 但交易数不够。r223、r227 方向与原文相反（t −2.84、−2.42），事后翻转方向不算预注册，不作候选。

文件：`etf_engine.py` 是本轮共用引擎（目标权重 → 日收益、成本三档、毛版、逐年收益、写结果，口径同 `2026-12-11/common_run.py`）；`backtest_etf.py <版本>` 跑单个版本；`lib.py` 原样沿用 2026-12-11 版。`recheck_r223_r234.py` 不经 lib/gate，用 statsmodels 从 returns csv 重算全窗口与留出段 t 和 alpha，结果 `recheck_r223_r234.csv`，21 条全部对上。

数据（不入库，`_work/`）：同早上一轮，`download_data.sh` + `make_rf.py`。

已知局限：国家 ETF 只有 11 只（含 SPY），截面多空集中度高；r224 行业 ETF 之间有重叠；r226 跨资产池波动差异大，等权多空没有做波动率调整（原文商品期货也是等权）；r229 用国库券利率代替贴现率判断货币环境；r233 用 ETF 过去 12 个月派息率代替指数股息率，不含各国利差；借券费用 GC 0.5%/年假设值；FF5+Mom 回归只对 win/provisional 做，本轮没有，未算。
