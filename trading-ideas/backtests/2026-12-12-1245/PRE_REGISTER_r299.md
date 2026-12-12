```yaml
---
id: r299-sp500-short-term-momentum
batch: 6
date_frozen: 2026-12-12
gate_version: v2026-12-09
family: short-term-momentum-turnover
relatives: [r184-sp500-peer-relative-reversal, r78-sp500-high-volume-premium, r171-std_turn]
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

冻结时间：2026-12-12 太平洋时间 05:40 前后，跑这两条的回测之前（claude，当日轮次第二批；第一批 r294–r298 的结果已出，但这两条与第一批不同家族、规则不参考第一批结果）。

## 1. 来源
- Medhat & Schmeling (2022) "Short-term Momentum", Review of Financial Studies 35(3): 1480–1526（https://doi.org/10.1093/rfs/hhab055 ）。原文：上月收益的短期反转只在低换手股票里成立；在换手最高的股票里，上月赢家继续跑赢输家（“短期动量”），十分位双重排序的多空月均约 1.4%。
- 候选数：原文主报 10×10 独立双重排序，本条按样本规模改为 5×5。

## 2. 亲戚 / 家族
- 家族 short-term-momentum-turnover（新家族）。亲戚：r184 同业相对反转（同业相对 1 月收益做反转，结果方向相反 t −3.06，即 S&P 500 里相对赢家继续涨）、r78 高成交量溢价（GKM 2001，killed）、r171 换手率波动（OSAP，killed）。差别：本条按原文用“上月收益 × 上月换手”双重排序，只在高换手组里做动量。注意 r184 的反向结果是在本条之前已知的，本条方向按原文写死（做多高换手赢家），不是看了 r184 才翻的。

## 3. Universe 与数据源版本
- 每个调仓日的时点 S&P 500 成分股（剔除 SPY），要求过去 273 个交易日价格与成交量无缺失。价格与成交量：Johnbrick123/sp500-data release 的 prices.parquet（adj_close、volume，读到 2026-12-10）；成分：同一 release 的 membership_intervals.parquet（时点 S&P 500 成分，含已退出的成分股，无幸存者偏差；退市/价格中断后收益记 0，与本库 xs_engine 同口径）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。

## 4. 信号定义
- 每月最后一个交易日 D，信号日 F = D−1（与本库 r184/r187 同口径）。收益 R = F−21→F 的 21 日复权收益。换手代理：本库没有流通股本，用“异常成交量” AV = F−20…F 的日成交量之和 ÷（F−272…F−21 共 252 日的日均成交量 × 21）。这是对原文“成交量/流通股本”的偏离，事先写明。
- 独立双重排序：AV 五分位、R 五分位。做多 AV 最高五分位 ∩ R 最高五分位，做空 AV 最高五分位 ∩ R 最低五分位；等权，持有一个月（期内买入持有漂移）。任一腿少于 5 只当月空仓。

## 5. 执行 / 成本
- D 收盘建仓，持有到下月末；成本单边 5bps × 换手；零成本多空（self_financing），空头借券费 GC 0.5%/年（S&P 500 成分，一般可借）。r299b 只做多、全额投入。

## 6. 频率
- 月度，ppy=12，70/30。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=168（留出段 2020-12 起）。

## 8. 阈值
- N_eff=450（过渡期全库语义家族数近似），win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（个股新进入腿的次数，xs_engine.entries）<100 判 blocked、按探索性报告、不救。

## 9. 回归设定
- 策略收益（多空版 self_financing 不扣 RF）− RF = alpha + beta × (SPY − RF)，用策略自己的评估频率；t = min(OLS, NW)，NW 滞后 floor(4×(T/100)^(2/9))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算（矩阵未攒够）。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（Mkt-RF 作市场因子）；本条若到不了这一档就不算。

## 13. 成本压力测试
- 5bps 基准计入净值；另跑 10bps（硬门，不过判 killed）、20bps（只降级标注）。spreads.csv 里 SPY/大 ETF 按 5bps 假设。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r299b）。

## 14. 救援规则
- 若 killed：一次救援 r299b：只做多高换手赢家腿（AV 最高五分位 ∩ R 最高五分位）。

## 15. 先验风险
- 原文效应在小盘股更强；S&P 500 大盘股截面窄；成交量代理不等于换手率；双重排序后每腿约 20 只，集中度高。
