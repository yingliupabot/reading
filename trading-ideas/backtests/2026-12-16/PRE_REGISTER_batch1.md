---
id: batch1-backlog-unlock
batch: 1
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: null
relatives: [r368-elm-eey-valuation, r437-fed-net-liquidity-spy]
frequency: monthly/daily
window_start: 2006-01-01
window_end: 2026-11-30
split_ratio: 0.7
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
# Batch1 backlog 解锁（FRED 恢复）
## 1. 来源
- r368 Elm EEY: https://elmwealth.com/earnings-yield-dynamic-allocation/ claim 已在 catalog 写死；亲戚 r15-fed-model、r369。
- r437 净流动性: https://www.tradecalculate.com/blog/beyond-interest-rates-how-net-liquidity claim 已写死；亲戚 r4-tga、r4-nfci。
来源候选数未知（单条规则）。同家族各试 1 版。
## 2. Universe/数据
SPY/TIP（Yahoo Adj Close，2026-12-16 拉）；CAPE=Shiller PE10（本地 shiller_cape.csv，至 2026-12）；DFII10/WALCL/WTREGEN/RRPONTSYD=FRED fredgraph 2026-12-16 拉（DFII10 2006-01-03→2026-12-14，WALCL/WTREGEN 周度→2026-12-09，RRP 日度→2026-12-15）。幸存者偏差：ETF 无。
## 3. 信号（写死）
- r368 月频：月末用上月 CAPE（滞后1月防前视）与当月末 DFII10，wSPY=clip((1/CAPE-DFII10/100)/(2*0.182),0,1)，余 TIP。窗口首个可交易月 2006-02 起（信号 2006-01 月末），至 2026-11 月收益。连续权重每月调，腿次=权重变化的腿数。
- r437 日频：净流动性=WALCL-WTREGEN-RRPONTSYD*1000（百万美元；WALCL/WTREGEN 周三值滞后7日可用，RRP 当日值滞后1日），日度前填；30日均线>90日均线且30日均线较5日前上行 => SPY 100%，否则 CASH。信号收盘定、次日收益。窗口 2006-01 起（RRP 2007-04 前缺失按0并注明——注：2006段 RRP 近0，近似）。切换<100 则 blocked 探索性。
## 4. 执行/成本/现金
单边5bps基准、10bps硬门、20bps报告；无空头；现金腿=max(0,1-多头敞口)计RF（cash_convention=1-long_exposure）；价差 SPY/TIP 5bps（spreads.csv 口径）。
## 5. 频率/窗口/分割
r368 monthly 70/30 int()；r437 daily 80/20 int()。窗口含2008/2020/2022熊市。
## 6. 阈值/回归/试验账本
t≥3.69 win，3.0-3.69 provisional，2-3 candidate，<2 killed；留出 alpha>0,t≥1,Sharpe>0；10bps不过 killed。回归策略超额=alpha+beta*SPY超额，RF=Ken French，NW滞后 floor(4*(T/100)^(2/9))，t取OLS/NW小者。FF5+Mom二次验证。DSR/SPA/PBO未算（报告项）。本批每条1版。
## 7. Walk-forward
80/20（日）/70/30（月）为一折；其余折未算，报告注明。
