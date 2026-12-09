```yaml
---
id: r125-month-boundary-stock-bond-overlay
batch: 3
date_frozen: 2026-12-09
gate_version: v2026-12-09
family: month-boundary-flows
relatives: [r3-bond-monthend-extension, r3-monthend-rebalance-reversal, r6-tom-spy, r8-tom-fill-tlt]
frequency: daily
window_start: 2006-12-01
window_end: 2026-12-08
split_ratio: 0.8
split_index: int(0.8 * 交易日数)（代码算出后写进 results）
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

冻结时间：2026-12-09 太平洋时间约 05:10，跑本条任何回测之前（claude，第二轮）。本批独立成文件；写这份时已看过 r123/r124 的结果，但它们与本条无关，不引用。

## 1. 来源
- Beyond Passive（Substack）"Two Calendar Effects at the Month Boundary"，https://beyondpassive.substack.com/p/two-calendar-effects-at-the-month 。两种效应：TLT 月末最后 5 个交易日上涨；月初前 15 个交易日股债谁领先，月末/次月初反向（再平衡流）。原文样本 2002-08→2025-06（273 个月），每个 sleeve 占 20% 资金，4 个候选 sleeve 用置换检验挑出 3 个（BOM 多 VTI p=0.068 被剔）。
- 候选数：4 个 sleeve 挑 3 个（另有 Version A/B 两种仓位）；本条只测 Version A，不测 B（B 只是同比例缩半，alpha t 不变）。
- 亲戚：r3-bond-monthend-extension（月末最后 2 天持 IEF，旧门 killed：毛效应真实、2015 年后衰减、按 Sharpe 比被现金拖累死）；r3-monthend-rebalance-reversal（SPY vs IEF 当月赢家月末做空/次月反手，killed）。本条差别：(1) TLT 而不是 IEF，窗口 5 天；(2) 三个 sleeve 组合，股票腿只在债券领先的月份做多；(3) 新门按 alpha t 判，不再因空仓日的现金拖累判死——旧条目死因里「装不满一年」在新门下不再直接致死，所以值得在新门下重测这一家族的组合版。

## 2. 亲戚 / 家族
- 家族 month-boundary-flows：月末/月初再平衡与指数 extension 流。已试：r3-bond-monthend-extension、r3-monthend-rebalance-reversal、r6-tom-spy、r8-tom-fill-tlt、r62b，全部 killed（旧门）。本条为该家族在 v2026-12-09 门下第一个版本。

## 3. Universe 与数据源版本
- TLT（债券腿）、SPY（股票腿，原文用 VTI；本库数据无 VTI，事先写死用 SPY 代替，相关性 >0.99）。价格 = Johnbrick123/sp500-data prices.parquet adj_close（2026-12-09 下载，至 2026-12-08）。

## 4. 信号定义
- 交易日按 SPY 日历。每月：D = 最后一个交易日；E = D−5（倒数第 6 个交易日）。
- 领先比较：从上月最后一个交易日收盘起，到本月第 15 个交易日收盘（若 E 早于第 15 个交易日，则到 E 收盘为止），SPY 累计收益 vs TLT 累计收益。S>B：SPY 高；B>S：TLT 高（相等记 B>S）。
- Sleeve 1（EOM 多 TLT，无条件）：E 收盘买 +0.20 TLT，D 收盘平仓（吃 D−4…D 五天收益）。
- Sleeve 2（EOM 多股票，仅 B>S）：E 收盘买 +0.20 SPY，D 收盘平仓。
- Sleeve 3（BOM 空 TLT，仅 S>B）：D 收盘卖空 −0.20 TLT，下月第 5 个交易日收盘平仓。
- 其余资金是现金，收 RF；卖空所得不计息。

## 5. 执行 / 成本 / 借券
- 收盘定仓、收盘成交。成本单边 5bps × Σ|Δw|。TLT/SPY 价差按 spreads.csv（≤5bps）。
- TLT 空头腿借券费按 GC 下限 0.5%/年，持空日逐日计提（TLT 是 GC 级 ETF，费率假设值）。

## 6. 频率
- 日度收益（ppy=252），每月 2–3 次调仓。

## 7. 窗口与分割点
- 2006-12-01→2026-12-08，80/20，split = int(0.8 × N)。原文样本到 2025-06，本窗口全段与原文重叠；只有 2025-07 以后算原文样本外，写进局限。

## 8. 阈值
- 现行门：N_eff=450，门槛 3.69；留出段 alpha>0、t≥1.0、Sharpe>0；10bps 硬门。

## 9. 回归设定
- 策略超额 = alpha + beta × SPY 超额（日度）；占用本金（现金收 RF），self_financing=False。RF 同 r123。

## 10. 试验账本
- 本批 1 个版本（Version A）。原文 4 选 3 sleeve + 2 种仓位，记进 notes。

## 11. Walk-forward
- 只报告：分年合计收益与每个 sleeve 单独的 alpha t（诊断，不进判定）。

## 12. 因子回归
- 只有 win/provisional 才找 FF 日度因子副本做 FF 回归。

## 13. 成本压力测试
- 5/10/20bps 三档。

## 14. 救援规则
- 若 killed：一次救援 r125b = 去掉被判死原因最可能所在的空头腿，只留 Sleeve 1 + Sleeve 2（两条多头腿，无借券），其余同。不改窗口和参数。

## 15. 先验风险
- 最可能死在第一关或留出段：r3 已发现月末债券效应 2015 年后衰减到不显著；股票条件腿与 r3 再平衡反转同类，旧测试反转腿不存在。成本：每月最多约 1.2 单位换手，年拖累约 0.7%，相对 20% sleeve 的毛收益不小。
