# 新门 v2026-12-09 祖父条款执行：r76 / r104 重算记录

> 位置：`trading-ideas/backtests/2026-12-09-gate-recheck/`
> 新门文本冻结于 repo 根目录 `AGENT.md` L16–34（v2026-12-09，2026-12-09 生效）。
> 本文件先写改版说明（§1），再动手重算（§2 起）；顺序不能反——门先冻、影响先讲清，重算结果不得反过来塑造门。
> 执行人：muse。日期：2026-12-09。**不推、不 commit，改动只留本地工作区。**

---

## §1 改版说明：新门对现 5 个 win 的预期影响（重算前写就）

### 1.1 新门相对旧门收紧的三处，直接决定 win 的生死

| 收紧点 | 旧门 | 新门 v2026-12-09 | 影响 |
|---|---|---|---|
| 全窗口 t 门槛 | t ≥ 3.0（v2026-12-08） | t ≥ max(3.0, Bonferroni 单侧 N_eff)；N_eff=450 时门槛 **3.69** | t 在 3.0–3.69 之间的条目由 win 降为 provisional |
| 留出段 | alpha 点估计 > 0 即可（v2026-12-08） | alpha > 0 **且** alpha t ≥ 1.0 **且** 留出段 Sharpe > 0，三项任一不过判 killed | 留出段 alpha 接近 0 的条目直接死 |
| 切分比例（月度） | 80/20 | **70/30**（取整一律 `int()` 向下取整） | 留出段变长（r76：41→62 个月；r104：46→68 个月），留出段数字全部重算，旧留出段数字作废 |
| 成本 | 基准单边 5bps，无压力测试 | **10bps 单边压力测试是硬门**（不过判 killed）；20bps 不过只降级标注；空头腿扣借券费（GC 下限 0.5%/年） | 多空策略（r76）多一笔借券成本；高换手策略承压 |
| FF 二次验证 | 无 | FF5+Mom alpha t < 2.0 → `factor_tilt=true`，强制标签「只当组合零件」；留出段 FF alpha 只报告 | 可能降级「可替代 SPY」标签，不单独杀 |
| DSR / SPA / PBO | 无 | DSR ≥ 0.95、SPA p < 0.05 为报告目标；PBO 仅报告、不进判定（矩阵未攒够） | 本次重算三项均记 null + 原因，不进 verdict |

### 1.2 r104-adaptive-asset-allocation：预期会掉 win

r104 是现 5 个 win 里唯一按 v2026-12-08 新门判的（2026-12-08，t=3.11、留出段 alpha 年化 +0.02%、t=0.006），新门下三处同时告急：

1. **全窗口 t 不够 Bonferroni 门。** t=3.11（t_ols 3.11、t_nw 3.11），N_eff=450 时门槛 3.69，差 0.58。即使不计其他项，仅此一条就由 win 降为 provisional（3.0 ≤ t < 3.69）。
2. **留出段在旧切分下已不过新留出段硬门。** 旧 80/20 留出段（46 个月）alpha 年化仅 +0.02%，t=0.006，远低于 t ≥ 1.0 的要求。按新门，留出段任一不过判 killed——这比 provisional 更重：**r104 的预期 verdict 是 killed（fail），不是 provisional**。但注意：新切分是 70/30，留出段变成 68 个月（2021-04→2026-11），留出段 alpha/t 必须重算后才能定死因；旧 46 个月留出段的数字不能直接当新留出段的死因。
3. **来源方 DSR 0.90 < 0.95。** 这是 quant-100 来源仓库自算的 DSR（100 次试验），不是本库算的；新门下 DSR 仅报告、不进判定，所以它不是死因，但它是同一结论的旁证：r104 的 alpha 在多重检验下站不住。

预期 verdict：**killed**。死因预计写：全窗口 t=3.11 < 3.69（N_eff=450）且留出段 alpha t 远低于 1.0。重算后以实测数字为准；若 70/30 留出段 t 意外 ≥ 1.0 且 Sharpe > 0，则 verdict 为 provisional（t 在 3.0–3.69 之间），不是 win——win 的两条路都已被堵死一条以上，这一点重算前就已确定。

### 1.3 r76-smileslope：有希望保住，但三个风险点

