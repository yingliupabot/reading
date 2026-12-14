# PRE_REGISTER batch2（2026-12-14 冻结，动手回测前）

gate_version v2026-12-09；n_eff=450；win t≥3.69，3–3.69 暂定，2–3 候选，<2 killed；留出段（月频后 30%）alpha>0 且 t≥1 且 Sharpe>0；10bps 硬门；FF t<2 → factor_tilt。common/gate.py evaluate(n_eff=450)，RF=Ken French 月度，Sharpe rf=0，熊市段=SPY 月末回撤≥20% 合并。

## r352–r356 Ken French 美国五因子+动量单因子（整批，不挑格子）
- 来源：Ken French 数据图书馆 F-F Research Data 5 Factors (2x3) 月度 + Momentum Factor 月度（202610 CRSP 版，2026-12-14 实核：月度行至 202610）。2026-12-12 轮整批测了 6 区域+新兴的同名因子（r239–r271），美国单因子在库中无条目（r2-* 测的是价值+动量组合/波动管理版，不是单因子本身），本批补齐。Mkt-RF 不测：它就是市场超额本身，对 SPY 回归 alpha 恒近 0、无信息。
- 条目：r352 SMB、r353 HML、r354 RMW、r355 CMA、r356 Mom。family=kf-us-factors；亲戚为彼此 + r239–r271 区域同名因子 + r19-value-hml（自建 B/M 排序，非官方序列）。
- 信号：官方月度多空因子收益本身，零成本多空 self_financing=True。缺陷先声明：官方序列非自建、不可直接下单，真实借券/冲击只扣下限。
- 窗口：2006-01→2026-10 共 250 月（与区域批同窗，≥15 年，含 2008/2020/2022）；split int(0.7*250)=175。
- 成本：与区域批同口径——双腿月度重构，5bps 档扣 10bp/月 + 借券 0.5%/年；10bps 档 20bp/月；20bps 档 40bp/月仅标注。turnover_per_year=24，腿数 500。
- 回归：因子收益 = alpha + beta×(SPY月收益−RF)，OLS/NW 取小；FF5+Mom 二次验证（注意因子本身是 FF 成分，FF alpha 机械近 0、t 无意义，照报并注明）。
- 救援规则：整批已全测，换定义即另一格，不单独救援；killed 写明放弃理由。
