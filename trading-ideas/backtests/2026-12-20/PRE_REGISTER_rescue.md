---
id: r697b
batch: rescue
date_frozen: 2026-12-20
gate_version: v2026-12-09
family: qs-spy-dip-union
relatives: [r697, r196-quant100-033-ibs-spy]
frequency: daily
window_start: 2006-01-01
split_ratio: 0.8
split_rule: int
alpha_t_win: 3.69
n_eff: 450
bonferroni_threshold: 3.69
holdout_t_min: 1.0
cost_base_bps: 5
cost_stress_bps: 10
min_trades: 100
---

# PRE_REGISTER rescue — r697b（2026-12-20）
r697 突破日 IBS 弱收盘 t=2.51（候选区）、留出 t=2.13，但 10bps 档 t=1.91<2 死硬门。
死因诊断：出场「收盘>昨日高」触发太快，平均持有约 3-4 日，腿次 242、换手约 11.6/年，
成本拖累在 10bps 档约 116bp/年吃掉 alpha。抢救（只改出场一条）：出场须同时满足
收盘>昨日高点且已持有 ≥3 个交易日。入场、窗口、成本、现金口径与 r697 完全相同。
只测这一个抢救版，不再调持有天数。