r76 按 v2026-10-31 旧门（SPY+0.5）判 win（2026-12-05），旧门下留出段仅过 +0.016（Sharpe 1.181 对门 1.165），是 5 个 win 里旧门裕度最薄的一条。新门下：

1. **全窗口 t 有较大裕度。** `test_gate.py` 的 r76 锚定（rf=0 复现）t_ols=7.07、t_nw=6.66，远高于 3.69。扣 RF 后 t 会略有变化，但从 7.07 掉到 3.69 以下的可能性很小。Gate 1 预期过。
2. **留出段是主要风险点。** 旧 80/20 留出段（41 个月）Sharpe 仅过 +0.016，统计上与不过无区别；新门留出段改 70/30（62 个月）、改看 alpha t ≥ 1.0 且 Sharpe > 0。`test_gate.py` 锚定在旧 80/20 切分下留出段 alpha 年化 11.64%、t=2.15——若 70/30 切分下留出段 alpha t 仍 ≥ 1.0 且 Sharpe > 0，则第二关过；若掉到 1.0 以下则判 killed。**这是 r76 生死未定的唯一一关，重算前不预判。**
3. **成本与 FF 是降级风险，不是生死风险。** r76 是零成本多空：双腿每月全仓轮动，基准成本 10bp/月（单边 5bps×2 腿）；10bps 单边压力测试即 20bp/月，20bps 单边即 40bp/月。旧笔记已写「20bp/月成本下留出段 Sharpe 1.057 即不过门」——那是旧 Sharpe 门的表述；新门下 10bps 档不过判 killed、20bps 档不过只降级标注，须按新规则重测两档。另空头腿须按 GC 下限 0.5%/年扣借券费（旧回测未建模），即 0.5%/12 ≈ 4.17bp/月（按空头名义 1.0 计），对 t 的影响预计很小，但须如实计入并报告。FF6 回归结果未知：SmileSlope 是期权曲面截面信号，若 FF alpha t < 2.0 则 `factor_tilt=true`、标签强制「只当组合零件」，tier 本身不变。

预期 verdict：**win 或 killed，取决于 70/30 留出段 alpha t 是否 ≥ 1.0**；若保住 win，须看 FF 与成本两档定标签与降级标注。

### 1.4 其余 3 个 2026-09 的 win：只打标签 + 附注，不重算

momentum-regime-overlay、r3-fallen-angels、r5-cef-discount-quintile 按 v2026-09 LESSONS 硬门判 win（2026-09-18/25），本次不重算，理由逐条写进 catalog notes 附注：

- **momentum-regime-overlay**：仓库里无收益序列（只有分段汇总），重算须重拉 Yahoo 全量重跑；且 28 笔交易、Sharpe 仅比 SPY 高 +0.055，新门下的 alpha t 大概率不过 3——重算投入与预期收益不成比例，先打标签。
- **r3-fallen-angels**：收益序列有（`daily_equity.csv` 可推导日收益），但基准是 HYG 不是 SPY、且只有 1 笔交易（buy-hold），按现行窗口规则交易数 <100 应判 blocked——重算前须先定 buy-hold 类条目是否豁免交易数下限；不等这个决策，重算无意义。
- **r5-cef-discount-quintile**：最难。原始脚本从未进仓库，重建的 `backtest.py` 还没在真实数据上跑过，引用的 `sweeps/marathon/…/equity_monthly.csv` 不在仓库里；须重拉 CEFConnect 数据、先验证重建脚本能复现笔记数字（cumret 5.4863 / Sharpe 0.9884），再跑新门——数天工作量，且复现未必对得上。

三条只加 `gate_version` 标签（已填 `v2026-09`）与 notes 附注一句话（为什么现在不重算、重算需要什么），verdict / status / 数字一字不动。此后任何新门版本发布，旧 win 只打标签、不自动重算（AGENT.md 祖父条款已冻结）。

### 1.5 N_eff 的取值（两条重算共用）

**N_eff = 450，Bonferroni 单侧 5% 门槛 3.69。** 理由：新门过渡期用语义家族数近似 N_eff；全库约 450 条试验按「同来源、同数据、同一类信号聚为一个家族」划分，家族数 ≈450（AGENT.md 与 PLAN §1.2 的冻结口径），即每条试验近似自成一个家族。r76 与 r104 同属一个库的试验，N_eff 取同一个库级数值，不按各自家族内计数另取。

