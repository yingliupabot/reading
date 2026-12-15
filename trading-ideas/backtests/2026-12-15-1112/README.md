# 2026-12-15 加挖轮（claude，11:12 起）

起因：Ying 在 2026-12-15 要求继续挖，挖到至少一条「候选」（现行门 v2026-12-09 下全窗口 t ≥ 2 且留出段过）才停。
结果：7 批 80 个预登记版本 + 9 个抢救版，共 89 个，**全部 killed**，没有候选。第 1–5 批（77 个）全窗口 t ≥ 2 的 22 个全部死在留出段或交易数不足；第 6–7 批（12 个，coordinator 转达继续挖之后换的新方向）最接近的是 r585 新纳入成分股做空（t 1.977，留出段过）和 r589 比特币 FOMC 偶数周（t 3.07，留出段 alpha 为负）。

全部规则在跑之前写进 PRE_REGISTER_*.md；判定一律用 `../common/gate.py` 的 `evaluate(n_eff=450)`（win 门槛 3.69；月度 70/30、日度 80/20 切分；10/20bps 压力档）。

## 文件对照

| 批次 | 预登记 | 代码 | 版本 | 汇总 |
|---|---|---|---|---|
| 1 跨资产配置 / 多空横截面 | PRE_REGISTER_batch.md | backtest_batch.py + batch_engine.py | r512–r542（31） | screen_summary_all.csv（只含第 1 批，文件名沿用代码里的名字） |
| 2 策略库战术配置 | PRE_REGISTER_batch2.md | backtest_batch2.py + batch2_engine.py | r543–r555（13） | screen_summary_batch2.csv |
| 3 战术配置 / 静态组合 / 成分股动量 | PRE_REGISTER_batch3.md | backtest_batch3.py | r556–r567（12） | screen_summary_batch3.csv |
| 4 杠杆均线 LRS（Gayed & Bilello） | PRE_REGISTER_batch4.md | backtest_batch4.py | r568–r573（6） | screen_summary_batch4.csv |
| 5 比特币 x 日新高（Quantpedia） | PRE_REGISTER_batch5.md | backtest_batch5.py | r574–r579（6） | screen_summary_batch5.csv |
| 抢救（t ≥ 2.5 且死在留出段） | PRE_REGISTER_rescue.md、PRE_REGISTER_rescue_btc.md | backtest_rescue.py、`backtest_batch5.py r574b ...` | r544b、r558b、r559b、r574b–r579b（9） | screen_summary_batch5_r574b_….csv |

全部 89 个的一张表：screen_summary_89.csv。每个版本的完整门结果在 results_<id>.json，月度/日度收益在 returns_<id>.csv。
catalog_meta.py + build_catalog_1112.py 是把结果写进 ideas/catalog.json 的脚本（来源、家族、亲戚、死因、抢救说明）。

## 数据（云端只能连 GitHub 和 PyPI）

- ETF 和 S&P 500 成分股价格、历史成分（point-in-time）：GitHub Johnbrick123/sp500-data（download_data.sh）。
- 无风险利率：Ken French 日度 RF 到 2021-11-30（GitHub 副本 fernando-duarte/ERP）+ 之后 FRED DTB3/252（GitHub 副本 eitank123/InverterModel）（make_rf.py）。
- VIX：FRED VIXCLS 的 GitHub 副本；失业率 UNRATE 同理（只第 1/2 批个别版本用到）。
- 比特币：GitHub ff137/bitstamp-btcusd-minute-data 的 Bitstamp 分钟线（历史 gz + 更新 csv，到 2026-12-15），make_btc.py 取每个 UTC 日 21:00 前最后一分钟作收盘。抽查：2017 年末 14111、2021 年末 45876、2024 年末 93415。make_btc.py 重跑结果与本轮实际使用的日线逐日一致。
- 失业率（6 国统一口径）、房屋开工 HOUST：FRED 的 GitHub 副本 eitank123/InverterModel（data/fred/，当天有更新）；用的是修订后数据，不是当时的实时数据。
- FOMC 例会决议日：fomc_dates.txt，原样取自本仓库 backtests/2026-12-04/backtest_r67.py（muse 核对过）。
- 比特币日内片段（第 6/7 批）：make_btc_intraday.py、make_btc_fomc.py，从同一份 Bitstamp 分钟线算。
- 没有注册或付费任何数据源。

## 引擎

- batch_engine.py：第 1 批（月末调仓、目标权重即持仓）。
- batch2_engine.py：第 2 批起；持仓在调仓之间随价格漂移，换手 = Σ|目标 − 漂移后权重|，腿级交易 = 权重变化 ≥ 1 个百分点；只做多，未投资部分按 RF 计息，策略侧扣 RF。
- 合成杠杆（LRS、TQQQ）：L×r − (L−1)×RF − 年费/252。
- 比特币按日历日交易，收益按 SPY 交易日区间复利汇总后再评估。

## 勘误 / 说明

- 第 7 批披露：生成 r588 事件收益表时脚本打印了平均事件收益（+0.06%），这是在写 PRE_REGISTER_batch7.md 之前看到的；规则按原文窗口定，没有改。
- r590 剔除股反弹：退出成分后的价格可能混入代码复用，结论只当参考。
- xs_engine.py、common_run.py 原样取自 2026-12-15-0445 那轮。

- 第 1 批预登记里说「抢救写进 PRE_REGISTER_batch2.md」；实际 batch2 这个文件名给了第 2 批新点子，抢救另写在 PRE_REGISTER_rescue*.md。
- r553 Stoken ACA：BestFolio 页面是「Dynamic Bond」版本，本轮用固定 IEF 作债券腿，属于简化版。
- 没做独立复核（没有候选，按规则不需要）。
