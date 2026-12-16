---
id: batch3-rescue-macro
batch: 3
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: null
relatives: [r595]
frequency: daily/monthly
window_start: 2006-01-01
window_end: 2026-11-30
split_ratio: 0.8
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
# Batch3 抢救 + FRED 宏观符号规则
## 来源/亲戚
- r595b 抢救：r595 通道 t1.61 死留出段（alpha-3.42%/年），机制低beta防御、牛市留出段拖累；抢救=50% SPY常持核心+50%通道袖（每槽1/6），其余同r595。trials家族2。
- r597 初请失业金趋势：ICSA 4周均值26周变化<=0持SPY否则现金，月末检查。劳动力领先指标经典规则（符号规则无阈值拟合）。亲戚 r23-sahm（失业率水平）、r347（失业率趋势门）。
- r598 建筑许可同比：PERMIT同比>0持SPY否则SHY，月末检查（数据滞后1月）。亲戚 r591 HOUST房屋开工（claude已测killed，许可领先开工）。
- r599 消费者信心逆向：UMCSENT同比<0（信心恶化）持SPY、同比>=0持SHY，月末检查滞后1月。亲戚无直接（情绪类 r74 F&G crypto）。
FRED数据2026-12-16 fredgraph拉取（ICSA周度至2026-12-05，PERMIT/UMCSENT月度至2026-10）。
## 信号写死
月频三条：信号月m用m-1及更早数据（发布滞后），月末定仓持下月；窗口2006-02→2026-11月收益，70/30。ICSA用月末前最新4周均值与26周前4周均值比较。切换<100则blocked探索性（月检240次、腿次按变化计）。
r595b日频80/20同r595窗口。
## 成本/现金/阈值
5bps基准10bps硬门20bps报告；现金=max(0,1-多头敞口)计RF；t门3.69/3.0/2.0，留出三项，FF5+Mom，n_eff=450。DSR/SPA/PBO未算。
