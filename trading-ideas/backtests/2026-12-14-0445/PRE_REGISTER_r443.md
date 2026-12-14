```yaml
---
id: r443-sp500-past-return-boosted-trees
batch: 4
date_frozen: 2026-12-14
gate_version: v2026-12-09
family: ml-past-returns
relatives: [r182-sp500-daily-return-information, r63-sp500-return-seasonality, r16-debondt-thaler-3y, r155-mom12m, r442-sp500-return-acceleration]
frequency: annual rebalance（每年 6 月末收盘建仓、持有 12 个月；月收益评估）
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

冻结时间：2026-12-14 太平洋时间 05:40 前后，跑这条回测之前（claude，本轮第四批；前三批 r438–r442 全 killed，本条是不同家族，模型超参数事先定死、不调）。

## 1. 来源
- Li, Rossi, Yan & Zheng (2025), "Machine learning from a 'Universe' of signals: The role of feature engineering", JFE 172, 104138（https://www.lehigh.edu/~xuy219/research/JFE_2025.pdf ）：只用过去 120 个月的月收益（PR120）做特征，梯度提升树（LightGBM）逐年递归训练，预测下一年（7 月–次年 6 月）收益，十分位多空持有 12 个月；1987–2019 样本外等权 1.81%/月（t 6.40，Sharpe 1.77），价值加权 0.98%/月（t 3.14）；同文基本面信号在大盘股等权只剩 0.63%/月（t 2.93）。
- 候选数：原文两套特征（基本面、过去收益）× 多种模型，本条只测过去收益 PR120 + 提升树（云端没有基本面）。

## 2. 亲戚 / 家族
- 新家族 ml-past-returns。亲戚：r182 日收益信息 DRI（弹性网，月度，killed）、r63 收益季节性（killed）、r16 De Bondt–Thaler 三年反转（killed）、r155 Mom12m、r442 加速度（本轮）。差别：本条让树模型从 120 个月收益里自己找动量、反转、季节性的组合，年度调仓。

## 3. Universe 与数据源版本
- 每个调仓日的时点 S&P 500 成分股（剔除 SPY），要求所需回看期价格无缺失。价格与成分：Johnbrick123/sp500-data release（prices.parquet 的 adj_close、membership_intervals.parquet，含退出成分，无幸存者偏差；退市/价格中断后收益记 0，与本库 xs_engine 同口径）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（rf_source 见 results）。

## 4. 信号定义
- 月收益：每月最后一个交易日复权收盘算月收益。每年 6 月末（第 y 年）对当时 S&P 500 成分股取特征：过去 120 个月收益（含最近一个月，即 PR120），每个月份的收益在截面上按秩缩放到 [−1, 1]，缺失记 0（同原文）；至少要有最近 12 个月收益。
- 目标：下一年 7 月–次年 6 月 12 个月累计收益减去当年截面平均（未在成分里的月份照算，价格中断后记 0）。
- 训练：递归，每年 y 用所有已实现目标的样本（建仓年 1978…y−1）训练一次；LightGBM 回归，超参数事先定死不调：num_leaves 31、learning_rate 0.05、n_estimators 300、min_child_samples 200、subsample 0.8（subsample_freq 1）、colsample_bytree 0.8、random_state 0。
- 组合：y=2006…2026 每年 6 月末按预测值做多最高十分位、做空最低十分位，等权建仓、持有到下一年 6 月末（期内买入持有漂移，不中途再平衡）；2026 年那期持到 2026-11-30 窗口结束。

## 5. 执行 / 成本
- 6 月末收盘建仓（特征只用到当月末收盘，同原文做法；没有再留一天延迟）。成本单边 5bps × 换手（每年一次）；零成本多空（self_financing），空头借券费 GC 0.5%/年逐日计提。

## 6. 频率
- 月度，ppy=12，70/30 切分。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=168（留出段 2020-12 起）；组合 2006-06 末首次建仓，评估从 2006-12 起。窗口含 2008–09 与 2020、2022 熊市。

## 8. 阈值
- N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（个股新进入腿次数）<100 判 blocked。

## 9. 回归设定
- 策略收益 − RF（self_financing 不扣）= alpha + beta × (SPY − RF)，月频；t = min(OLS, NW，滞后 floor(4×(T/100)^(2/9)))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r443b）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与 0bps 毛版；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（云端连不上 Ken French 官网，到时另报缺口）。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注（lib.run_cost_stress）。

## 14. 救援规则
- 若 killed 且方向对（毛版为正）：一次救援 r443b = 同一模型与预测，换成每月从 12 个“6 月建仓式”的错开批次中滚动（Jegadeesh–Titman 式重叠：每月末用当月训练好的年度模型预测并建 1/12 仓，持 12 个月），把单一调仓日的运气摊开；模型每年 6 月重训一次，其余不变。方向反了不救。

## 15. 先验风险
- 原文最强结果来自全市场等权、小盘股为主；大盘股价值加权已只剩 t 3.14、基本面版大盘只剩 t 2.93，S&P 500 等权 20 年 t 大概率更低；一年调一次，240 个月里只有 20 个独立调仓日，留出段只含 6 次调仓；树模型可能主要学到动量和长期反转，而这两样在 S&P 500 近年都弱。
