```yaml
---
ids: [r878-sp500-realized-semibeta-mix, r878b-sp500-realized-semibeta-mix-63d, r878c-sp500-realized-semibeta-mix-63d-weekly]
batch: 1
date_frozen: 2026-12-23
gate_version: v2026-12-09
family: [sp500-realized-semibeta]
relatives: [r101-sp500-downside-beta, r101b-sp500-downside-beta-long, r183-sp500-betting-against-beta, r643-sp500-coskewness, r692-semivariance-asymmetry-xs, r646-sp500-kelly-jiang-tail-beta]
frequency: r878/r878b monthly（月末调仓，月度评估）；r878c weekly（周末调仓，周度评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: {monthly: 0.7, weekly: 0.8}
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

冻结时间：2026-12-23 太平洋时间 04:50（写在任何回测之前；claude，每日挖掘，无人值守轮）。今天 04:15 PT 另一 agent 已推到 r868，next-id 给 r878，本批从 r878 起编号（提交前再取一次）。

## 1. 来源
- Bollerslev, Patton & Quaedvlieg, "Realized Semibetas: Disentangling 'Good' and 'Bad' Downside Risks"（JFE 2022；工作稿 public.econ.duke.edu/~ap172/BPQ_semibeta_14apr21.pdf，2026-12-23 读到）。四个已实现 semibeta：β^N = Σ r⁻f⁻/Σf²，β^P = Σ r⁺f⁺/Σf²，β^{M−} = −Σ r⁺f⁻/Σf²，β^{M+} = −Σ r⁻f⁺/Σf²。原文结论：β^N 溢价为正、β^{M−} 为负，另两个不定价。原文 S&P 500 成分、五分位市值加权多空：「Semi-β 等权组合」= 一半押高 β^N（多高空低）+ 一半押低 β^{M−}（多低空高）；日度调仓 Sharpe 0.92、周度 0.59、月度 0.42（月度 FFC4 alpha 2.41%，t 2.13）。月度用当月日收益，日度用 15 分钟收益。原文是从四个 semibeta 里按理论挑出的两个，不是数据挖掘挑的。

## 2. 亲戚 / 家族与差别
- 家族 sp500-realized-semibeta（库里没有，semibeta 检索 0 命中）。亲戚：r101 下行 beta（Ang, Chen & Xing 2006，只用市场下跌日的条件 beta，不拆股票方向）；r183 BAB；r643 协偏度；r692 好/坏半方差（个股自身半方差，不涉及市场）；r646 尾部 beta。差别：semibeta 按股票和市场的符号组合四分，押 β^N 和反押 β^{M−} 两条腿同时做。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分（Johnbrick123/sp500-data，2026-12-23 下载，价格到 2026-12-21），复权收盘日收益；市场 f 用 SPY 日收益。等权（数据里没有市值，原文市值加权），这是与原文最大的差别。

## 4. 信号定义
- r878：每月最后一个交易日收盘，用当月（上个月末之后到本月末）的日收益算每只当期成分的 β^N、β^{M−}（有效日 ≥15）。腿 A：β^N 最高 1/5 多、最低 1/5 空；腿 B：β^{M−} 最低 1/5 多、最高 1/5 空。组合 = A、B 各一半资金（两条零成本多空各 0.5 份，实现为 4 个等权子篮子，每个子篮子名义 0.5）。持有到下个月末，月度调仓。
- r878b（预注册变体，降噪）：窗口改为过去 63 个交易日（有效日 ≥45），其余同 r878。
- r878c（预注册变体，原文周度更强）：63 日窗口，每周最后一个交易日调仓，周度评估（80/20）。

## 5. 执行 / 成本 / 现金口径
- 零成本多空（self_financing），空头腿 GC 0.5%/年借券费逐日计提，做空回款不计息；成本单边 5bps × 换手，10bps 压力硬门，20bps 只标注。子篮子等权建仓、持有期内买入持有漂移，退市后收益记 0（xs_engine 原样）。换手按子篮子各自计、按 0.5 权重加总。

## 6–9. 频率、窗口、阈值、回归
- 窗口 2006-12-01→2026-11-30；月度 70/30、周度 80/20，int 向下取整，切点由 lib.evaluate → gate.py 定。gate.py evaluate(n_eff=450)；t = min(OLS, NW)；win t ≥ 3.69，3–3.69 暂定，2–3 候选，<2 killed；留出段 alpha>0、t≥1、Sharpe>0。没有 FF5+Mom（Ken French 官网连不上），FF 二次验证只在出现 win 时再想办法。

## 10. 试验账本
- 3 个版本，都在跑前定下。救援规则：若三版都死、且毛版（0bps）全窗口 t ≥ 1.5，按死因再救一次（成本死→降频；留出段死→不救）；毛版 t < 1.5 不救。

## 11. 先验风险
- 月度窗口只有约 21 个日收益，semibeta 很嘈杂；原文月度结果本来就弱（t 2.13）且是市值加权全美股。等权 S&P 500 很可能更弱。
