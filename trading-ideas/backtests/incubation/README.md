# 考察期（incubation）

> 新门 v2026-12-09（AGENT.md，2026-12-09 生效）Gap 4 落地。
> research win 与 deployable 是两档：**research win** = 过门；**deployable** = research win + 冻结代码纸面跑 + 预定 kill 条件 + 成交对账。**没有真钱上场之前不算 deployable。**
> 本目录是考察期的唯一记录位置：`trading-ideas/backtests/incubation/<id>/`。

## 考察期流程

1. **冻结代码（开始前必须完成）。** 考察期开始前，把策略代码与输入数据钉死：写清文件路径 + git 引用（commit hash）。冻结后代码一字不动；数据重拉只许追加新数据，不许改写历史段。冻结内容与 kill 条件写进各策略的 `INCUBATION.md`，开始日之后再改 = 事后调整，考察期作废（沿用「门只在看结果之前改」的原则）。
2. **开始日。** 首批 4 个 win 的考察期开始日均为 **2026-12-09**（与新门 v2026-12-09 生效日同一天）。纸面跑从开始日的下一个信号日起算。
3. **纸面跑。** 按冻结代码的信号规则生成交易信号，用纸面账户执行并逐笔记入 `paper_trades.csv`（格式见下）。不许用事后价、不用盘中价偷跑：执行价口径须与回测假设同一口径（本目录默认：信号日收盘价；策略另有约定的，以其 `INCUBATION.md` 写明的口径为准）。
4. **每月对账。** 每月一张对账表，写进 `reconciliation.md`：纸面收益 vs 基准收益 vs 回测假设的差、每笔成交的执行价/成本/滑点与假设的逐笔对、偏离超阈值的标出并写原因。
5. **每月复核。** 执行人是 agent（muse），每月复核一次（每月初复核上月），复核结论写进 `reconciliation.md` 的复核记录表。复核只看两件事：kill 条件触发没有；对账能不能对上。
6. **到期判定 deployable。** 月度策略纸面跑满 **≥12 个月**（日度 3–6 个月且 ≥50 笔、日内 3 个月且 ≥100 笔）后，由**独立复核**判定 deployable——不由策略作者自判（沿用 recheck 脚本「不 import 主脚本、从头重算」的独立复核惯例）。判定结论写进 `INCUBATION.md`，并同步 catalog 的 `deployment` 字段。kill 条件触发或对账对不上 → 不判 deployable。
7. **kill 触发后的处理。** 任一 kill 条件触发 → 考察期立即终止，该策略不进入 deployable，`deployment` 保持 `research_win`。考察期失败**不是**回测翻案：research win 身份与 catalog verdict 不变；若要改 verdict，须单独立项、按祖父条款走。

## 纸面成交日志格式（`paper_trades.csv`）

表头（所有策略共用；无空头腿的策略 `borrow_fee_ann_pct` 留空）：

```
date,signal,action,ticker,side,quantity,exec_price,assumed_price,deviation_bps,cost_bps,slippage_bps,borrow_fee_ann_pct,portfolio_value_after,notes
```

| 列 | 含义 |
|---|---|
| `date` | 交易日期（信号执行日，`YYYY-MM-DD`） |
| `signal` | 当期信号原文（如 `bear_regime` / `long_top_quintile` / `hold`） |
| `action` | `buy` / `sell` / `rebalance` / `hold`（hold 只在月度持仓复核时记一行，不占交易笔数） |
| `ticker` | 标的（多腿策略每腿一行） |
| `side` | `long` / `short` |
| `quantity` | 数量（股数或权重变化量，须注明单位；权重口径写进 notes） |
| `exec_price` | 纸面实际成交价 |
| `assumed_price` | 回测假设的执行价（默认信号日收盘价） |
| `deviation_bps` | `(exec_price - assumed_price) / assumed_price × 10000`，保留 1 位小数 |
| `cost_bps` | 该笔实际计提的单边成本（bps；回测基准假设 5bps） |
| `slippage_bps` | 相对假设的额外滑点（bps；`deviation_bps` 中超出成本的部分，无法拆分时写 `deviation_bps` 本身并在 notes 说明） |
| `borrow_fee_ann_pct` | 空头腿年化借券费（%，无空头腿留空；门规则：>5%/年 → killed） |
| `portfolio_value_after` | 该笔成交后的纸面组合净值 |
| `notes` | 偏离原因、数据源、异常说明 |

无交易的月份也要在 `reconciliation.md` 里记一行（`交易笔数 0`），不许空月无记录。

