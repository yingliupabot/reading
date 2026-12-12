```yaml
---
id: r298-tsmom-boundaries-spy
batch: 5
date_frozen: 2026-12-12
gate_version: v2026-12-09
family: ts-spy-trend
relatives: [r234-momentum-turning-points-spy, r23-yield-curve-inversion, p5-tsmom-etf]
frequency: monthly
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 × 月数)（240 → 168）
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
- Suominen & Hjalmarsson (2026) "Boundaries of Time Series Momentum"（SSRN 6867878；Quantpedia 2026-08-28 摘要 https://quantpedia.com/boundaries-of-time-series-momentum/ ）。原文：CAPE、股息率、期限利差处于 10/20 年历史极端附近（“边界”）时，12 个月动量失效，大幅的 12 个月收益反过来预测反转；不在边界时动量有效。原文只报预测回归 R²，没给交易规则——本条的交易化是 claude 写的近似。
- 候选数：作者用 CAPE、股息率、期限利差三种估值量。

## 2. 亲戚 / 家族
- 家族 ts-spy-trend。亲戚：r234（SPY 动量拐点，blocked）、r23-yield-curve-inversion（曲线倒挂开关）、p5-tsmom-etf。差别：本条在 12 个月动量上叠加估值“边界”过滤。

## 3. Universe 与数据源版本
- SPY 持仓；估值数据：Shiller 月度数据（GitHub datasets/s-and-p-500 data.csv，含 PE10=CAPE 与 Long Interest Rate，下载 2026-12-12，末行 2026-12）；短端利率用 FRED DTB3（月均）。期限利差 = Shiller 长期利率 − DTB3 月均。价格：Johnbrick123/sp500-data release 的 prices.parquet（adj_close，含分红复权，读到 2026-12-10；download_data.sh）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（GitHub 副本，make_rf.py）。幸存者偏差：ETF 全部仍在交易，无退市问题。

## 4. 信号定义
- 每个月末 t：动量 = SPY 过去 12 个月总回报（复权）。边界 = 用 t 月及以前 240 个月的数据，CAPE 的分位数 ≥ 0.9 或 ≤ 0.1，或期限利差分位数 ≥ 0.9 或 ≤ 0.1（分位数 = 当月值在过去 240 个月里的经验分位）。估值数据用 t−1 月的值（Shiller 当月值是月均价，避免前视）。
- 仓位：不在边界：动量 > 0 持 SPY，否则现金（RF）。在边界：动量 > 0 且 12 个月收益 > 15%（“大幅”）时持现金（预期反转），动量 > 0 且 ≤15% 持 SPY；动量 ≤ 0 时，在边界且 12 个月收益 < −15% 持 SPY（预期反弹），否则现金。15% 阈值事先写死，未看本样本。

## 5. 执行 / 成本
- 月末收盘定仓；成本单边 5bps × |Δw|；只做多，现金按 RF 计息。

## 6. 频率
- 月度，ppy=12，70/30。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月）；split=168。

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
- 1 个版本，不设救援（预计开关次数不足 100，按规则判 blocked、只出探索性数字）。

## 14. 救援规则
- 不设：单资产月度开关几乎必然 <100 笔，blocked 不救。

## 15. 先验风险
- 2006 年后 CAPE 长期处在历史高位，边界条件在样本内大部分时间都成立；交易化规则是近似，不是原文规则。
