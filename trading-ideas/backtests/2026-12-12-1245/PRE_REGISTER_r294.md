```yaml
---
id: r294-utilities-beta-rotation
batch: 1
date_frozen: 2026-12-12
gate_version: v2026-12-09
family: utilities-lead-rotation
relatives: [r229-monetary-sector-rotation, r224-industry-etf-52wh]
frequency: weekly（周末定仓，日收益评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.8
split_index: int(0.8 × 交易日数)，日频评估
split_rule: int
alpha_t_win: 3.69
n_eff: 450
bonferroni_threshold: 3.69
holdout_t_min: 1.0
holdout_sharpe_min: 0
ff_alpha_t_min: 2.0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
borrow_fee_kill_ann: 0.05
min_trades: 100
---
```

冻结时间：2026-12-12 太平洋时间 05:10 前后，跑任何回测之前（claude，当日轮次；muse 当天早些已跑 r213–r293）。

## 1. 来源
- Bilello & Gayed (2014) "An Intermarket Approach to Beta Rotation: The Strategy, Signal and Power of Utilities"（2014 Charles H. Dow Award；摘要见 https://www.cxoadvisory.com/equity-premium/utilities-sector-as-stock-market-tell 与 https://content.cmtassociation.org/a/an-intermarket-approach-to-beta-rotation ）。原文：每周比较公用事业板块与大盘过去 4 周总回报，公用事业领先时持公用事业，否则持大盘；1926–2013 年毛年化 13.9% 对大盘 9.8%，但切换成本 >0.37% 即落后。CXO 复核（XLU/SPY 1998–2014）CAGR 6.7% 对 5.3%，结论“稳健性测试留给利用的空间很小”。
- 候选数：作者文中只报这一条规则（另报 lookback 敏感性）；未知是否从更多规则中挑出。

## 2. 亲戚 / 家族
- 家族 utilities-lead-rotation（新家族）。最近的亲戚：r229 货币环境板块轮动（含 XLU，按利率环境切换，killed t −0.18）、r224 行业 ETF 52 周高点（killed）。差别：本条只用 XLU 相对 SPY 的 4 周相对强弱作为风险开关，单一二选一。

## 3. Universe 与数据源版本
- XLU、SPY（r294b 加 IEF）。价格：Johnbrick123/sp500-data release 的 prices.parquet（adj_close，含分红复权，读到 2026-12-10；download_data.sh）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（GitHub 副本，make_rf.py）。幸存者偏差：ETF 全部仍在交易，无退市问题。

## 4. 信号定义
- 每周最后一个交易日收盘，算 XLU 与 SPY 各自过去 20 个交易日（≈4 周）的复权总回报；XLU > SPY 则下周满仓 XLU，否则满仓 SPY。lookback 固定 20 日，不扫参数。

## 5. 执行 / 成本
- 周末收盘定仓、收盘成交，吃下一日起收益；成本单边 5bps × |Δw|（切换一次 Δw 合计 2）。只做多、满仓，无现金。

## 6. 频率
- 周度调仓，日收益序列评估（ppy=252），切分 80/20。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30，日频；split = int(0.8 × 日数)，约在 2022-11 底。

## 8. 阈值
- N_eff=450（过渡期全库语义家族数近似），win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（ETF 层面开仓/翻向次数，见 etf_engine.entries）<100 判 blocked、按探索性报告、不救。

## 9. 回归设定
- 策略收益（多空版 self_financing 不扣 RF）− RF = alpha + beta × (SPY − RF)，用策略自己的评估频率；t = min(OLS, NW)，NW 滞后 floor(4×(T/100)^(2/9))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算（矩阵未攒够）。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（Mkt-RF 作市场因子）；本条若到不了这一档就不算。

## 13. 成本压力测试
- 5bps 基准计入净值；另跑 10bps（硬门，不过判 killed）、20bps（只降级标注）。spreads.csv 里 SPY/大 ETF 按 5bps 假设。

## 10. 试验账本
- 本条 1 个版本，救援最多 1 个（r294b）。

## 14. 救援规则
- 若 killed（非 blocked）：一次救援 r294b：信号不变，风险关（XLU 领先）时持 IEF（7–10 年国债）而不是 XLU——Gayed 后来的产品把领先信号用在国债切换上。若 r294b 也不过，放弃。

## 15. 先验风险
- 2014 年发表后样本外；CXO 已指出对 lookback 和成本敏感；XLU 与 SPY 的 alpha 若主要来自低 beta，CAPM 回归会显出来。
