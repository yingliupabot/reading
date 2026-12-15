```yaml
---
id: r505-gld-forecast-to-fill-trend
batch: 1
date_frozen: 2026-12-15
gate_version: v2026-12-09
family: gold-trend-regime
relatives: [r21-supertrend-gld-daily, r202-risk01-drawdown-control-gld, r124-gld-ief-momentum-regime, r124b-gld-ief-daily-check]
frequency: daily（收盘定信号、下一交易日收盘成交；日收益评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.8
split_index: int(0.8 × 交易日数)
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

冻结时间：2026-12-15 太平洋时间 04:51 前后，跑任何本轮回测之前（claude，每日挖掘，无人值守轮）。本批两条（r505、r506）同批冻结，批内互不参考结果。

## 1. 来源
- arXiv 2511.08571，"Forecast-to-Fill: Benchmark-Neutral Alpha and Billion-Dollar Capacity in Gold Futures (2015–2025)"。原文：EMA 平滑对数价格的一步斜率（训练窗统计量标准化、截断 ±3、映射到 [0,1] 为 p_trend）；动量 m = 1{价格 > 50 日前}；p_bull = 0.6·p_trend + 0.4·m；p_bull ≥ 0.52 且斜率 > 0 进多；2×ATR14 硬止损、1.5×ATR14 跟踪止损、30 日超时、p_bear > 0.5 减仓；15% 波动目标、杠杆上限 2、0.40× 分数 Kelly；T+1 成交。原文自报 2015–2025 样本外 Sharpe 2.88、年化波动 0.91%、对现货黄金 alpha 2.25%/年（t 9.53）、beta 0.03。
- 原文没给 EMA λ、波动预测衰减、训练窗参数、Kelly 输入，且仪器描述自相矛盾（LBMA 与 CME 期货两说）。本条的空缺按下面写死，不调参。候选数：原文有 FAST 等多个配置，本条只测按下面补齐的一个版本。

## 2. 亲戚 / 家族
- 家族 gold-trend-regime（新）。亲戚：r21-supertrend-gld-daily（GLD ATR 翻转多空，fail）、r202-risk01-drawdown-control-gld（GLD 回撤控制，fail）、r124/r124b（GLD+IEF 跨资产动量区制，fail）。差别：本条是只做多、带硬止损/跟踪止损/30 日超时的单笔交易制，仓位按 15% 波动目标缩小，大部分时间部分持现金。

## 3. Universe 与数据源版本
- GLD（价格面板 Johnbrick123/sp500-data releases/data/prices.parquet，adj_close、high、low、close；GLD 2004-11 上市、不派息无拆股）。SPY 同面板。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（make_rf.py）。

## 4. 信号定义（收盘 t 计算）
- L = log(GLD adj_close)；EMA 用 span 20（α = 2/21）；slope_t = EMA_t − EMA_{t−1}。
- z_t = (slope_t − 过去 252 日 slope 均值) / 过去 252 日 slope 标准差（窗口含 t），截断 ±3；p_trend = (z + 3)/6。
- m_t = 1{close_t > close_{t−50}}；p_bull = 0.6·p_trend + 0.4·m_t。
- ATR14：真实波幅 max(H−L, |H−C_{t−1}|, |L−C_{t−1}|) 的 14 日简单均值（原始价）。
- 空仓时：p_bull ≥ 0.52 且 slope > 0 → 次日收盘买入。仓位 w = min(1, 0.15 / σ20)，σ20 = 过去 20 日日收益标准差 × √252，信号日定、持有期内不变（原文杠杆上限 2 和分数 Kelly 不用：ETF 不加杠杆、Kelly 输入未披露）。
- 持仓时（收盘 t 检查，触发则次日收盘卖出）：close_t ≤ 进场价 − 2×ATR14(进场信号日)；或 close_t ≤ 持仓以来最高收盘 − 1.5×ATR14_t；或持仓满 30 个交易日；或 p_bull_t < 0.5。卖出当日可再按进场条件判断，次日再进。
- 未投资部分按 RF 计息。

## 5. 执行 / 成本
- 信号日收盘算，下一交易日收盘成交（T+1）；成本单边 5bps × |Δw|；无空头、无杠杆、无借券。

## 6. 频率
- 日度信号，日收益评估，切分 80/20（int 向下取整）。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30，split = int(0.8 × 交易日数)，留出段约从 2022-12 起。

## 8. 阈值
- N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数 = 进场次数，<100 判 blocked、按探索性报告、不救。

## 9. 回归设定
- 策略收益 − RF = alpha + beta × (SPY − RF)，日频；t = min(OLS, NW)，NW 滞后 floor(4×(T/100)^(2/9))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。另报 GLD 买入持有作为自然基准（只报告）。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r505b）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom；到不了就不算。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注。

## 14. 救援规则
- 若第一关 killed：一次救援 r505b = 去掉波动目标（满仓 w=1）、去掉 30 日超时，其余不变（假设死因是仓位太小、持仓太短，把 alpha 稀释掉）。若死在留出段或成本门，或全窗口 t < 0，不救。

## 15. 先验风险
- 原文样本外只有 2015–2025、仪器描述矛盾、参数未披露、Sharpe 2.88 配 0.91% 波动不寻常；黄金对 SPY beta 本来就低，但单一资产择时的 alpha t 很难到 3.69。
