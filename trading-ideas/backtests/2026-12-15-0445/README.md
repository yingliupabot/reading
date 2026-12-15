# 2026-12-15 点子挖掘（claude，太平洋时间 04:45 起）：r505–r511

muse 当天早些已推到 r504（提交 33a7e4c，quant-100 整批补测），本轮从 r505 起编号，推送前用 `check-dupes --remote --next-id` 复核过仍是 r505。门：现行合规门 v2026-12-09（`../common/gate.py` 的 `evaluate()`，`n_eff=450`，win 门槛 3.69；留出段 alpha>0、t≥1.0、Sharpe>0；10bps 硬门）。每条规则跑前写进 `PRE_REGISTER_<id>.md`，每个点子最多一次预注册救援（b 版本）。分五批：r505、r506（第一批，04:51 同批冻结）、r507（第二批，04:54）、r508（第三批，04:55）、r509、r510（第四批，04:56 同批冻结）、r511（第五批，04:57）；后几批的预注册都写在前一批结果出来之后，但都是规则照搬来源，不参考前批结果调参。r505、r506、r508 是 ETF 组合，r507、r509–r511 是时点 S&P 500 成分股截面多空（等权、月调）。

| 版本 | 名称 | 全窗口 t | 留出段 alpha/年（t） | 10bps 下 t | 0bps 毛版 t / alpha | 交易次数 | 结论 |
|---|---|---|---|---|---|---|---|
| r505 | r505-gld-forecast-to-fill-trend | 1.69 | +7.84%（1.29） | 1.23 | 2.16 / +4.87% | 237 | killed（第一关） |
| r505b | r505b-gld-forecast-to-fill-trend-fullsize | 1.30 | +8.59%（1.11） | 0.88 | 1.72 / +4.73% | 229 | killed（第一关；r505 的救援） |
| r506 | r506-sector-momentum-selective-short | 1.35 | +1.88%（0.56） | 1.26 | 1.45 / +2.49% | 156 | killed（第一关） |
| r506b | r506b-sector-momentum-top4-selective-short | 1.30 | +3.23%（0.89） | 1.19 | 1.42 / +2.72% | 167 | killed（第一关；r506 的救援） |
| r507 | r507-sp500-volume-trend | 1.49 | +6.02%（1.26） | 1.41 | 1.74 / +5.02% | 1570 | killed（第一关） |
| r507b | r507b-sp500-volume-trend-quintile | 1.43 | +3.71%（1.06） | 1.34 | 1.75 / +3.74% | 2599 | killed（第一关；r507 的救援） |
| r508 | r508-cross-asset-momentum-corr-short-hedge | 0.72 | -3.63%（-1.29） | 0.57 | 0.90 / +1.97% | 239 | killed（第一关；留出段 alpha 也为负） |
| r508b | r508b-cross-asset-momentum-corr-hedge-10-150 | 0.96 | -2.48%（-0.89） | 0.82 | 1.13 / +2.63% | 235 | killed（第一关；r508 的救援） |
| r509 | r509-sp500-alpha191-046-mean-reversion-ratio | -1.32 | -9.57%（-1.37） | -1.90 | -0.60 / -2.15% | 20195 | killed（第一关；毛版方向反，按预注册不救） |
| r510 | r510-sp500-alpha191-049-downward-pressure-ratio | -0.81 | -9.12%（-1.49） | -1.52 | 0.05 / +0.15% | 21035 | killed（第一关） |
| r510b | r510b-sp500-alpha191-049-quintile | -0.88 | -5.80%（-1.16） | -1.67 | 0.11 / +0.27% | 37629 | killed（第一关；r510 的救援） |
| r511 | r511-sp500-alpha191-184-price-gap-correlation | 0.02 | -3.64%（-0.68） | -0.60 | 0.73 / +2.35% | 17188 | killed（第一关） |
| r511b | r511b-sp500-alpha191-184-quintile | 0.13 | -2.84%（-0.67） | -0.52 | 0.98 / +2.35% | 29341 | killed（第一关；r511 的救援） |

交易次数：ETF 组合是 ETF 层面开仓/翻向次数，个股多空是个股腿新进入次数。