## 每月对账（`reconciliation.md`）

每月一张表，列：月份、纸面收益、基准收益、alpha、交易笔数、最大成交偏离（bps）、实际成本（bps）、假设成本（bps）、滑点（bps）、借券费（年化%）、状态、备注。另附逐笔对账小表：每笔成交的执行价/成本/滑点与回测假设逐笔对，偏离超阈值的行标出并写原因。**成交对账要求：纸面成交 vs 回测假设的执行价、成本、滑点逐笔对，不许只对月度汇总数。** 对不上的月份要在备注里写清差额来源（执行价偏离 / 成本假设 / 滑点 / 数据问题），差额无法解释的月份记为「对账未通过」，复核时处理。

## 复核节奏

- 每月一次：每月初复核上月（执行人 agent muse）。
- 每季度一次：核对累计纸面 alpha 与 kill 条件累计项（如连续负 alpha 月数、累计回撤）。
- 到期一次：纸面跑满最低时长后，独立复核判定 deployable（见上 §6）。
- 复核记录表：`reconciliation.md` 末尾，列：复核日期、复核人、结论、备注。

## deployable 判定规则

同时满足以下全部，才可判 deployable：

1. 纸面跑满最低时长（月度 ≥12 个月；日度 3–6 个月且 ≥50 笔；日内 3 个月且 ≥100 笔）。
2. 考察期内任一 kill 条件均未触发（kill 条件原文见各策略 `INCUBATION.md`，开始前已写死）。
3. 每月对账全部通过（无「对账未通过」的月份；有则须先解释并通过复核）。
4. 考察期满时累计纸面 alpha > 0（对策略的经济基准；月度策略另看 alpha t，须在 `INCUBATION.md` 写明）。
5. 独立复核通过（复核人不参与该策略的考察执行；从头重算纸面收益与对账，不 import 考察脚本）。

任一不满足 → 不判 deployable，`deployment` 保持 `research_win`，并在 `INCUBATION.md` 写明卡在哪一条。

## kill 条件模板（各策略在 `INCUBATION.md` 里实例化，数字须具体）

考察期开始前必须把以下五类 kill 条件逐条写死（数字按各策略回测数字填，不许写空话）：

- **K1 — alpha 连续为负**：连续 N 个月纸面 alpha（对策略的经济基准，月度口径）为负 → kill。N 默认 3（月度策略）；策略另有约定的写明。
- **K2 — 回撤超回测最大回撤**：纸面组合自考察开始日的最大回撤超过回测最大回撤（写清回测值，如 `-29.66%`）→ kill。
- **K3 — 成交价偏离假设超阈值**：单笔成交执行价相对回测假设执行价偏离 > 20bps，或累计 3 笔偏离 > 10bps → kill（执行假设失效）。
- **K4 — 成本/借券假设被突破**：空头腿实际借券费年化 > 5% → kill（门规则）；实际换手超过回测假设 2 倍，或实际成本持续高于假设 2 倍 → kill。
- **K5 — 数据中断**：连续 2 个月无法取得信号所需数据 → 暂停（不是 kill）；中断超 6 个月 → 终止考察（不判 deployable）。暂停期间不计入考察时长。

## 目录结构

```
trading-ideas/backtests/incubation/
  README.md                        # 本文件：流程、格式、判定规则、kill 模板
  <id>/
    INCUBATION.md                  # 冻结代码、开始日、kill 条件原文、复核节奏、判定结论
    paper_trades.csv               # 纸面成交日志（表头模板 + 逐笔记录）
    reconciliation.md              # 月度对账表 + 逐笔对账 + 复核记录
```

## 首批 4 个 win 的考察期状态（2026-12-09）

| 策略 | 状态 | 说明 |
|---|---|---|
| momentum-regime-overlay | 进行中 | 2026-12-09 开始；数据须重拉 Yahoo（仓库里无收益序列） |
| r3-fallen-angels | 进行中（待决问题未解） | 2026-12-09 开始；仅 1 笔交易，按现行窗口规则应判 blocked，豁免问题待决（见该策略 INCUBATION.md） |
| r5-cef-discount-quintile | 进行中（前置验证阶段） | 2026-12-09 开始；重建脚本须先验证能复现笔记数字，验证通过后纸面交易才能开始 |
| r76-smileslope | 无法有效考察 | OSAP 序列止于 2023-01，2023 后无数据；kill 条件已冻结，待数据重启 |

`deployment` 字段：4 个 win 目前全部是 `research_win`，没有一个是 deployable。
