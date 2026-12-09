# 考察期：momentum-regime-overlay

> 状态：**进行中**（2026-12-09 开始）。`deployment`：`research_win`（没有真钱上场之前不算 deployable）。
> 流程、日志格式、判定规则见 `../README.md`；本文件只写本策略冻结的内容。

## 回测基线（v2026-09 门判 win，2026-12-09 只打标签、未重算）

- 样本：2016-02-01 → 2026-09-17；策略 +387.81% vs SPY +366.94%，超额 +20.87pp（年化超额约 +0.48pp）。
- Sharpe 0.966 vs SPY 0.911（仅 +0.055）；最大回撤 -29.66%；交易 28 笔（约 2.6 笔/年）。
- 熊市信号误伤率 72%（单次误伤不是 kill 理由，见 K1/K4 的累计口径）。
- 信号规则（主规格）：每月末算 11 个行业过去 6 个月收益；≥6 个为负 → 判熊市 regime，次月仓位 40% SPY + 60% 现金（现金收益记 0）；否则 100% SPY。**考察期只跑主规格，变体（熊市持有动量 top3 行业）不同时跑。**

## 冻结代码

- 文件：`trading-ideas/portfolio/momentum-regime-overlay/overlay.py`
- git 引用：commit `92dd877`（完整 hash `92dd8779498d5c80bbb51327b88baeb917495d5f`）+ 上述路径；该文件在工作区与 HEAD 一致（未改动）。
- 冻结内容：上述主规格信号规则、11 个行业 ETF（XLC/XLY/XLP/XLE/XLF/XLV/XLI/XLB/XLRE/XLK/XLU）、6 个月 formation、40/60 熊市仓位、收盘价执行、单边 5bps 成本。

### 开始前须做的事（数据）

仓库里无收益序列，重算须重拉 Yahoo 全量数据。`overlay.py` 读的是本机绝对路径（`~/workspace/trading-ideas/sweeps/sector-momentum/data/<T>_daily.csv` 与 `~/workspace/trading-ideas/sweeps/putwrite/SPY_full.csv`），不在仓库里——首次跑之前须重拉 Yahoo 日价并记录下载日期、行数、起止日期；数据文件本身不进仓库。纸面跑的第一个信号日为 2026-12-31（2026-12 月末信号，2027-01 执行）。

## 开始日

**2026-12-09**。纸面跑满 12 个月（至 2027-12-31）后方可判 deployable。

## kill 条件（原文，2026-12-09 写死，开始后不许改）

- **K1 — alpha 连续为负**：连续 3 个月纸面月收益低于同期 SPY 月收益（单月 alpha 为负连续 3 个月）→ kill，考察期终止。
- **K2 — 回撤超回测最大回撤**：纸面组合自 2026-12-09 起的最大回撤超过 **-29.66%**（回测最大回撤）→ kill。
- **K3 — 成交价偏离假设超阈值**：单笔成交执行价相对回测假设执行价（信号月月末收盘价）偏离 **> 20bps**，或累计 3 笔偏离 **> 10bps** → kill（执行假设失效）。
- **K4 — 累计 alpha 为负**：考察满 6 个月时累计纸面 alpha（对 SPY，年化）< **-2%** → kill；考察满 12 个月时累计纸面 alpha 年化 ≤ 0 → kill。
- **K5 — 数据中断**：连续 2 个月无法取得 11 个行业 ETF 或 SPY 的 Yahoo 日价 → 暂停（不是 kill），状态记为暂停，恢复后继续计时；中断超 6 个月 → 终止考察（不判 deployable）。

任一触发 → 考察期终止，`deployment` 保持 `research_win`，不改 verdict（考察期失败不是回测翻案）；触发原因与日期记入本文件末尾「判定结论」。

## 纸面成交日志格式

`paper_trades.csv`，表头（与 `../README.md` 一致）：

```
date,signal,action,ticker,side,quantity,exec_price,assumed_price,deviation_bps,cost_bps,slippage_bps,borrow_fee_ann_pct,portfolio_value_after,notes
```

- `signal`：`bull_regime` / `bear_regime`（月末信号原文）；`action`：`buy` / `sell` / `rebalance`（调仓月）/`hold`（无调仓的月份记一行持仓复核，不占交易笔数）。
- 执行价口径：信号月月末收盘价（与回测假设一致）；`assumed_price` 即该收盘价，`deviation_bps` 按两式之差算。
- 本策略无空头腿，`borrow_fee_ann_pct` 留空。
- 注意：回测 28 笔 / 约 10.6 年，12 个月考察期内预计只有 0–3 笔交易——考察期的意义主要是 regime 信号是否继续有效与执行能否对上，不是攒交易笔数（≥50 笔的要求只适用于日度策略）。

## 每月对账

见 `reconciliation.md`：每月一行（纸面收益 / SPY 收益 / alpha / 交易笔数 / 最大成交偏离 / 实际与假设成本 / 滑点 / 状态 / 备注），无交易的月份也记一行；另附逐笔对账小表（执行价、成本、滑点与回测假设逐笔对）。

## 复核节奏

- 每月一次：每月初复核上月（执行人 agent muse），结论写进 `reconciliation.md` 复核记录表。
- 每季度一次：核对累计纸面 alpha 与 K1/K4 累计项。
- 到期一次：纸面跑满 12 个月后，由独立复核判定 deployable（不由策略作者自判；从头重算纸面收益与对账，不 import 考察脚本）。

## deployable 判定

除 `../README.md` 的五条通用规则外，本策略另须：考察期满 12 个月时累计纸面 alpha 年化 > 0（K4 已含此条的反向），且 12 个月内熊市信号出现时执行记录完整（信号—执行—对账链条不断）。

## 判定结论

（待填：到期复核后填写；kill 触发时填写触发条款、日期与原因。）
