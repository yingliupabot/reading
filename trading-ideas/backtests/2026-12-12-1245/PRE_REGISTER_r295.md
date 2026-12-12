```yaml
---
id: r295-dow-theory-confirmation-spy
batch: 2
date_frozen: 2026-12-12
gate_version: v2026-12-09
family: dow-theory-confirmation
relatives: [r99-spy-breadth-200d-regime, r21-trend-vol-target]
frequency: daily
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

冻结时间：2026-12-12 太平洋时间 05:10 前后，跑任何回测之前（claude，当日轮次；muse 当天早些已跑 r213–r293）。

## 1. 来源
- 道氏理论“工业与运输互相确认”：Hamilton/Rhea；学术复核 Brown, Goetzmann & Kumar (1998) "The Dow Theory: William Peter Hamilton's Track Record Reconsidered", Journal of Finance 53(4)（https://doi.org/10.1111/0022-1082.00045 ）；机械化写法参考 TradingView 公开观点 "Dow Theory Confirmation"（https://in.tradingview.com/chart/INDU/elbQq1Wd-Dow-Theory-Confirmation ）。原文的 Hamilton 判断不是机械规则；本条用最常见的机械近似：两条指数同在长期均线之上才算确认的牛市。
- 候选数：未知。

## 2. 亲戚 / 家族
- 家族 dow-theory-confirmation（新家族）。最近的亲戚：r99 SPY 宽度 200 日区制（killed）、r21 趋势+波动率目标（killed）——那些看 SPY 自身或个股宽度，本条看两条指数（DIA 工业、IYT 运输）互相确认。

## 3. Universe 与数据源版本
- 信号：DIA（道指工业 ETF）、IYT（道指运输 ETF，2004-01 起）；持仓：SPY 或 SHY。价格：Johnbrick123/sp500-data release 的 prices.parquet（adj_close，含分红复权，读到 2026-12-10；download_data.sh）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（GitHub 副本，make_rf.py）。幸存者偏差：ETF 全部仍在交易，无退市问题。

## 4. 信号定义
- 每个交易日收盘：DIA 与 IYT 都高于各自 200 日简单均线（复权收盘价）→ 次日起满仓 SPY；否则满仓 SHY。

## 5. 执行 / 成本
- 收盘定仓、收盘成交；成本单边 5bps × |Δw|。只做多。

## 6. 频率
- 日度，ppy=252，80/20。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30；split=int(0.8×日数)。

## 8. 阈值
- N_eff=450（过渡期全库语义家族数近似），win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（ETF 层面开仓/翻向次数，见 etf_engine.entries）<100 判 blocked、按探索性报告、不救。

## 9. 回归设定
- 策略收益（多空版 self_financing 不扣 RF）− RF = alpha + beta × (SPY − RF)，用策略自己的评估频率；t = min(OLS, NW)，NW 滞后 floor(4×(T/100)^(2/9))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算（矩阵未攒够）。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（Mkt-RF 作市场因子）；本条若到不了这一档就不算。

## 13. 成本压力测试
- 5bps 基准计入净值；另跑 10bps（硬门，不过判 killed）、20bps（只降级标注）。spreads.csv 里 SPY/大 ETF 按 5bps 假设。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r295b）。

## 14. 救援规则
- 若 killed（非 blocked）：一次救援 r295b：同一规则改为只在每周最后一个交易日检查（减少均线附近来回切换）。若 blocked（开仓 <100）：不救，按探索性报告。

## 15. 先验风险
- 200 日均线择时在本库多次 killed；SPY/SHY 开关 alpha 主要来自躲熊市，2009 年后长牛里会被拖累；开关次数可能不足 100。
