---
batch: 3
date_frozen: 2026-12-26
gate_version: v2026-12-25
---

# PRE_REGISTER batch3（2026-12-26，A/H 来源）

共同同 batch2。抢救规则同前。

1. Quarterly Losers 国家 ETF 季度反转（MDPI 2026-12-04，trials=15）：15 只固定池 EWW EWL EWG EWS EWA EWU MCHI EWY EWT EWJ EWC EWP INDA EWZ ARGT，季末按上季收益取最差 5 等权持有下季。窗口 2013-01→2026-12-24 原样（季频 15 年下限可能不打分，照判不改池）。亲戚 r24/r225/r524。先验：死拿着不动或窗口。
2. IBS<0.80 核心过滤（Quantpedia 2026-12-21，trials=8 档扫描）：15 只全球股票 ETF QQQ IWM EWJ EWH FXI EWU EWG EWQ EWP EWA EPI EWD EWS EWI EWY，每只 IBS<0.80 次日持有 1/15、否则该袖现金。日频窗口 2011-01→2026-12-24，成本 max(5,spreads)（持有约数日，judge 若判短线则报错后改 ib 成本重跑并记录——成本口径修正不算改规则）。亲戚 r20-ibs-country/r64/r196。先验：换手成本。
3. Pre-FOMC Drift Overlay（Open Family Office 2026-12-10，trials=4）：常持 SPY 1.0，FOMC 声明日前一交易日收盘设定额外 IVV 1.0（总 2.0，借入部分按 RF 付息，judge 现金腿自动处理；作者 +1.5% 融资溢价不建模，缺陷写明），声明日后恢复。日频窗口 2006-01→2026-12-24。FOMC 日期用 Fed 官方日历。亲戚 r18/r3/r691。先验：与 SPY 相关>0.99 直接不及格，或声明日增量近年为零。