本地家族计数仅作上下文、不进 verdict：r76 所在的 options-volatility 家族，来源 OSAP 全猎场共筛 212 个组合（本条是 top-1），若只计该家族内试验 N=212，门槛为 3.48；r104 所在的 gtaa-allocation 家族，来源 quant-100 仓库共 100 条规则，若只计该家族 N=100，门槛为 3.29。两条在任一口径下结论不变（r104 的 t=3.11 低于 3.29 与 3.69；r76 的 t≈7 高于两者），故 verdict 不依赖 N_eff 在 100–450 之间的取法；这一点重算记录里会用实测 t 复核。

### 1.6 本次重算的方法口径（冻结在重算前）

- **切分**：月度 70/30，`split_index = int(0.7 * n)` 向下取整。r76：n=205 → split=143，留出段 62 个月（2017-12→2023-01）；r104：n=226 → split=158，留出段 68 个月（2021-04→2026-11）。
- **回归**：策略收益与 SPY 收益都先减月度 RF（Ken French 月度 RF 列），再回归；t 取 min(OLS, NW)，NW 滞后 `floor(4×(T/100)^(2/9))`。r76 是零成本多空，`self_financing=True`（策略一侧不扣 RF，只扣 SPY 一侧）。
- **RF 与因子**：`common/factors.py` 月度版（`load_factors("M")`），Dartmouth 官网直下；月度文件滞后约 1 个月（2026-12-09 拉取时止于 2026-10），文件之后用 last-value 补并报补值期数。r76 窗口止于 2023-01，无补值；r104 窗口止于 2026-11，预计补 1 期（2026-11）。
- **FF6**：`gate.alpha_test_ff6` 经 `evaluate(ff_factors=...)`，市场因子用 Mkt-RF；FF alpha t < 2.0 → `factor_tilt=true`；留出段 FF alpha 只报告。
- **成本**：基准单边 5bps（已 baked 进收益序列）；压力测试 10bps / 20bps 单边。r76：引擎是 flat 成本模型（每月扣 10bp = 单边 5bps×双腿），压力档按同一模型扣 20bp/月、40bp/月；另空头腿按 GC 下限 0.5%/年扣借券费（0.5%/12/月，空头名义 1.0）。r104：引擎按 `|Δw|` 收费，用 `weights_r104.csv` 的逐月 `|Δw|` 精确重算各档（`r_c = r_5 − (c−5bps)×|Δw|`），不重跑价格引擎（0343 轮 `run_cost_tiers` 的 `build_fn` 机制与此等价；0343 轮 `_work/` 面板缓存不在仓库里，价格重跑不可行，逐月 `|Δw|` 调整在引擎成本模型下是精确的，不是估算）。
- **换手与拖累**：r76 按引擎 flat 模型推导 `turnover_per_year=24`（双腿每月全仓轮动，每月 `Σ|Δw|=2`）；r104 用 `weights_r104.csv` 实测 `mean|Δw|×12`。`cost_drag_bps_per_year = turnover_per_year × cost_bps`。
- **DSR / SPA / PBO**：记 null。原因：试验收益矩阵尚未攒够（历史 391 个 results JSON 无一含收益序列；本次只新存 r76/r104 两条 `returns_*.csv`，矩阵须从今往后攒）。新门下三项仅报告、不进判定，null 不影响 verdict。
- **历史脚本不动**：`backtest_r104.py:77` 的 `split = int(0.8*n)` 与 `backtest_r76.py` 的旧切分是历史脚本，不改；重算用本目录的独立脚本 `recheck_r76_r104.py` 调新 `gate.evaluate()`。

---

## §2 重算结果（2026-12-09 实测）

执行：`recheck_r76_r104.py`（本目录），`gate.evaluate()`，N_eff=450（Bonferroni 门槛 3.69），月度 70/30。
因子：Ken French 月度 FF5+Mom，Dartmouth 直下，last_date=2026-10-01。`test_gate.py` 全过（见 §5）。

### 2.1 r76-smileslope：win（保住）

