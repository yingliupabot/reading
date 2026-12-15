---
id: r3-fallen-angels
batch: legacy-recheck-2
date_frozen: 2026-12-14 21:33 PT（动手前；旧发布数字与原脚本已读过，按现行门的结果未看）
gate_version: v2026-12-09
family: fallen-angels
relatives: []
frequency: daily
window_start: 2012-04-11
window_end: 2026-11-30
split_ratio: 0.8
split_index: int(n×0.8)，n = 2012-04-12→2026-11-30 的日收益条数（数据下载后机械算出，不看收益）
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

# PRE_REGISTER — r3-fallen-angels（堕落天使强制抛售反转）旧门 win 事后复核

性质：对已发布 v2026-09 旧门 win 的事后复核（用户 2026-12-14 批准）。规则沿用原版。

## 1. 来源
- 自研（Claude，2026-09-25）；笔记 trading-ideas/credit/fallen-angels-reversal/，原脚本 backtest.py / diagnose.py。来源候选数：马拉松第三轮若干条之一，具体从多少个里挑的未知。

## 2. 亲戚 / 家族
- family = fallen-angels；相近 r2-credit-etf-momentum（LQD/HYG/IEF 动量轮动，规则不同）。

## 3. Universe 与数据
- 标的 ANGL（VanEck Fallen Angel High Yield Bond ETF，2012-04-10 上市，首个收盘 2012-04-11）；原基准 HYG；门的基准 SPY。
- Yahoo Adj Close 日线（yfinance，2026-12-14 下载）。ANGL 上市前不外推、不拿指数回填（ICE 指数历史付费）。
- 幸存者偏差：单只 ETF，不适用；但「ANGL 而不是别的信用 ETF」本身是事后挑的。

## 4. 信号定义
- 第一天收盘买入 ANGL，一直持有，不调仓。无参数。

## 5. 执行 / 成本
- 首日建仓扣单边 5bps（10 / 20bps 同式），此后无交易。ANGL 不在 spreads.csv。无空头、无现金腿。

## 6. 频率
- 原脚本用日收益、252 年化 → 判定用日收益，ppy=252，切分 80/20。月收益版（70/30）只作敏感性报告（债券 ETF 日线对 SPY 有非同步定价问题，NW 已部分处理）。

## 7. 窗口与分割点
- 2012-04-11（建仓）→ 2026-11-30，约 14.6 年 ≥ 日频 10 年下限；含 2020、2022 两次熊市。
- 分割点 = int(n×0.8)。
- **交易数 = 1 < 100：按现行规矩直接判 blocked**（先例：库里 v2026-12-09 下交易数 <100 的 29 条全记 backlog/blocked，notes 附探索性数字）。Claude 2026-12-09 附注提过「须先定 buy-hold 类条目是否豁免交易数下限」——这是规则问题，本次不替用户定：正式档位按字面记 blocked；同时把全套门的数字完整跑出来作为「若豁免交易数下限会落在哪一档」的参考（明标 exploratory / 参考），供用户看这个豁免问题是否影响结论。

## 8. 阈值
- 全窗口 alpha t 门槛 max(3.0, Bonferroni 单侧 5%, N_eff=450) = 3.69（N_eff 为过渡期家族数近似）。t≥3.69 且留出段过 = win；3.0–3.69 暂定；2–3 候选；<2 killed。
- 留出段硬门：alpha>0、alpha t≥1.0、Sharpe>0。10bps 档不过（该档 tier 为 killed）判 killed；20bps 只降级标注。
- 标签四条件：全窗口 Sharpe ≥ SPY+0.2、熊市段 Sharpe ≥ SPY 熊市段、无 factor_tilt、最大回撤不深于同期 SPY；否则「只当组合零件」。

## 9. 回归设定（原文）
- 策略超额 = alpha + beta × SPY 超额；两侧先减 RF；基准同期 SPY buy-and-hold（Yahoo Adj Close 总收益）。
- t 取 OLS 与 Newey-West（滞后 floor(4×(T/100)^(2/9))）较小者；用线上 gate.py 的 evaluate()，传 n_eff=450；非零成本多空，self_financing=False。
- NW 敏感性（Andrews/QS/预白化/bootstrap）由 gate.py 自带输出，仅报告。

## 11. Walk-forward / CSCV
- 不做（复核只要判定用的数字；DSR/SPA/PBO/walk-forward 未算，仅报告项，不影响判定）。

## 12. 因子回归
- FF5+Mom（Mkt-RF，频率与策略一致，Ken French 官网文件，滞后月份 last-value 补并报补值期数）。gate.py 对每条都会输出；只有 win 才用它判 factor_tilt。

## 13. 成本压力
- 5 / 10 / 20 bps 三档各跑一次，tier 与 t 写进 results；报 turnover_per_year 与 cost_drag_bps_per_year。

## 14. 救援规则
- 本次是复核，不救援、不调参、不换规则。结果是什么档就记什么档。预注册里列出的「敏感性」只报告，不用来挑版本、不改判定。

## 独立复核
- 另写全新脚本（不 import gate.py / common_bt.py / factors.py / lib），从原始数据独立重建策略收益并用 statsmodels 重算 alpha、OLS t、NW t、各段 Sharpe；与主脚本对不上当场报。

## 10. 试验账本
- 本次 1 个版本。敏感性（只报告）：月收益 70/30 版；对 HYG 的旧口径复现。

## 15. 先验风险
- 旧发布对 HYG 的年化 alpha 仅 +2.61pp，且 2023 年后溢价消失；对 SPY 回归 beta 约 0.3–0.4、alpha 小，预计 t<2。即便豁免交易数下限也大概率 killed。
- 旧窗口复现目标：2012-04-11→2026-09-24，ANGL +152.30%、HYG +90.73%、Sharpe 0.745 对 0.616、最大回撤 −29.31%。
