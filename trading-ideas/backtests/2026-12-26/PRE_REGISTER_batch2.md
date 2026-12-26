---
batch: 2
date_frozen: 2026-12-26
gate_version: v2026-12-25
---

# PRE_REGISTER batch2（2026-12-26，B/C 来源新点子）

共同：judge() 次日开/收各成交取差；成本波段 max(5, spreads.csv) bps，短线（平均持有<5 日或短线买入占比>1/3）用 ib_cost_bps(窗口中位未复权价近似=复权中位价, spreads) 逐标的；RF Ken French 日度末尾 ffill 记天数；窗口最早 2006、月频≥15 年、日频≥10 年；ours=false；发表<250 交易日不看发表后 t。抢救：不及格诊断明确才另起 batch 改一次，无信号放弃。

1. SetupAlpha QLD/GLD/SHY 126 日 ROC Top-1 月频轮动（2026-12-02 发表，setupalpha.com）。月末信号下月持有排名第 1 全仓。窗口 2007-01→2026-12-24（QLD 2006 上市+126 日热身）。亲戚 r635/r622/r926。先验：笔数可能<100 不打分，或死拿着不动。
2. 同上 SPY/GLD/SHY 无杠杆版。窗口 2007-01→2026-12-24。
3. SetupAlpha 55%TQQQ/45%GLD 月末再平衡（2026-12-02）。窗口 2010-03→2026-12-24（TQQQ 2010-02 上市，月频 16.8 年）。亲戚 r10/r219。先验：死 QQQ 对照/回撤，t 靠杠杆 beta。
4. SetupAlpha Regime-Protected HFEA：月末 SPY>200 日线→TQQQ55/GLD25/TMF20，否则 GLD50/SHY50，月末再平衡（2026-12-02）。窗口同上。亲戚 r559/r568/r10。
5. SetupAlpha SPY 趋势均值回归：SPY>MA200 且 (IBS<0.25 或 RSI2<15) 入场，出场收盘>昨高或持有≥7 日（信号日计），空仓现金（2026-12-02）。日频窗口 2006-01→2026-12-24，短线成本 ib。亲戚 r777/r196/r698。先验：短持有边际<成本。
6. SetupAlpha SPY 深跌抄底：IBS<0.20 且 RSI2<10 入场，出场同 5（2026-12-02）。同上。
7. EmpiricaLab IBS QQQ：IBS<0.2 买、IBS>0.8 卖，空仓现金（Pagonidis 2014 原规则，Empirica 2026-11-16 复刻；published=2014-01-01 取 NAAIM 论文年，发表后段自 2014 起）。日频窗口 2006-01→2026-12-24，短线成本 ib；原文收盘成交，judge 次日成交更严，缺陷写明。亲戚 r196/r917。