| 指标 | 实测 | 门 | 结论 |
|---|---|---|---|
| 全窗口 alpha t_ols / t_nw / t_gate | 6.70 / 6.34 / **6.34** | ≥ 3.69（N_eff=450） | 过，裕度 +2.65 |
| 全窗口 alpha 年化 / beta / corr | +10.09% / −0.07 / −0.18 | — | — |
| 留出段（62 个月，2017-12→2023-01）alpha 年化 | **+8.73%** | > 0 | 过 |
| 留出段 alpha t | **2.36**（t_ols 2.36 / t_nw 2.38） | ≥ 1.0 | 过 |
| 留出段 Sharpe | **1.00**（SPY 0.64） | > 0 | 过 |
| FF6 alpha 年化 / t | +8.86% / **5.99**（t_ols 5.99 / t_nw 6.53） | t < 2.0 为 tilt | 不 tilt（`factor_tilt=false`）；最大 beta RMW +0.33 |
| 留出段 FF alpha 年化 / t | +8.23% / 2.44 | 只报告 | — |
| 标签 | **可替代 SPY**（全窗口 Sharpe 1.51 ≥ SPY 0.65+0.2；熊市段 1.92 ≥ SPY −0.46） | — | — |
| 成本三档 tier | 5bps win / 10bps win（t=5.58，留出段 t=2.04）/ 20bps win（t=4.08，留出段 t=1.39） | 10bps 硬门 | **三档均过** |
| NW 敏感性 | Andrews t=6.30、QS t=6.26、预白化 t=6.24、block bootstrap p=0.005 | 只报告 | 与判定 t 一致，无冲突 |
| DSR / SPA / PBO | null | 仅报告 | 矩阵未攒够（见 §1.6） |
| 换手 / 成本拖累 | turnover 24/年；拖累 120bp/年（5bps）、240（10bps）、480（20bps） | — | 含空头腿 GC 借券费 0.5%/年（≈4.17bp/月，各档同扣） |

分段 Sharpe（rf=0，对 SPY）：筛选段 1.93/0.67、留出段 1.00/0.64、全窗口 1.51/0.65、熊市段 1.92/−0.46、非熊市段 1.45/0.98。
交叉核对：rf=0 复现 t_ols=7.07，与 `test_gate.py` 锚定一致；RF 补值 0 期、因子补值 0 期。
旧门留出段「仅过 +0.016」的薄裕度在新门下不存在了：70/30 留出段（62 个月）alpha t=2.36、Sharpe 1.00，裕度扎实。
但旧保留意见仍有效：OSAP 序列止于 2023-01（2023–2026 无数据）、212 选 1 的选择偏差、信号未经独立重建——win 保住不等于这些警告消失。

**最终 tier：win。** catalog 里 verdict/status 不变，补新门数字（见 §3）。

### 2.2 r104-adaptive-asset-allocation：killed（掉出 win）

| 指标 | 实测 | 门 | 结论 |
|---|---|---|---|
| 全窗口 alpha t_ols / t_nw / t_gate | 3.12 / 3.12 / **3.12** | ≥ 3.69（N_eff=450） | **不过，差 0.57**（3.0 ≤ t < 3.69 本应记 provisional，但留出段先判 killed，见下） |
| 全窗口 alpha 年化 / beta / corr | +5.81% / 0.27 / 0.47 | — | — |
| 留出段（68 个月，2021-04→2026-11）alpha 年化 | **−0.01%** | > 0 | **不过（死因一）** |
| 留出段 alpha t | **−0.00** | ≥ 1.0 | **不过（死因二，与死因一同一关）** |
| 留出段 Sharpe | 0.79（SPY 0.88） | > 0 | 过（但留出段三项须全过） |
| FF6 alpha 年化 / t | +5.30% / **2.77**（t_ols 2.77 / t_nw 2.88） | t < 2.0 为 tilt | 不 tilt（`factor_tilt=false`）；留出段 FF alpha −0.16%、t=−0.05（只报告） |
| 标签 | 全窗口 Sharpe 1.13 ≥ SPY 0.77+0.2 且熊市段 0.85 ≥ SPY −0.65 →「可替代 SPY」 | — | 标签仍满足，但 tier 已 killed，标签不再有 win 意义 |
| 成本三档 tier | 5bps killed / 10bps killed（t=2.85）/ 20bps killed（t=2.32，标签亦降为「只当组合零件」） | 10bps 硬门 | 成本档全不过，但死因在留出段与 t 门槛，不在成本 |
| NW 敏感性 | Andrews t=3.05、QS t=3.05、预白化 t=3.09、block bootstrap p=0.005 | 只报告 | 与判定 t 一致，无冲突 |
| DSR / SPA / PBO | null | 仅报告 | 矩阵未攒够；来源方自算 DSR（100 次试验）0.90 未过 0.95，仅作旁证 |
| 换手 / 成本拖累 | turnover 9.33/年（mean\|Δw\|=0.7779×12）；拖累 46.7bp/年（5bps）、93.3（10bps）、186.7（20bps） | — | — |