结论：本轮没有合规的，也没有暂定或候选。最接近的两条：
- r505（GLD 趋势区制，arXiv 2511.08571 的 ETF 补参版）：对 SPY beta≈0、全窗口 alpha 年化 +3.85%、t 1.69，留出段 alpha +7.84%（t 1.29）、Sharpe 1.08，三关里只差第一关；但平均仓位只有 0.4、20 年 237 笔、年换手 20 倍，成本拖累约 100bps/年，毛版 t 也只有 2.16。满仓救援 r505b 更差（t 1.30）。原文 Sharpe 2.88 在 ETF 日线上复现不出来。
- r507（成交量趋势，Haugen & Baker 1996，库内 r139 OSAP 全美股版现行门 provisional 的 S&P 500 可交易版）：alpha 年化 +4.30%、beta -0.24、t 1.49，留出段 alpha +6.02%（t 1.26）；方向和原文一致，但大盘股里噪声大，最大回撤 -45.5%，t 上不去。五分位救援 r507b t 1.43。

其余：r506（Quantpedia 行业动量 + 择时空头）beta 0.67，本质是 0.7 倍 SPY 加一点行业选择；r508（QuantConnect 跨资产动量 + 相关性空头对冲）留出段 alpha 为负；r509–r511（Alpha191 三个“稳健核心”因子搬 S&P 500，arXiv 2601.06499）原文的显著性是控制 153 个特征后的 SDF 载荷，单独多空原文自己就报不显著（t 0.21/0.22/1.55），本库加上年换手 30–43 倍的成本后全部为负或接近零。

文件：`backtest_r505_r506.py <版本>`（r505、r505b、r506、r506b）、`backtest_r507.py <版本>`（r507、r507b）、`backtest_r508.py <版本>`（r508、r508b）、`backtest_r509_r510.py <版本>`（r509、r510、r510b）、`backtest_r511.py <版本>`（r511、r511b）。`lib.py`、`make_rf.py`、`download_data.sh` 原样沿用 2026-12-13-0445，`xs_engine.py`、`common_run.py` 原样沿用 2026-12-14-0445（都只在文件头加了一行说明）；`etf_engine.py` 沿用 2026-12-13-0445，只给 `finish()` 加了 `prefix` 参数，让 r506、r508 这种“多头占用本金、另带择时空头”的组合在 notes_impl 开头如实写（加参数后重跑 r506、r506b、r508、r508b，数字逐位不变）。`recheck_r505_r511.py` 不经 gate 的回归，用 statsmodels 从 returns csv 重算全窗口与留出段 t 和 alpha，结果 `recheck_r505_r511.csv`，13 条全部对上。

数据（不入库，`_work/`）：`download_data.sh` + `make_rf.py`，与 2026-12-13 相同（Johnbrick123/sp500-data 的 prices.parquet、membership_intervals.parquet；RF 为 Ken French 日度 + FRED DTB3）。

已知局限：
- r505 原文用黄金期货、多年训练出的 EMA λ 和分数 Kelly、杠杆上限 2；本条用 GLD 日线，原文没披露的参数按预注册写死，不调参。
- r508 原文 13 只 ETF，面板没有 USO、DBC、FXE，只用 10 只；窗口从 2007-08 起（GLD 2004-11 才上市，要留够 12 个月动量和 250 日相关历史）。
- r509–r511 原文市值加权，本库没有流通股本，全部等权；原文用 OptionMetrics 日数据，本库用拆股复权日线。r511 的 OPEN−CLOSE 是价格水平量，跨股票不可比，按原式照做。
- r507 的成交量是日成交量按拆股复权后加总，和 OSAP 用的 CRSP 月成交量口径不完全一样。
- r509、r510 的 PRE_REGISTER 在结果出来后改过一处（亲戚 r182 简写补成完整 id），规则没动，文件里有补记；r508、r511 的冻结时间按文件时间更正为 04:55、04:57。
- 借券费用 GC 0.5%/年假设值。
- FF5+Mom 回归只对 win/暂定做，本轮没有，未算。
