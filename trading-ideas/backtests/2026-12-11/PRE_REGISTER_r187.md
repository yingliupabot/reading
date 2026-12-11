```yaml
---
id: r187-sp500-connected-peer-momentum
batch: 2
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: xs-peer-momentum-sp500
relatives: [r184-sp500-peer-relative-reversal, r184b-sp500-peer-relative-reversal-long, r13-industry-momentum, r138-indretbig, r155-mom12m]
frequency: monthly
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 * 月数)（240 -> 168，留出段 2020-12 起）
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

冻结时间：2026-12-11 太平洋时间 05:00 前，跑任何回测之前（claude）。本批独立成文件，不引用 r186 结果。

## 1. 来源
- Ali & Hirshleifer (2020) "Shared analyst coverage: Unifying momentum spillover effects", Journal of Financial Economics 136(3): 649–675（https://www.nber.org/papers/w25201 ）。原文：被同一批分析师覆盖的「关联公司」上月收益能预测本公司下月收益（关联公司动量 CF，月度多空约 1%+/月，t 很高），并统一解释行业、供应链、技术、地理等各种动量外溢。
- 本库没有分析师覆盖数据，用「过去一年日收益相关最高的 20 只同成分股」代替关联公司（与 r184 同一同业定义）。这是对原文的偏离：相关同业更接近行业/风格同伴，原文说分析师关联比行业关联更强。

## 2. 亲戚 / 家族
- 新家族 xs-peer-momentum-sp500（库里首次测「同业上月收益」本身）。最近亲是 r184（同一同业定义，信号是自身收益减同业收益，做反转；killed，方向反了：自身相对同业的一月收益偏延续）。本条信号只用同业收益、不用自身收益，是原文的关联动量，不是 r184 的反向。r13 行业 ETF 动量、r138 IndRetBig（行业大公司收益领先，OSAP 筛选 provisional）是行业层面的同类机制。
- 披露：本条是在看过 r184 结果之后选的。r184 的结果不直接说明同业收益本身的方向（r184 信号是两者之差），但选题不是完全盲的，试验账本把本条与 r184 记在相邻家族。

## 3. Universe 与数据源版本
- 每个形成日当时的 S&P 500 成分（时点成分），形成日前 273 个交易日收盘价齐全。价格 Johnbrick123/sp500-data prices.parquet（至 2026-12-10）。退市/价格中断后收益记 0。

## 4. 信号定义
- D = 每月最后一个交易日，F = D−1（跳一天）。
- 同业：在当月合格股票内，用 F−272…F−21 的 252 个日收益算两两相关，每只股票取相关最高的 20 只（不含自己）。
- 同业收益 PR_i = 20 只同业 adj_close[F]/adj_close[F−21] − 1 的等权平均。
- PR 最高 10%（int 向下取整）等权做多、最低 10% 等权做空；D 收盘建仓持有一个月，月内不再平衡。

## 5. 执行 / 成本 / 价差 / 借券
- 收盘定仓收盘成交，成本单边 5bps × 名义换手；空头借券费 GC 0.5%/年逐日计提（假设值）；零成本多空 self_financing=True。

## 6. 频率
- 月度，ppy=12。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），70/30，split=168。

## 8. 阈值
- N_eff=450，win 3.69；provisional 3.0–3.69；候选 2–3；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。

## 9. 回归设定
- 策略月收益 = alpha + beta × (SPY 月收益 − RF)，self_financing。RF 同 r186。t=min(OLS, NW)。gate.evaluate(n_eff=450)。

## 10. 试验账本
- 本批 1 个版本，救援最多 1 个。

## 11. Walk-forward / CSCV
- 只报告逐年收益。PBO 未算。

## 12. 因子回归
- 只对 win/provisional 做（FF5+Mom 月度）。

## 13. 成本压力测试
- 5/10/20bps，10bps 不过判 killed。

## 14. 救援规则
- 若 killed：一次救援 r187b = 只做多 PR 最高 10%（全额投入，策略侧扣 RF），其余全同。若 blocked：不救。

## 15. 先验风险
- 相关同业高度重合（同一行业的股票互为同业），PR 十分位接近于「上月最强/最弱行业」，即行业一月动量，大盘股里历来弱；同业动量在 2000 年后文献里也有衰减。多空两腿行业集中，熊市里可能大幅波动。