分段 Sharpe（rf=0，对 SPY）：筛选段 1.30/0.72、留出段 0.79/0.88、全窗口 1.13/0.77、熊市段 0.85/−0.65、非熊市段 1.21/1.22。
交叉核对：旧 80/20 切分（split=180）重跑得 t_ols=3.12、留出段 alpha +0.05%、t=0.014，对照 `results_r104.json` 的 3.11/+0.02%/0.006——差异来自 RF 口径（日度复利改为月度 RF 列），属口径差，量级一致。
RF/因子补值：factors.py 口径计 2 期（2026-10 与 2026-11）；其中 2026-10 用的是该月已公布的值，真正 last-value 补的只有 2026-11 一期（见重算脚本注记）。

**死因（按 gate.evaluate 的判定顺序写）：留出段 alpha 年化 −0.01% 不为正（t=−0.00），且全窗口 t=3.12 < Bonferroni 门槛 3.69（N_eff=450，差 0.57）。两关各死一次：留出段关直接判 killed；即使留出段过了，t 在 3.0–3.69 之间也只能记 provisional，不可能是 win。**
机制诊断：2021-04 之后的 68 个月里策略相对 SPY 的超额 alpha 已归零——与 catalog 旧注记的「OOS Sharpe 从 1.23（2008–2016）衰到 0.70（2017–2026）」同一趋势的延续；低 beta（0.27）的风险调整 alpha 在新留出段里不再存在。

**最终 tier：killed。** catalog 里 verdict 改为 fail、status 改为 killed，`deployment` 改为 null（见 §3）。

### 2.3 两条重算的共同说明

- N_eff=450 的取法不影响任一条的 verdict：r76 的 t=6.34 高于 3.69 与本地口径门槛 3.48（N=212）两者；r104 的 t=3.12 低于 3.69 与本地口径门槛 3.29（N=100）两者。
- 旧留出段数字全部作废：r76 旧 41 个月留出段（Sharpe 1.181 对门 1.165，仅过 +0.016）与 r104 旧 46 个月留出段（alpha +0.02%、t=0.006）都是 80/20 切分下的数，新门 70/30 切分下的留出段已重算，见上表。

---

## §3 catalog.json 的改动（2026-12-09 落地）

写盘格式与原文件一致（`indent=1` + 换行，round-trip 验证相同）；只改 5 条 win，其余 447 条逐键比对无差异。
改后计数：verdict win 5→**4**、fail 363→364；status published 14→**13**、killed 365→366；总数仍 452。

- **r76-smileslope（仍为 win）**：`gate_version` v2026-10-31→v2026-12-09；`date_updated`→2026-12-09；result 补
  `alpha_t`=6.34、`holdout_t`=2.36、`holdout_sharpe`=1.003、`ff_alpha_ann`=0.0886、`ff_alpha_t`=5.99、
  `factor_tilt`=false、`cost_stress_tier`="win"、`turnover_per_year`=24.0、
  `cost_drag_bps_per_year`=120.0、`segments`（新 70/30 切分：筛选段 143 个月 Sharpe 1.933/0.665、
  留出段 62 个月 1.003/0.636、全窗口 1.514/0.651、熊市段 1.920/−0.463、非熊市段 1.450/0.975）；
  dsr/spa_p/pbo 保持 null；notes 开头加重算记录（旧 80/20 数字已作废的声明在内）；
  `deployment` 保持 research_win。`ready_to_trade`/`trade_role`/`key_flaw` 未动——其
  中 trade_role/key_flaw 仍引旧门"留出段仅过 +0.016"，现为历史表述（见 §4 的新问题）。
