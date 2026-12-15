---
id: r5-cef-discount-quintile
batch: legacy-recheck-3
date_frozen: 2026-12-14 21:33 PT（动手前；旧发布数字与原脚本已读过，按现行门的结果与扩窗结果未看）
gate_version: v2026-12-09
family: cef-discount
relatives: []
frequency: monthly
window_start: 2006-01-03（首个执行日 = 2006-01 第一个交易日；首个信号 2005-12 月末）
window_end: 2026-10-01（末个信号 2026-08 月末，2026-09 首个交易日执行，持有到 2026-10 首个交易日）
split_ratio: 0.7
split_index: int(n×0.7)，n = 实际持有期数（信号月 2005-12…2026-08 共 249 个；若无跳月则 174，留出段第一期 = 2020-07 执行的那一期）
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

# PRE_REGISTER — r5-cef-discount-quintile（封闭式基金折价五分位）旧门 win 事后复核

性质：对已发布 v2026-09 旧门 win 的事后复核（用户 2026-12-14 批准）。规则沿用原版。

## 1. 来源
- Patro, Piccotti & Wu（论文）思路的纯多头版；Claude 2026-09-25 发布；笔记 trading-ideas/cef/cef-discount-quintile/。
- 原始脚本与数据其实在本机（_work/cef_orig/：scripts/backtest.py、data/discount_weekly/*.parquet 352 只、data/prices_daily.parquet、results/），catalog 附注说「不在仓库里」属实但本机可用 → 本次以**原始脚本的规则**为准（仓库里的重建版 backtest.py 只作参照）。
- 来源候选数：同页试过 tercile/quintile/decile、z-score 变体、多空版；发布的是 quintile 纯多头。

## 2. 亲戚 / 家族
- family = cef-discount；无其他库内条目。

## 3. Universe 与数据
- 折价：本机已有的 CEFConnect 周频折价（1996→2026-09-18，352 只，2026-09 下载）。**2026-12-14 探针：CEFConnect 接口返回「Your request was blocked」，按规矩被拒就停，不刷新折价数据** → 末个可用完整月末信号是 2026-08。
- 价格：Yahoo Adj Close 日线，yfinance 2026-12-14 重新下载（2005-01-01 起；原数据只从 2009-06 起，扩窗必须重下）。下不到的 ticker 按缺失处理，写进 results。
- Universe 规则照原脚本 run()：首个信号月末（2005-12）当时有折价值、且此前价格记录 >100 条的基金；之后 universe 固定。原版对应的是 2011-12 月末 → 250 只。
- 幸存者偏差：universe = CEFConnect 2026-09 在列基金，2006–2026 年间清盘/合并/转开放式的全部缺失；窗口拉到 2006 起偏差更重（20 年而不是 14.6 年的幸存筛选）。无免费数据可修，写为主要缺陷。

## 4. 信号定义（照原始 scripts/backtest.py）
- 每个信号月 m：取各基金截至 m 月末最后一条已发布周频折价（按月 resample last，再取 ≤ 月末的最后一行）。
- 可投资集合：折价已知、且在执行日与下一执行日都有价格的基金；少于 10 只则跳过该月。
- 买入折价最深的五分位：k = max(1, round(可投资数×0.2))，等权 1/k。
- 执行日 = m+1 月第一个交易日收盘；持有到 m+2 月第一个交易日收盘。
- forking paths 写死：五分位（不是三分位/十分位）、纯多头、等权、月频、无 z-score、无过期天数过滤（原始脚本没有 STALE_DAYS，那是重建版加的）。

## 5. 执行 / 成本
- 判定用现行门口径：单边 5bps × Σ|Δw|（Δw = 新目标权重 − 上一期漂移后权重，买卖两边都算）；10 / 20bps 同式。
- 注意：原始脚本的成本 = 0.5×Σ|Δw| × 5bps（只按单向换手计），是现行口径的一半；旧窗口复现时用原口径，对账时写明。
- CEF 不在 spreads.csv → 表规则默认 20bps；小 CEF 实际价差常在 20–50bps。按门 10bps 是硬门、20bps 只降级标注；另加报 30 / 50bps 仅供参考。
- 纯多头，无借券、无现金腿。

## 6. 频率
- 月度调仓；每期收益 = 执行日到下一执行日（约一个月），ppy=12。SPY 与 RF 对齐到同一执行日网格（SPY Adj Close 同日收盘；RF = Ken French 日度 RF 在 (执行日, 下一执行日] 上复利，gate.rf_for_periods）。

## 7. 窗口与分割点
- 2006-01 首个交易日 → 2026-10 首个交易日，约 20.75 年、249 期（月频 ≥15 年，含 2008/2020/2022 熊市）。窗口末端比别的条目早两个月，是折价数据拿不到所致。
- 分割点 int(n×0.7)。
- 交易腿数：原脚本 n_legs 口径（权重变化 >1e-9 的腿次），预计远超 100。
- 熊市段：SPY 在执行日网格上的回撤 ≤ −20% 的期。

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
- 本次判定只跑 1 个版本（五分位纯多头、2006 起）。只报告的对照：(a) 旧窗口 2012-01→2026-08 用原始数据、原始成本口径复现发布数字（cumret 5.4863 / Sharpe 0.9884 / baseline 1.9255 / 176 次调仓）；(b) 旧窗口换现行成本口径与新下载价格；(c) 原 universe 规则 vs 旧 250 只。不据此挑版本。

## 15. 先验风险
- 旧窗口累计 +548.63% 低于同期 SPY +657.20%，Sharpe 0.99 对 1.05，对 SPY 的 beta 估计 0.7–0.9 → alpha 很小，t 大概率 <2；2008 年 CEF 折价崩盘会加深回撤。预计死在第一关或标签。
- 幸存者偏差方向对绝对收益有利，复核结果即使过门也要打折。
