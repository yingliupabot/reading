```yaml
---
id: r181-sp500-residual-momentum
batch: 2
date_frozen: 2026-12-10
gate_version: v2026-12-09
family: xs-momentum-sp500
relatives: [r2-residual-momentum, r85-sp500-trend-factor, r102-sp500-frog-in-the-pan, r98-sp500-intermediate-momentum, r123-sp500-pretom-momentum-window, r24-hqm-top50]
frequency: monthly
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 * 月数)（240 个月 -> 168，留出段从 2020-12 起；代码算出后写进 results）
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

冻结时间：2026-12-10 太平洋时间 05:20 前，跑任何回测之前（claude，2026-12-10 每日挖掘）。本批独立成文件，不引用 r180 的结果。

## 1. 来源
- Blitz, Huij & Martens (2011) "Residual Momentum"，Journal of Empirical Finance 18(3)；同类 Gutierrez & Prinsky (2007)。原文：美股，每月按过去 36 个月对 FF3 回归的残差，取 t−12…t−2 残差之和除以同期残差标准差排序，十分位多空，残差动量 Sharpe 约为总收益动量的两倍、崩盘小、因子暴露低。
- 来源里从多少候选里挑：原文主规格就是这一个（12−1、36 个月回归窗口），本条照主规格，只把 FF3 换成 CAPM（见 §9 偏差）。

## 2. 亲戚 / 家族
- 家族 xs-momentum-sp500。已试且全 killed：r85/r85b 趋势因子、r102 frog-in-the-pan、r98 中期动量、r123/r123b 月中窗口、r24-hqm 等。
- 同来源亲戚：r2-residual-momentum（2026 年早期，用 Ken French 25 个规模×账面市值组合做的「残差动量」简化版，killed；死因是组合粒度上特质残差太小、信号湮灭）。本条是个股层面的原版做法，正是 r2 的死因诊断里说缺的那一层；两条的数据、宇宙、残差模型都不同。

## 3. Universe 与数据源版本
- 每个形成日当时的 S&P 500 成分（membership_intervals.parquet，时点成分，含后来剔除的股票），且形成日前 36 个完整月都有月末价格。
- 价格：Johnbrick123/sp500-data release 的 prices.parquet（adj_close，至 2026-12-09），2026-12-10 下载。持有期内价格中断的股票中断后收益记 0。

## 4. 信号定义
- D = 每月最后一个交易日。形成日 F = D−1（跳一天）。月度收益用各月最后一个交易日的收盘价计算；形成日所在月的「月末」取 F（所以最近一个月的收益到 F 为止）。
- 对每只股票取最近 36 个月的月收益 r_i 和 SPY 月收益 r_m（都减同月 RF），OLS 回归 r_i − rf = a + b(r_m − rf) + e，得 36 个残差 e（含截距的残差）。
- 分数 = Σ e_{t−12…t−2} / std(e_{t−12…t−2})（11 个月，跳过最近一个月 t−1；std 用 ddof=1）。
- 分数最高 10%（int 向下取整）等权做多、最低 10% 等权做空；D 收盘建仓，持有一个月，月内不再平衡。
- 不 winsorise；等权（无市值数据）。

## 5. 执行 / 成本 / 价差 / 借券假设
- 收盘定仓、收盘成交。成本单边 5bps × 名义换手（两腿各自 Σ|新权重 − 漂移后旧权重|）。
- 空头腿借券费：GC 下限 0.5%/年，逐日按空头名义计提；历史费率无免费来源，记「假设值」。
- 零成本多空：self_financing=True（策略一侧不扣 RF）。

## 6. 频率
- 月度调仓；日收益聚合成月度收益进 gate（ppy=12）。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月）；月度 70/30，split = int(0.7 × 240) = 168，留出段 2020-12→2026-11。

## 8. 阈值
- N_eff=450，win 门槛 3.69；3.0≤t<3.69 provisional；2≤t<3 候选；t<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。

## 9. 回归设定
- 门：策略月收益 = alpha + beta × (SPY 月收益 − RF)（self_financing，策略侧不扣 RF）。RF 同 r180（Ken French 到 2021-11-30 + FRED DTB3/252）。t = min(OLS, NW)。调 gate.evaluate(n_eff=450)。
- 偏差：原文残差用 FF3，本条用 CAPM（SPY），因为云端拿到的 FF 因子副本只到 2021-11，无法覆盖 2022 年以后的形成期。

## 10. 试验账本
- 本批 1 个版本（r181）。救援最多 1 个（见 §14）。

## 11. Walk-forward / CSCV
- 只报告：按年给净收益。PBO 未算。

## 12. 因子回归
- 若 tier 为 win/provisional，再找 FF5+Mom 因子副本做 FF 回归；否则写「未算」。

## 13. 成本压力测试
- 5/10/20bps 三档重跑，10bps 下不过判 killed。

## 14. 救援规则
- 若 killed：一次救援 r181b = 只做多分数最高 10%（全额投入，策略侧扣 RF），其余全同。理由：库内 S&P 500 动量多空的空头腿常在反弹期崩（2009），只做多可看多头腿本身有无 alpha。
- 若 blocked：不救。

## 15. 先验风险
- 大盘股、2006 年后动量很弱（库内同家族全 killed）；残差动量的优势主要是降低崩盘和因子暴露，CAPM alpha 未必显著。
- 年换手约（两腿）2×2×12×(部分换手) ≈ 20–30 倍，5bps 下年拖累约 1–1.5%/年。
- 局限：CAPM 代替 FF3；等权代替市值加权；退市收益记 0；借券费只用 GC 下限。
