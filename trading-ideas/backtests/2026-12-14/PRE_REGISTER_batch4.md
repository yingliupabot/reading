# PRE_REGISTER batch4（2026-12-14 冻结，B/D 猎手强候选，动手前）

gate v2026-12-09，n_eff=450，win t≥3.69/暂定 3–3.69/候选 2–3/killed<2；留出段月频后 30% alpha>0、t≥1、Sharpe>0；10bps 硬门；FF t<2→factor_tilt。月频策略：月末信号、次月持有；收益=Yahoo 复权月线（chart API adjclose，2026-12-14 拉取）；现金腿用 RF（Ken French 月度）或 SHY 按各条注明；成本单边 5bps×Σ|Δw|（现金腿不计），10/20bps 同式；turnover=年均 Σ|Δw|；交易腿数=权重变化>1pp 的腿次（Elm 连续权重同口径，notes 明标口径风险）。窗口：信号可得起至 2026-11（Yahoo 月线末完整月），各条实际窗口写进 results；月频须 ≥15 年、含熊市，交易腿 <100 判 blocked。规则细节以 HUNT_catBD.md 强候选 1–11 为准，口径冲突处预先选定：Papa Bear 用 1/3/6/12 平均；Faber 行业用 1/3/6/12（Tactfolio 版）；Faber 12 月高商品腿 DBC 替代 PDBC（改编明标）；EAA 用 N=7 ETF 版、r_i 总收益口径；Elm 动量版公式原文未抠全，记 backlog 不测（r369）。

条目：r358 Mama Bear、r359 Papa Bear、r360 Faber 行业相对强度、r361 Diversified Dual Momentum、r362 Quint Switching Filtered、r363 Three-Way、r364 Defense First、r365 Faber 12-Month High、r366 EAA Golden Defensive、r367 EAA Golden Offensive、r368 Elm Excess Earnings Yield（估值版）。
亲戚见 HUNT_catBD.md 各条。救援：killed 后只针对死因救一次或写明放弃；同作者双版本（EAA/Elm）并列测不挑赢家。
