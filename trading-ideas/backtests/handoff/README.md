# 交接清单（handoff）

> 2026-12-09 Ying 定：删掉原「考察期」（月度 12 个月纸面跑等），改成这份交接清单。
>
> 本库只用回测判定：过了合规门（AGENT.md 合规门 v2026-12-09）就是 **research win**，不在这里设纸面跑或等待期。
>
> 小资金上线在别处做。research win 交给下一步之前，按本清单逐项核对；核对的是「交得出去」，不是再考一遍。
>
> 记录位置：`trading-ideas/backtests/handoff/<id>/HANDOFF.md`；catalog 里对应条目写 `handoff` 字段。

## 清单（每项写「过 / 不过 / 不适用」加一句依据）

1. **门结论**：catalog `verdict` 是 `win`，`gate_version` 是现行门版本；`gate.py` 的 `evaluate()` 输出（全窗口 t、留出段 alpha/t/Sharpe、10bps 压力档、FF6、N_eff）原样存在 results 文件里，路径写清。
2. **数据新鲜度**：信号所需数据的最后一期距交接日 ≤ 3 个月，且以后能按同一口径继续拿到（来源、是否付费、更新频率写清）。过不了就不交。
3. **冻结代码**：策略代码与输入数据钉在一个 git commit（写完整 hash 和路径）；信号规则另写一页人话版，人工能照着算出当期信号。
4. **独立复现**：另一个 agent 不 import 原脚本、从头重算，全窗口 alpha 年化与 t、留出段 alpha 与 t 对得上（容差：t 差 ≤ 0.1，alpha 年化差 ≤ 0.2pp）。
5. **能不能下单**：每条腿用什么工具买卖（ETF / 个股 / 期货 / 期权）；最小资金量；空头可借性与实际借券费（>5%/年或不可借 → 不交）；成本、价差假设与 `common/spreads.csv` 一致；换手率与年化成本拖累。
6. **预定 kill 条件（写死数字，给下一步用）**：
   - K1 连续 N 个月 alpha（对 SPY）为负，N 默认 3（月度）；
   - K2 自上线起最大回撤超过回测最大回撤（写出回测值）；
   - K3 单笔成交价偏离回测假设 > 20bps，或累计 3 笔偏离 > 10bps；
   - K4 实际借券费 > 5%/年，或实际换手、成本持续超过假设 2 倍；
   - K5 信号数据连续 2 个月拿不到 → 暂停，超过 6 个月 → 停。
7. **风险说明**：最大回撤、熊市段 Sharpe 对 SPY、FF6 因子暴露（`factor_tilt`）、标签（可替代 SPY / 只当组合零件）、已知警告（几选一的选择偏差、样本或数据缺口）。
8. **交接记录**：交接日期、交给哪里；catalog `handoff.status` 写 `ready`（全部核对过）/ `blocked_<原因>`（哪一项过不了）/ `handed_off`（已交出）。

## 当前状态（2026-12-10）

| 策略 | handoff.status | 卡在哪 |
|---|---|---|
| r76-smileslope | blocked_no_data | 第 2 项：OSAP 序列止于 2023-01；第 4 项：信号未经独立重建 |
| r129-shortinterest | blocked_no_data | 第 2 项：OSAP 序列止于 2025-12；第 5 项：空头可借性与实际借券费未知、散户无工具原样执行 |

momentum-regime-overlay、r3-fallen-angels、r5-cef-discount-quintile 是「旧门 win，未按现行门复核」（catalog `verdict: legacy_win`），不算 research win，不走交接清单；要交接须先按现行门重算并过门。
