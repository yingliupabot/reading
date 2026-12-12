```yaml
---
id: r301-asset-class-ma-distance-rotation
batch: 8
date_frozen: 2026-12-12
gate_version: v2026-12-09
family: gtaa-trend
relatives: [r7-gtaa-absolute-momentum, r116-risk-parity-trend-8, r84-sp500-moving-average-distance]
frequency: weekly（周五定信号、下一交易日收盘成交；日收益评估）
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

冻结时间：2026-12-12 太平洋时间 06:00 前后，跑这条回测之前（claude，当日第三批；前两批 r294–r300 结果已出，本条不同家族来源，规则照搬来源，不参考前两批）。

## 1. 来源
- 社区/个人研究页 phuazz "Breadth-Thrust ETF research"（https://phuazz.github.io/breadth-thrust-etf/ ，GitHub Pages，2026）的 Strategy B：12 只资产类 ETF（股票、地产、商品、国债）按“收盘价高于 200 日均线的幅度”排序，去掉信号为负的，持前 7，按信号占比加权，空位用 SHY 补；周五收盘排序、周一收盘成交，每周调仓。原页回测 2018 年起约 7.5 年，组合 Sharpe 约 1.1（四个 sleeve 混合，未单独报 B）。
- 候选数：原页 4 个 sleeve + 2 个叠加，本条只测 B（唯一用本库数据能照搬的）。

## 2. 亲戚 / 家族
- 家族 gtaa-trend。亲戚：r7 GTAA 绝对动量（10 月均线、5 资产、月度，fail）、r116 风险平价+200 日趋势（fail）、r84 个股均线距离（fail）。差别：本条按距离排序取前 7、按信号加权、周度调仓。

## 3. Universe 与数据源版本
- 原页没列出 12 只的代码，本条事先定为：SPY、QQQ、IWM、EFA、EEM、VNQ、GLD、SLV、TLT、IEF、TIP、LQD；现金地板 SHY。SLV 2006-04 起，200 日均线未就绪前不参与排序。价格：Johnbrick123/sp500-data release 的 prices.parquet（adj_close，读到 2026-12-10）；RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。ETF 全部仍在交易，无退市问题。

## 4. 信号定义
- 每周最后一个交易日收盘：信号 s = 收盘价 / 200 日简单均线 − 1。去掉 s ≤ 0 的，按 s 从大到小取最多 7 只，记数量 k。持仓权重 = (k/7) × s_i / Σs；剩余 (7−k)/7 放 SHY。下一个交易日收盘按此目标调仓。

## 5. 执行 / 成本
- 下一交易日收盘成交；成本单边 5bps × |Δw|；只做多，满仓（含 SHY）。

## 6. 频率
- 周度调仓，日收益评估（ppy=252），80/20。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30；split=int(0.8×日数)。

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
- 1 个版本，救援最多 1 个（r301b）。

## 14. 救援规则
- 若 killed：一次救援 r301b：持有的 k 只等权（每只 1/7），其余规则不变。

## 15. 先验风险
- 与本库已死的 GTAA 趋势类高度相似；对 SPY 的 alpha 回归会把股票部分算成 beta，2009 年后债券/商品拖累。
