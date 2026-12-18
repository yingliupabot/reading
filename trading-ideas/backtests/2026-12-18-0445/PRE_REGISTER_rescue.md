```yaml
---
ids: [r676c-sp500-anomaly-driven-demand-first6d]
batch: rescue
date_frozen: 2026-12-18
gate_version: v2026-12-09
family: anomaly-crowding-demand
relatives: [r676-sp500-anomaly-driven-demand, r676b-sp500-anomaly-driven-demand-entries]
frequency: daily（月初持有 6 个交易日，日频评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: {daily: 0.8}
split_rule: int
alpha_t_win: 3.69
n_eff: 450
holdout_t_min: 1.0
holdout_sharpe_min: 0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
min_trades: 100
---
```

冻结时间：2026-12-18 太平洋时间 04:52，写在第一批 6 个版本的结果之后（claude，无人值守轮）。这是看了结果之后的救援，试验 +1，如实记。

## 为什么救、救什么
- r676（全窗口 t −0.95，毛版 t 0.53）、r676b（t −0.33，毛版 0.84）都 killed，死因是整月持有时信号太弱、成本又吃掉一块。原文摘要说 ADD 的需求压力集中在月初前六个交易日（隔夜和日内拆分的时点分析）。按这个机制救一次：只在每月前 6 个交易日持有，其余日子空仓。
- 只救 r676 主版（净头寸变化），不再给 r676b 加时点版。

## 规则
- 信号与 r676 完全相同（月末收盘算 ADD，最高 1/5 多、最低 1/5 空，等权）。
- 月末收盘建仓，持有到下月第 6 个交易日收盘平仓（含建仓后 6 个交易日的收益），之后到月末空仓。
- 成本：建仓、平仓各算一次全额换手（每腿 1，单边 5bps），借券 GC 0.5%/年只在持仓日计提。
- 评估：日频，80/20 切分；gate.py evaluate(n_eff=450)。

## 试验账本
- 本家族累计 3 个版本（r676、r676b、r676c）。

---

```yaml
---
ids: [r679c-sp500-low-nominal-price-long]
batch: rescue-2
date_frozen: 2026-12-18
gate_version: v2026-12-09
family: sp500-nominal-price
relatives: [r679-sp500-nominal-price, r679b-sp500-nominal-price-long]
frequency: monthly
split_ratio: {monthly: 0.7}
n_eff: 450
---
```

冻结时间：2026-12-18 太平洋时间 04:57，写在 r679/r679b 结果之后。**这是看了结果之后的反号版**，试验 +1，如实记；即使过门也要当事后选择看待，交接前必须独立复核并补 FF 回归。

## 为什么
- r679（高价多、低价空）全窗口 t −2.11、r679b（只做多高价）t −3.76，方向和 Birru & Wang (2016) 相反：在 S&P 500 里低价股反而跑赢。
- 反方向本身有独立文献：低价效应（Blume & Husic 1973 JF；Bhardwaj & Brooks 1992 JF），所以不是凭空反号；但选择时已看到结果，算事后。
- 只测只做多版（多空反号版只是 r679 取负再扣一次成本，净 t 明显低于 2，不另测）。

## 规则
- 月末未复权收盘价最低 1/5 等权做多，满仓，持有到下月末；其余同 r679b（成本单边 5bps、10bps 压力硬门、月度 70/30、gate.py evaluate(n_eff=450)）。
- 另报诊断（不进判定）：同期等权全成分组合（S&P 500 等权）对 SPY 的 alpha，用来看低价版超出「等权小盘倾斜」多少。
