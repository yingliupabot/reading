---
id: r696-r700 batch1
batch: 1
date_frozen: 2026-12-20
gate_version: v2026-12-09
family: qs-spy-dip-union
relatives: [r649, r625, r196-quant100-033-ibs-spy, r238, r20, r461, r197, sweep-rsi2-connors, r431, r650]
frequency: daily
window_start: 2006-01-01
window_end: 2026-12-18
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

# PRE_REGISTER batch1 — QS 五策略合集拆测 + EmpiricaLab 并集（2026-12-20 全猎场第十七轮）

## 1. 来源
- BD-1..BD-4：Quantified Strategies 五策略合集 https://quantifiedstrategies.substack.com/p/five-algorithmic-trading-strategies （2026-02-19）。来源共展示 5 条入场信号 + 1 个并集组合；本批测其中 3 条单信号（DeMarker/突破IBS/周一两连跌）+ 并集，另 2 条成分（Snapback 型、五日低）与已测 r238/r649 收敛不单独重测、只作并集成分。trials 记 6（5+1）。
- BD-5：EmpiricaLab https://empiricalab.substack.com/p/four-dip-rules-one-account 四抄底规则并集。成分全测过 killed（sweep-rsi2-connors、r196、r431、r20），并集未测。trials 记 5（4 成分+并集）。
- A 档来源（QS 测过 11 命中 3；EmpiricaLab 测过 2 命中 1），按来源评分深翻。

## 2. 亲戚
r649 五日低买昨日高卖 killed t1.52；r625 lower-high/low killed；r196 IBS killed；r238/r280 Snapback killed；r20 Turnaround Tuesday killed；r461 three_down_days killed；r197 三信号并集 killed t1.62；r650 QS QQQ 抄底 killed。差在入场信号（DeMarker 库内无条目、突破日弱收盘、周一两连跌）与并集组合本身。

## 3. Universe 与数据
SPY 日 OHLC，Yahoo adjclose 口径（OHLC 同比例复权近似：用 Adj Close/Close 因子调整 OHLC）。2005-01 起拉取作指标暖机，评估窗 2006-01-01→2026-12-18（最后完整交易日以数据末行为准）。幸存者偏差：单标的 SPY，无。

## 4. 信号（收盘定仓，次日生效；全仓 SPY 或现金，现金计 RF）
- r696 BD-1 DeMarker(5)<10 买入；首个收盘>昨日高点日卖出。DeMax=max(H-H_prev,0)，DeMin=max(L_prev-L,0)，DeMarker=100*SMA5(DeMax)/(SMA5(DeMax)+SMA5(DeMin))。
- r697 BD-2 当日高 > 此前 10 日最高高（不含当日）且 IBS=(C-L)/(H-L)<0.15 买入；出场同上。
- r698 BD-3 周一收盘买入，条件周五、周一两日收盘均低于前日；出场同上。
- r699 BD-4 五信号并集：(1) C < 10 日最高高 − 1×25 日平均日区间 且 IBS<0.3（原文未写倍数，按字面 1 倍，歧义记缺陷）；(2) r698 信号；(3) C < 此前 5 日最低低 且 IBS<0.25；(4) r696 信号；(5) r697 信号。任一触发买入，已持仓忽略新信号；统一出场收盘>昨日高点。
- r700 BD-5 四规则独立状态取或：(1) RSI2<10 且 C>SMA200 买、C>SMA5 卖；(2) IBS<0.2 买、>0.8 卖；(3) RSI5<30 且连跌三日且三日前 RSI5<60 且 C>SMA200 买、RSI5>50 卖；(4) 周一收盘<周五收盘买、周二收盘卖。RSI 用 Wilder 平滑。
- 单仓不重叠；入场日收盘成交，不吃入场日收益。

## 5. 执行/成本/现金
单边 5bps 基准、10bps 硬门、20bps 标注，成本按换仓 |Δw| 计。无空头腿。现金腿 CASH=max(0,1−多头权重)=空仓时 1，按 Ken French 日 RF 计息；cash_convention 记入 results。SPY 价差假设 5bps（spreads.csv 口径）。

## 6. 频率与窗口
日频，2006→2026 约 21 年含 2008/2020/2022 熊市，80/20 切分 int() 取整。交易数=腿次（进+出），<100 判 blocked 探索性。

## 7. 判定
gate.py evaluate(n_eff=450)，win t≥3.69，暂定 3.0–3.69，候选 2–3，killed <2 或留出段三项任一不过或 10bps 档 killed。标签四条件。FF6 二次验证。抢救：每条 killed 至多 1 次针对死因的预注册外抢救（另写 PRE_REGISTER_rescue），或写明放弃理由。
