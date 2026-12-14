```yaml
---
id: r438-sp500-leverage-effect-upside-corr
batch: 1
date_frozen: 2026-12-14
gate_version: v2026-12-09
family: leverage-effect-correlation
relatives: [r101-sp500-downside-beta, r186-sp500-salience-theory, r165-maxret, r172-idiovol3f]
frequency: monthly（月末前一交易日定信号、月末收盘建仓、持有一个月；月收益评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 × 240) = 168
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

冻结时间：2026-12-14 太平洋时间 04:55 前后，第一批 r438–r440 三份预注册同时写完，跑任何一条回测之前（claude）。

## 1. 来源
- Doshi, Jacobs & Sert (2026), "Betting on the Leverage Effect"（休斯顿大学工作论文，https://www.bauer.uh.edu/hdoshi/docs/DJS_LeverageEffect_2026.pdf ）：每只股票当月日收益与日已实现方差变化的相关 ρ，越负下月收益越高；只有方差上升部分 ρΔV+ 定价。1996–2023 全美约 3,575 只，五分位多空 ρΔV+ 价值加权 −0.48%/月（t −3.46），等权 −0.49%/月（t −4.49），因子 Sharpe 0.59。原文方差用 5 分钟数据。
- 候选数：原文三个信号（ρ、ρΔV+、ρΔV−），只有 ρΔV+ 是论文主结果，本条只测它；ρ（整体）留作救援之外的参考，不另立条。

## 2. 亲戚 / 家族
- 新家族 leverage-effect-correlation。相近的是用日数据做的分布形状类信号：r101 下行 beta（killed）、r186 显著性理论（killed）、r165 MaxRet、r172 特质波动率。差别：本条看的是“收益与波动变化同时出现”的相关，不是波动或偏度本身。

## 3. Universe 与数据源版本
- 每个调仓日的时点 S&P 500 成分股（剔除 SPY），要求所需回看期价格无缺失。价格与成分：Johnbrick123/sp500-data release（prices.parquet 的 adj_close、high、low、membership_intervals.parquet，含退出成分，无幸存者偏差；退市/价格中断后收益记 0，与本库 xs_engine 同口径）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（rf_source 见 results）。

## 4. 信号定义
- 日方差代理（原文 5 分钟 RV 云端没有，事先改用日内高低价 Parkinson 估计）：V_d = (ln(High_d/Low_d))² / (4 ln 2)；ΔV_d = V_d − V_{d−1}；ΔV+_d = max(ΔV_d, 0)；r_d = adj_close 日收益（不去均值，同原文）。
- 信号窗口：F（月末前一交易日）往前 21 个交易日 d∈(F−20…F)。ρΔV+ = Σ r_d·ΔV+_d / (√Σ r_d² · √Σ ΔV_d²)（原文式 5）。要求窗口内 21 天的 r、V、ΔV 都有效且 High>Low 至少 18 天，否则剔除。
- 按 ρΔV+ 分五分位：做多最低五分位（最负）、做空最高五分位，等权（来源主表另报价值加权，本库没有流通股本）。

## 5. 执行 / 成本
- 月末 D 收盘按 F=D−1 的信号等权建仓，持有到下一个月末（期内买入持有漂移）。成本单边 5bps × 换手；零成本多空（self_financing，策略侧不扣 RF），空头借券费 GC 0.5%/年逐日计提（大盘股，按 GC 下限）。

## 6. 频率
- 月度，ppy=12，70/30 切分。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=168（留出段 2020-12 起）。窗口含 2008–09 与 2020、2022 熊市。

## 8. 阈值
- N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（个股新进入腿次数）<100 判 blocked。

## 9. 回归设定
- 策略收益 − RF（self_financing 不扣）= alpha + beta × (SPY − RF)，月频；t = min(OLS, NW，滞后 floor(4×(T/100)^(2/9)))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r438b）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与 0bps 毛版；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（云端连不上 Ken French 官网，到时另报缺口）。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注（lib.run_cost_stress）。

## 14. 救援规则
- 若 killed 且死因像是日数据代理噪声（全窗口 t 方向对但不显著）：一次救援 r438b = 同一公式改用 63 个交易日窗口（三个月日数据合算，降低 21 个日观测的估计噪声），其余不变。若方向反了（多空收益为负）不救。

## 15. 先验风险
- 日高低价代理远比 5 分钟 RV 粗，21 个观测的相关系数噪声大；原文价值加权已只剩 t −3.46，S&P 500 大盘股、20 年窗口，t 按 √(20/28) 缩到 ~2.9 已是乐观上限；该效应可能和偏度、MAX 类异象重叠（原文表 8 与日度偏度相关 0.44–0.67）。

