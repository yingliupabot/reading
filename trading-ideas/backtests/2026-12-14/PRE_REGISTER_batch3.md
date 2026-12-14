# PRE_REGISTER batch3（2026-12-14 冻结，抢救批，动手前）

gate v2026-12-09，n_eff=450，win t≥3.69 / 暂定 3–3.69 / 候选 2–3 / killed <2；留出段 alpha>0、t≥1、Sharpe>0；10bps 硬门。

## r357-sy-mispricing-combo（r339/r340 抢救版）
- 失败原因（batch1）：MGMT t=0.43（alpha 年化 +1.04%），PERF t=1.44（alpha +7.41%，留出段 t=0.98 差 0.02）。两条成分 alpha 均为正但单条噪声大。
- 抢救机制：Stambaugh-Yuan 误定价的两个复合因子等权合并 (MGMT+PERF)/2 日频持有，分散单因子噪声；这是看过 batch1 结果后的组合，notes 必须明说事后组合、试验账本 +1。
- 其余与 batch1 完全相同：M4d.csv 官方日序列，2006-01-03→2016-12-30，split int(0.8n)，self_financing，成本 10bp/月日摊 + 借券 0.5%/年，10/20bps 档同口径，turnover 24/年，腿数 264。
- 亲戚：r339、r340；family=mispricing-factors。
