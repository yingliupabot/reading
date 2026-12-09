# 交接清单：r76-smileslope

> 状态：**blocked_no_data**（2026-12-09）。清单条目见 `../README.md`。
> 本文件取代原 `incubation/r76-smileslope/INCUBATION.md`（考察期 2026-12-09 删除，Ying 定）；冻结代码与 kill 条件的数字从原文件沿用。

1. **门结论：过。** verdict win，gate_version v2026-12-09；全窗口 t_gate 6.34（门 3.69，N_eff=450），留出段（70/30，62 个月）alpha 年化 +8.73%、t 2.36、Sharpe 1.00；10bps 压力档 t 5.58 过；FF6 alpha t 5.99，factor_tilt=false。重算记录：`backtests/2026-12-09-gate-recheck/RECHECK_NOTES.md`。
2. **数据新鲜度：不过。** 输入是 OSAP 发布的多空月收益序列，止于 2023-01，距今近 4 年；后续数据要么等 OSAP 更新，要么订阅 OptionMetrics 自建信号（付费，须 Ying 定）。
3. **冻结代码：过。** 输入序列 `trading-ideas/options/smileslope/equity_monthly.csv`，commit `92dd8779498d5c80bbb51327b88baeb917495d5f`；重算脚本 `backtests/2026-12-09-gate-recheck/recheck_r76_r104.py`。人话版信号规则：待补。
4. **独立复现：不过。** 收益序列直接取自 OSAP，信号本身没有在本库独立重建过。
5. **能不能下单：未核。** 个股期权 IV 曲面截面信号，双腿个股多空、月度全仓轮动；空头腿只按 GC 下限 0.5%/年扣借券费，实际借券费未核（小盘、高波动股可能远高于下限）。
6. **预定 kill 条件（沿用原文件数字）：** K1 连续 3 个月 alpha（对 SPY）为负；K2 最大回撤超过 -11.80%；K3 单笔偏离 > 20bps 或累计 3 笔 > 10bps；K4 借券费 > 5%/年，> 1%/年先降级复核；K5 数据中断 2 个月暂停、超过 6 个月停。
7. **风险说明：** 回测最大回撤 -11.80%；熊市段 Sharpe 1.92 对 SPY -0.46；标签「可替代 SPY」；警告：OSAP 212 个组合里挑出的第 1 名（选择偏差）、2023 后无数据、信号未经独立重建。
8. **交接记录：** 未交接。先解决第 2、4 项。
