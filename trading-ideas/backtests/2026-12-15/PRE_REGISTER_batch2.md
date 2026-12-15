# PRE_REGISTER batch2 — 2026-12-15 AH-1/AH-2 + C-2 RSSB + E-1 Cooper 180 + E-2 Holy Grail

门/成本/切分同 batch1。改编版 trials=1（GS Momentum Builder C-1 优化 tie-breaking 未定，本轮记 backlog 不测）。
- AH-1 Correlation Neglect 行业截面：KF49 行业月度 VW 组合，M2 月按 M1 行业超额（行业-Mkt）多前10空后10等权美元中性持1月；下季 M1 按上月 M2 超额反向多后10空前10；M3 空仓（收益0，现金赚RF由gate扣rf处理：策略序列空仓月记RF）。月频 2006-01→KF最新，成本5bps×换手（每活跃月换手按腿权重变化），空头借券0.5%/年按空头权重0.5逐月扣。self_financing=False（占用资本）。
- AH-2 FOMC 前一周异象：KF 日度 SMB/HML/RMW/CMA/Mom 等权复合（纸面多空，self_financing=True），仅预定 FOMC 公告日前5个交易日持有（公告日不持），其余0。FOMC 日期 Fed 官网预定会议表 2006→2026。成本：每次进出各按5bps×1.0换手扣（复合组合换手近似，notes 明说），10/20bps 同口径。
- C-2 RSSB 100/100：月末再平衡 100% VT + 25%×(SHY+IEI+IEF+TLT) −100% BIL 融资腿（做空 BIL 权重-1，借券0.5%/年）。月频，窗口 VT 上市后信号就绪起（约2008-07）。成本5bps×Σ|Δw|。
- E-1 Cooper 180's SPY 多头：入场规则同 HUNT_catCEFG；出场改编版写死：入场日收盘价进（突破触发当日以收盘计，保守），止损第2天低点（收盘跌破次日出），最长持有5个交易日收盘出；同时只持一仓。日频，仓位100% SPY/现金。
- E-2 Raschke Holy Grail 九行业篮子：ADX14>30且+DI>-DI，低点触 EMA20 且前收>EMA20，次日收盘突破触及日高点入场（收盘计）；止损触及日与前日低点较低者（收盘跌破出），目标20日最高价（收盘达到出），最长持有20日。每信号1/9仓、同票重叠不加仓。日频。
补记（RSSB 换手口径）：目标权重恒定时 Σ|Δtarget|=0 不代表无交易；按月末漂移后权重与目标之差计换手、每腿每月计 1 次交易，成本 5/10/20bps×漂移换手。判定前已见 t 为负，此修正只会更差，不构成挑口径。
