```yaml
---
id: r189-spy-industry-lead-timing
batch: 4
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: ts-spy-predictive-regression
relatives: [r11-cape-alloc, r99-spy-breadth-200d-regime, r12-corr-accel-overlay, r13-sector-intramonth, r6-sector-xsmom-top3]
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

冻结时间：2026-12-11 太平洋时间 05:20 前，跑任何回测之前（claude）。本批独立成文件，不引用 r186–r188 结果。

## 1. 来源
- Hong, Torous & Valkanov (2007) "Do industries lead stock markets?", Journal of Financial Economics 83(2): 367–396（https://escholarship.org/content/qt6x49x543/qt6x49x543.pdf ）。原文：34 个行业里约 14 个（零售、服务、商业地产、金属、石油、金融等）上月收益能预测下月大盘，控制大盘自身滞后收益和常见宏观变量后仍显著，解释为信息逐步扩散。1946–2002。
- 交易化做法取自股权溢价预测文献的标准口径（Campbell & Thompson 2008；Rapach, Strauss & Zhou 2010 预测组合）：逐个行业做扩张窗口回归、等权组合预测、均值方差仓位 γ=3、仓位限制 [0, 1.5]。本库只用这一组参数。

## 2. 亲戚 / 家族
- 新家族 ts-spy-predictive-regression（库里首次用预测回归择时 SPY）。近亲：r11 CAPE 估值择时、r99 成分股广度择时、r12 行业相关加速 overlay（都是用横截面/估值信息择时 SPY）；r6/r13 是行业 ETF 之间轮动，不是择时大盘。

## 3. Universe 与数据源版本
- SPY 和 9 只 Select Sector SPDR（XLB、XLE、XLF、XLI、XLK、XLP、XLU、XLV、XLY，1998-12-22 起），prices.parquet adj_close（至 2026-12-10）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252，复利到月。

## 4. 信号定义
- 月收益：各 ETF 月末 adj_close 月收益；y_t = SPY 月收益 − 当月 RF。
- 每个月末 t（2006-11 起），对每只行业 ETF i 用 1999-02…t 的全部数据做 OLS：y_{s+1} = a_i + b_i r_{i,s} + c_i y_s，得到 t+1 的预测 f_i；组合预测 f = 9 个 f_i 的等权平均。
- 方差：过去 60 个月 y 的样本方差 σ²。仓位 w = clip(f / (3 σ²), 0, 1.5)；1 − w 部分按 RF 计息（w > 1 时按 RF 借入）。月末收盘调仓，持有一个月。

## 5. 执行 / 成本
- 成本单边 5bps × |Δw|。无空头腿。

## 6. 频率
- 月度，ppy=12。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），70/30，split=168。

## 8. 阈值
- N_eff=450，win 3.69；provisional 3.0–3.69；候选 2–3；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。调仓（仓位有变化的月份）<100 判 blocked。

## 9. 回归设定
- 策略月收益 − RF = alpha + beta × (SPY 月收益 − RF)。t=min(OLS, NW)。gate.evaluate(n_eff=450)。

## 10. 试验账本
- 本批 1 个版本，救援最多 1 个。

## 11. Walk-forward / CSCV
- 只报告逐年收益、平均仓位、仓位为 0 的月数。PBO 未算。

## 12. 因子回归
- 只对 win/provisional 做。

## 13. 成本压力测试
- 5/10/20bps，10bps 不过判 killed。

## 14. 救援规则
- 若 killed：一次救援 r189b = 只用原文点名的领先行业对应的 ETF（XLY 零售/服务、XLF 金融、XLE 石油、XLB 金属/材料）做组合预测，其余全同。原文的行业选择来自 1946–2002 样本，对本窗口是样本外。若 blocked：不救。

## 15. 先验风险
- 后续复核（如 Tse 2015）认为行业领先大盘在更新样本里不成立；预测回归的样本外 R² 普遍接近零（Goyal & Welch 2008）。月度均值方差择时的 alpha 多来自熊市减仓，2006 年后熊市只有 2008、2020、2022 三段。
