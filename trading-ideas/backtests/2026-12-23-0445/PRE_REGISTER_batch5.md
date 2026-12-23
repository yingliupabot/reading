```yaml
---
ids: [r882-spy-correlation-neglect-timing, r882b-spy-correlation-neglect-overlay]
batch: 5
date_frozen: 2026-12-23
gate_version: v2026-12-09
family: [earnings-cycle-autocorrelation-timing]
relatives: [r496-correlation-neglect-industry, r79-spy-earnings-calendar-composite4]
frequency: monthly（月末调仓，月度评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: {monthly: 0.7}
split_rule: int
alpha_t_win: 3.69
n_eff: 450
holdout_t_min: 1.0
holdout_sharpe_min: 0
cost_base_bps: 5
cost_stress_bps: 10
min_trades: 100
---
```

冻结时间：2026-12-23 太平洋时间 04:59（写在本批任何回测之前，本批不引用 batch 1–4 结果）。

## 1. 来源
- Guo & Wachter, "Correlation Neglect in Asset Prices"（NBER w35753，2026-09，2026-12-23 读到全文前 10 万字）。季度第一个月（1/4/7/10 月）叫 newsy，第二个月（2/5/8/11 月）叫 repetitive，第三个月不进回归。nr(t) = t 之前最近一个 newsy 或 repetitive 月。repetitive 目标月延续（系数 +0.271，t 3.03），newsy 目标月反转（−0.277，t −3.04），两臂合起来差 −0.548（t −4.29），1926–2024 月度市场超额收益。预测量 z_{t−1} = ±(mkt_{nr(t)} − 扩展窗口均值 mkt_{t−1})（repetitive 取 +、newsy 取 −）。择时仓位 ∝ z_{t−1}，按历史波动缩放到 5%、截断 ±3（Guo & Wachter 2025 方法），第三个月仓位 0；作者称两臂合起来样本内 Sharpe 约 0.4（beta 中性、平均权益仓位 0）。

## 2. 亲戚 / 家族与差别
- 同一来源已有 r496（muse 2026-12-15，KF49 行业截面改编，t −1.09 killed）。本条是原文的主结果——市场层面时间序列择时 SPY，r496 没测过。另一亲戚 r79（Quantpedia 财报日历季节性 Composite No.4，按季度内月份位置 + 上月收益符号择时 SPY）：r79 是固定月份规则，本条用上一个 newsy/repetitive 月相对均值的偏离、两臂反号、连续仓位。

## 3. Universe 与数据源版本
- SPY 复权收盘（Johnbrick123/sp500-data，2026-12-23 下载，1995-01 起），月度超额收益 = SPY 月收益 − 同月复利 RF（make_rf.py 拼接 RF）。扩展均值和波动缩放都从 1995-02 起算。

## 4. 信号定义（每月最后一个交易日收盘算下个月仓位）
- 目标月 t 是 repetitive：z = mkt_{nr(t)} − m_{t−1}；newsy：z = −(mkt_{nr(t)} − m_{t−1})；第三个月 z = 0。m_{t−1} = 1995-02 至 t−1 的 SPY 月超额收益扩展均值。
- 未缩放策略超额收益 u_s = z_{s−1}·mkt_s（含 z=0 的月份）。k_{t−1} = 5% / (std(u_{1..t−1})·√12)（至少 24 个月）。
- r882：SPY 仓位 w_t = clip(k_{t−1}·z_{t−1}, −3, 3)，其余现金（w<0 即做空 SPY、拿 RF；w>1 借 RF）。
- r882b（预注册变体，可投资版）：w_t = clip(1 + k_{t−1}·z_{t−1}, 0, 2)（在满仓 SPY 上叠加择时）。

## 5. 执行 / 成本 / 现金口径
- 占用本金的择时：策略收益 = w·SPY + (1−w)·RF，策略侧扣 RF；空 SPY 时借券费按 GC 0.5%/年计在空头名义上。成本单边 5bps × |Δw|，10bps 压力硬门。月内按每日固定 w 计（等价每日再平衡，换手只计月末调整，偏乐观，notes 写明）。

## 6–9. 频率、窗口、阈值、回归
- 月度 70/30，int；gate.py evaluate(n_eff=450)，win t≥3.69。

## 10. 试验账本
- 2 个版本跑前定下（原文另有单臂版本，这里不跑）。救援规则：毛版 t ≥ 1.5 才救一次。

## 11. 先验风险
- 原文最强证据在 1926–2024 长样本，近 20 年只有 ~160 个有效月；作者自报 Sharpe 0.4 是样本内。r496 的行业版在 2006 后不成立。