- **r104-adaptive-asset-allocation（win→killed）**：`verdict` win→fail、`status` published→killed、
  `ready_to_trade`/`trade_role`/`key_flaw`→null（与全库 killed 条目惯例一致：365 条 killed 里
  358 条 ready_to_trade 为 null、0 条有 trade_role/key_flaw；死因见 notes 开头重算记录）、
  `deployment` research_win→null、`gate_version` v2026-12-08→v2026-12-09、`date_updated`→2026-12-09；
  result 补 `alpha_t`=3.12、`holdout_t`=−0.005、`holdout_sharpe`=0.794、`ff_alpha_ann`=0.0530、
  `ff_alpha_t`=2.77、`factor_tilt`=false、`cost_stress_tier`="killed"、`turnover_per_year`=9.33、
  `cost_drag_bps_per_year`=46.7、`segments`（新 70/30 切分：筛选段 158 个月 1.302/0.723、
  留出段 68 个月 0.794/0.879、全窗口 1.127/0.770、熊市段 0.849/−0.645、非熊市段 1.210/1.223）；
  dsr/spa_p/pbo 保持 null；notes 开头加重算记录（含死因与机制诊断）。
- **3 条 2026-09 win（只加附注）**：momentum-regime-overlay、r3-fallen-angels、r5-cef-discount-quintile
  各在 notes 末尾加一句话（为什么现在不重算、重算需要什么、此后新门只打标签不自动重算）；
  `gate_version` 本就已填 v2026-09，不动；verdict/status/数字一字不动；`date_updated`→2026-12-09
 （按 AGENT.md updated_by 规则：改 notes 即更新）。

---

## §4 实施中发现的 PLAN 没覆盖的新问题

1. **r76 的 `trade_role`/`key_flaw` 仍引旧门数字。** r76 保住 win 后，catalog 的 `trade_role`
   （"留出段只过门 +0.016"）与 `key_flaw`（"留出段成本后 Sharpe 1.181 对门 1.165，仅过 +0.016；
   20bp 成本下留出段即不过门"）仍是旧 80/20 Sharpe 门的表述；新门下留出段 alpha t=2.36、成本三档
   均过，"20bp 成本下留出段即不过门"已不成立。本次按任务范围未动这两字段（任务只让 r104 联动改），
   但它们现在是 catalog 里唯一仍在引用已作废旧门数字的结构化字段——建议后续单独立项同步，
   或在重算记录里已声明的前提下接受为历史表述。
2. **`factors.py` 的月度补值计数口径有 artefact。** `factors_for_periods` 对月度文件按期尾日期
   与文件末行（当月 1 日）比较：r104 的 2026-10 一期被计为"补值"，但用的其实是该月已公布的因子值；
   真正 last-value 补的只有 2026-11 一期。重算记录里已写明，`rf_periods_filled`=2 的数字本身没错
   （与旧 `results_r104.json` 的补值 2 期恰好一致），但含义不同——后续若有人直接拿 `filled` 当
   "缺失期数"读会误读 1 期。建议 `factors.py` 的月度分支按（年，月）比较再计 filled。
3. **r104 的 20bps 档标签翻转只差 0.002。** 20bps 档全窗口 Sharpe 0.968 vs SPY 0.770+0.2=0.970，
   差 0.002 使标签由「可替代 SPY」变为「只当组合零件」。tier 已是 killed，标签翻转无判定意义，
   但说明 Sharpe 标签在边界处极敏感——与"标签不影响过不过"的定位一致，记录在此备查。
4. **LESSONS.md §8 的"四个里最高"与 catalog 早已一致，但 LESSONS 之前写的是"三个里最高"。**
   catalog 里 r5 的 `ready_to_trade` 本就已是"四个里最高"，LESSONS.md §8 仍写"三个里最高"——
   是 LESSONS 滞后，不是本次改版造成的。本次已同步为"四个里最高"。
5. **digest §0 快照与 §5 L237 的 win 数在 cron 下次运行前会暂时不一致。** 快照表仍写 win 5
   （cron 的活，本次按任务未动），而 §3 与 §5 追加的记录已写 win 4 条、r104 已降级；L237 的
   "4 条 win 各自带警告"恰好又与新计数一致。下次 cron 跑 `update-daily-digest.py` 时快照会
   自动对上 4，但 cron 的 `pub_verdict` 只数 win/fail/inconclusive/null 四档——r104 由 win
   变 fail 仍在四档内，不会静默漏数；`TOP5_DETAIL` 与卡片文本的旧门数字（r82 0.412、r49b 0.197）
   仍待 top5 重核时再改（本次按任务未动）。

