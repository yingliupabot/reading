```yaml
---
id: r351-sp500-quarter-end-month-momentum
batch: 2
date_frozen: 2026-12-13
gate_version: v2026-12-09
family: momentum-calendar-window
relatives: [r123-sp500-pretom-momentum-window, r123b-sp500-pretom-losers-vs-spy, r98-sp500-intermediate-momentum, r155-mom12m, r25-dynamic-momentum]
frequency: monthly（月末前一交易日定信号、月末收盘建仓；只在每季第三个月持有；月收益评估）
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

冻结时间：2026-12-13 太平洋时间 06:05 前后，跑这条回测之前（claude，本轮第二批；第一批 r347–r350 结果已出，是战术资产配置，和本条不同家族，本条规则照搬来源，不参考第一批）。

## 1. 来源
- David Brown (2014), 季度末月份的动量季节性（CXO Advisory 2014 年摘要：https://www.cxoadvisory.com/calendar-effects/turn-of-the-quarter-effect-on-stock-momentum/ ）：美股 12-1 动量十分位多空（市值加权），1983–2013 年动量收益集中在每季第三个月（3.75% 对第一个月 1.26%），作者归因于季末橱窗粉饰与税损卖出。相关背景：Chen & Singal (2007, FAJ) "Causes and seasonality of momentum profits"。
- 候选数：来源报三个季内月份，本条只测它点名最强的第三个月。

## 2. 亲戚 / 家族
- 家族 momentum-calendar-window。亲戚：r123（Nathan-Suominen-Tasa 月中动量窗口，每月只持月末前一段，S&P 500，killed）、r123b、r98 中期动量、r155 Mom12m（OSAP 全市场候选）、r25 动态动量。差别：本条按季度的月份择时，一年只持 4 个月（3、6、9、12 月），其余月份空仓。

## 3. Universe 与数据源版本
- 每个调仓日的时点 S&P 500 成分股（剔除 SPY），要求 F−252…F 价格无缺失。价格与成分：Johnbrick123/sp500-data release（prices.parquet adj_close、membership_intervals.parquet，含退出成分，无幸存者偏差，退市/价格中断后收益记 0，与本库 xs_engine 同口径）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。

## 4. 信号定义
- 每月最后一个交易日 D，信号日 F = D−1。只有当下一个月是 3、6、9、12 月（即 D 在 2、5、8、11 月末）时开仓：12-1 动量 = C[F−21]/C[F−252] − 1，做多最高十分位、做空最低十分位，等权（来源是市值加权，本库没有流通股本，改等权，事先写明）；持有到下一个月末（期内买入持有漂移）。其余月份空仓（零成本组合收益 0）。

## 5. 执行 / 成本
- D 收盘建仓、下月末收盘平仓；成本单边 5bps × 换手，建仓和平仓都计（引擎只记建仓换手，平仓换手在脚本里每腿补 1）；零成本多空（self_financing），空头借券费 GC 0.5%/年。

## 6. 频率
- 月度，ppy=12，70/30；空仓月按 0 收益计入回归（零成本组合）。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月，其中约 80 个持仓月），split=168（留出段 2020-12 起）。

## 8. 阈值
- N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（个股新进入腿次数）<100 判 blocked。

## 9. 回归设定
- 策略收益（self_financing 不扣 RF）− RF = alpha + beta × (SPY − RF)，月频；t = min(OLS, NW)。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r351b）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注。

## 14. 救援规则
- 若 killed：一次救援 r351b = 同一窗口只做赢家腿、等额做空 SPY（去掉输家腿的反弹风险，如 2009-03），其余不变。

## 15. 先验风险
- 2009 年 3 月正是季末月，动量崩盘落在持仓月里；S&P 500 大盘股里动量整体偏弱（库里 r98、r123 都 killed）；一年只持 4 个月，alpha t 会被空仓月稀释。
