---
id: momentum-regime-overlay
batch: legacy-recheck-1
date_frozen: 2026-12-14 21:33 PT（动手跑新窗口之前；旧发布数字与原脚本已读过，新窗口结果未看）
gate_version: v2026-12-09
family: momentum-regime
relatives: []
frequency: monthly
window_start: 2006-01-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: 175   # 251 个月 × 0.7 = 175.7 → int() = 175；留出段第一期 = 2020-08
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

# PRE_REGISTER — momentum-regime-overlay（动量熊市 Overlay）旧门 win 事后复核

性质：这是对已发布的 v2026-09 旧门 win 的**事后复核**（用户 2026-12-14 21:27 PT 批准：三条 legacy_win 全部按现行门复核，然后取消该类别）。规则沿用原版，不改、不调参。

## 1. 来源
- 自研（Claude，2026-09-18 发布）；笔记 trading-ideas/portfolio/momentum-regime-overlay/，原脚本 overlay.py / validation.py / robustness.py 在该目录。
- 来源里是从多少个候选里挑的：catalog 写 trials=34（「34 次测试后第一个双维度跑赢 SPY 的自研策略」）；同页 robustness 网格另试过 formation 6/12 等。发布的 win 是 overlay.py 的「变体」（熊市→动量 top3 行业），不是该脚本自称预注册的主规格（熊市→40% SPY+60% 现金）——即发布版本身是事后二选一挑出来的，先记下。

## 2. 亲戚 / 家族
- family = momentum-regime；catalog relatives 为空。相近：行业动量轮动类条目（不同规则）。本次不新增版本。

## 3. Universe 与数据
- 11 个 SPDR 行业 ETF：XLC XLY XLP XLE XLF XLV XLI XLB XLRE XLK XLU；核心 SPY。
- 数据：Yahoo Adj Close 日线（yfinance，2026-12-14 下载，2005-01-01 起）。XLRE 2015-10 上市、XLC 2018-06 上市：动量窗口两端都有值的行业才进当月候选池（原脚本口径）。
- 幸存者偏差：行业 ETF 无退市问题。
- 旧窗口复现另用本机原始数据（sweeps/sector-momentum/data、putwrite/SPY_full.csv）。

## 4. 信号定义（照 overlay.py 的 w_variant 与 validation.py）
- 每月最后一个交易日收盘：各行业 6 个月动量 = 月末复权价 / 6 个月前月末复权价 − 1。
- 有效行业里动量为负的个数 ≥ 6 → 熊市 regime：下月等权持有动量最高的 3 个行业（各 1/3）；否则下月 100% SPY。
- 阈值「≥6」照发布规则字面执行，含 2018-06 之前只有 9–10 个有效行业的时段（原脚本主样本 2016-02→2018-05 就是这么跑的）。validation.py 的样本外腿在 9 行业时用过「≥5/9」，那是另一版：本次只作敏感性报告，不用于判定。
- forking paths 写死：formation=6 个月；top3 等权；月频；不加现金腿。

## 5. 执行 / 成本
- 月末收盘定仓，持有下一个日历月（月收益 = 月末到月末复权收盘）。
- 成本：单边 5bps × Σ|Δw|（买卖两边都算），记在持有月；10 / 20bps 同式。行业 ETF 与 SPY 流动性好，spreads.csv 里 XLU/XLI 3bps、SPY 0.3bps，其余行业 ETF 不在表内（表规则默认 20bps）→ 20bps 档即表内保守口径，按门只作降级标注。
- 无空头腿、无现金腿。

## 6. 频率
- 月度再平衡，月收益，ppy=12。

## 7. 窗口与分割点
- 2006-01 → 2026-11，251 个月（首个信号 2005-12 月末，需 2005-06 起的数据）；含 2008、2020、2022 熊市。
- 分割点 index 175（int(251×0.7)），留出段 2020-08 → 2026-11（76 个月）。
- 交易数口径：权重变化 >1pp 的腿次（与 2026-12-14 批次同口径）；<100 判 blocked，并改跑探索性。
- 熊市段：SPY 月末复权价回撤 ≤ −20% 的月份。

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
- 本次跑 1 个版本（发布规则原样）。敏感性（只报告）：(a) 9 行业时段用 ≥5 阈值；(b) 原脚本自称预注册的主规格 40% SPY + 60% 现金（现金记 RF）。家族累计 trials=34（catalog）。

## 15. 先验风险
- 旧窗口超额只有 +20.87pp / 10.6 年（年化 +0.48pp），Sharpe 0.966 对 0.911；非熊市月份 = SPY，alpha 只来自约 1/5 的月份 → 全窗口 alpha t 大概率远低于 3.69，甚至 <2。72% 误伤率。预计死在第一关。
- 旧窗口复现：用本机原始数据跑 overlay.py 原样，目标 +387.81% 对 +366.94%、Sharpe 0.966 对 0.911、28 次调仓。
