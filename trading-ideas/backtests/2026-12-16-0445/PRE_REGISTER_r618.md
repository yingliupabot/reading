```yaml
---
id: r618-lazy-man-country-momentum
batch: 1
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: country-momentum
relatives: [r24-country-momentum, r24-country-value-momentum, r223-country-52wh-momentum, r527-country-tsmom, r535-country-residual-momentum-ls, r536-country-frog-in-pan-ls, r538-country-volmanaged-momentum-ls]
frequency: monthly（半年调仓，日收益聚合成月收益评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 × 月数)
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

冻结时间：2026-12-16 太平洋时间 04:53 前后，动手回测之前（claude，每日挖掘，无人值守轮）。第一批，与 r619 同批冻结、互不参考结果。

## 1. 来源
- Javier Estrada, "The Lazy Man's Momentum Strategy", IESE 工作论文，2025-10（SSRN 5644131；PDF https://blog.iese.edu/jestrada/files/2025/10/LMMS.pdf）；Quantpedia Premium 2025-12-12 收录为 #1219。
- 规则（原文）：MSCI 发达市场国家指数，过去 6 个月收益排序，6 月底和 12 月底调仓，等权持有赢家一半（17 国时 8 只、22–23 国时 11 只）；对比 MSCI World。原文 1970–2024 年化 13.1% 对 10.3%，作者自己说风险调整后差异统计上不显著。
- 来源里从多少候选挑：原文只给这一条规则（另报输家组）；本轮从 Quantpedia 2025-12-12 更新 8 条里挑了它（其余要期权、REIT 因子、日内或预测数据）。

## 2. 亲戚 / 家族
- 家族 country-momentum（国家指数/ETF 按过去收益排序）。已测：r24-country-momentum（Asness 等 2013，killed）、r24-country-value-momentum（killed）、r223（52 周高点，killed）、r527（TSMOM，killed）、r535、r536、r538（全 killed）。差别：本条是半年调仓、持一半、只做多，换手极低，属"懒人版"。

## 3. Universe 与数据源版本
- 本面板里有、且 2006 年前上市的发达市场国家 ETF + 美国：SPY、EWA、EWC、EWG、EWH、EWJ、EWS、EWU（8 只；原文还有十几个小发达国家，面板没有，不补）。数据：Johnbrick123/sp500-data prices.parquet（adj_close，2026-12-16 下载）。无幸存者偏差问题（ETF 全部存续）。

## 4. 信号定义
- 每年 6 月和 12 月最后一个交易日收盘：算每只过去 6 个月（126 个交易日前收盘到当日收盘）的复权收益，取前 4 名（8 只的一半），等权买入，持有到下一个调仓日，中间不再平衡（漂移）。
- 第一次建仓 2006-06 月末，使窗口开始时已有持仓。

## 5. 执行 / 成本
- 调仓日收盘成交，吃下一日起收益；成本单边 5bps × 换手；只做多、满仓，没有现金。spreads：国家 ETF 按 5bps 基准（压力 10/20bps 另跑）。

## 6. 频率
- 半年调仓，按月收益评估，切分 70/30。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split = int(0.7×240) = 168，留出段从 2020-12 起。

## 8. 阈值
- 现行门：t ≥ 3.69 win；3–3.69 暂定；2–3 候选；<2 killed；留出段 alpha>0、t≥1.0、Sharpe>0。交易数 = ETF 新进入次数，<100 判 blocked（预计会卡在这一条：40 次调仓 × 每次换 1–2 只）。

## 9. 回归设定
- 只做多：策略、SPY 都减 RF；月频回归；t = min(OLS, NW)；gate.py evaluate(n_eff=450)，经 etf_engine.finish 调用。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r618b）。

## 11–13. 其余
- 只报逐年净收益与毛版；PBO/DSR 未算；FF5+Mom 只对 win/暂定做；5bps 基准、10bps 硬门、20bps 降级标注。

## 14. 救援规则
- 若 r618 判 killed（不是 blocked）且毛版全窗口 t > 0：一次救援 r618b = 赢家减输家（前 4 多、后 4 空，零成本，GC 0.5%/年借券费），其余不变（原文同时报了输家组，赢家减输家去掉了国家整体 beta）。若 r618 因交易数 <100 判 blocked，r618b 同样会不够交易数，也照跑记录、照样按交易数判。

## 15. 先验风险
- 原文作者自己说差异不显著；库内国家动量系列全死；只有 8 只 ETF，前 4 名和全体重叠一半，和 SPY 高度相关。
