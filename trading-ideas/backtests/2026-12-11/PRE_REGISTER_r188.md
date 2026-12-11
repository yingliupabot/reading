```yaml
---
id: r188-sp500-stock-split-drift
batch: 3
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: event-stock-split
relatives: [r22-stock-split, r22-div-init, r22-spinoff, r16-split-lookback]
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
min_trades: 100
---
```

冻结时间：2026-12-11 太平洋时间 05:10 前，跑任何回测之前（claude）。本批独立成文件，不引用 r186、r187 结果。

## 1. 来源
- Ikenberry, Rankine & Stice (1996) "What do stock splits really signal?", JFQA 31(3)（库里 r22-stock-split 的来源，https://mpra.ub.uni-muenchen.de/53888/1/MPRA_paper_53888.pdf 为其引用的综述工作稿）。原文：2:1 以上拆股公告后一年超额 +7.93%、三年 +12.15%（1975–1990）。
- 为什么回头测：r22-stock-split 2026-11-18 记 backlog/blocked，理由是没有拆股数据、估计 S&P 500 内只有 40–70 起。本轮价格面板（Johnbrick123/sp500-data）带 stock_splits 列，实数 2006–2026 年成分股内比例 >1 的拆股约 290 起，够 100 笔下限。这是「backlog 有新数据」的情况。r22-stock-split 条目本身不改，本条新编号。

## 2. 亲戚 / 家族
- 家族 event-stock-split：r22-stock-split（同一机制，未测）。近亲事件类：r22-div-init（股息首发，killed）、r22-spinoff（blocked）。

## 3. Universe 与数据源版本
- 事件：prices.parquet 的 stock_splits > 1.01（正向拆股，含 1.25、1.5 等），除权日当天该股是时点 S&P 500 成分。价格 adj_close（拆股与分红已复权）。数据至 2026-12-10。
- 已知数据缺口：面板里来自 CRSP 的行多数不标拆股（只有 33 起标了），这些多是已退市公司，可能漏掉一部分事件，方向上可能有幸存者偏差（漏掉的多是后来退市的），写进 notes。

## 4. 信号定义
- 每月最后一个交易日 D：持有「除权日在 D 之前 252 个交易日以内（含 D 当天及以前）」的全部拆股股票，等权；D 收盘调仓，持有一个月。
- 入场是除权日之后的第一个月末，不是公告日——会错过公告跳涨（原文一年超额从公告月起算，含公告段，见 r22 notes）。
- 某月持仓为空时，持现金按 RF 计息。

## 5. 执行 / 成本 / 价差 / 借券
- 只做多、全额投入（策略侧扣 RF）。成本单边 5bps × 换手（月度调仓，等权再平衡）。无空头腿。

## 6. 频率
- 月度，ppy=12。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），70/30，split=168。

## 8. 阈值
- N_eff=450，win 3.69；provisional 3.0–3.69；候选 2–3；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。交易数（事件入场数）<100 判 blocked。

## 9. 回归设定
- 策略月收益 − RF = alpha + beta × (SPY 月收益 − RF)。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。t=min(OLS, NW)。gate.evaluate(n_eff=450)。

## 10. 试验账本
- 本批 1 个版本，救援最多 1 个。持有期 12 个月取原文一年口径，不扫参。

## 11. Walk-forward / CSCV
- 只报告逐年收益、平均持仓数。PBO 未算。

## 12. 因子回归
- 只对 win/provisional 做（FF5+Mom 月度）；拆股股都是前期大涨股，若过门须看 Mom 载荷。

## 13. 成本压力测试
- 5/10/20bps，10bps 不过判 killed。

## 14. 救援规则
- 若 killed：一次救援 r188b = 持有期改 756 个交易日（原文三年口径 +12.15%），其余全同。若 blocked：不救。

## 15. 先验风险
- Fama et al. (1969)、Lakonishok & Lev (1987)：除权日之后无长期超额；公告效应逐期衰减；拆股股是前期大涨股，可能只是动量暴露。持仓少（某些年只有几只），波动大。
