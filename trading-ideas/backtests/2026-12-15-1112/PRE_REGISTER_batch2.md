```yaml
---
id: r543–r555（13 个版本，见 §3 表）
batch: 2（第一批 r512–r542 全部 t<2、无可救，按同一轮"挖到候选才停"继续）
date_frozen: 2026-12-15（跑任何本批回测之前写定）
gate_version: v2026-12-09
family: 见 §3（每条单列）
relatives: 见 §3
frequency: monthly（r553 为 daily：日频通道信号）
window_start: 2006-12-01（r545 例外：2011-11-01，GLD/IEF 比值的 84 个月均线要到那时才算得出）
window_end: 2026-11-30
split_ratio: 月频 0.7 / 日频 0.8
split_rule: int
alpha_t_win: 3.69
n_eff: 450
holdout_t_min: 1.0
holdout_sharpe_min: 0
ff_alpha_t_min: 2.0
cost_base_bps: 5
cost_stress_bps: 10
min_trades: 100
---
```

## 1. 为什么换这批来源

库里现有的候选（r214 HAA 门控三元组 t3.63、r195 t2.74、r364 Defense First t2.82、r493 TSMOM/XSMOM 混合 t2.62）几乎都来自 BestFolio / Allocate Smartly 这类公开战术配置规则。第一批按学术因子思路做的多资产配置和国家/行业多空全军覆没，所以第二批直接去 BestFolio 策略库（https://bestfolio.app/strategies ，116 条）里挑本库还没测过、规则能完整写出来、所用 ETF 在价格面板里都有（或有事先指定代理）的条目。

查重（check-dupes + catalog 关键字）后排除：VIX Adaptive Momentum（已是 r15-vix-adaptive-mom，killed）、Trinity（r16-trinity）、HAA / Holy Grail / Verdad / Sadek 等已测条目；Dragon 4321、Dynamic Macro、Defensive Rotation、Triad、Vitral MAM、KISS 因缺数据或规则不全不做。

## 2. 口径

- 数据：Johnbrick123/sp500-data release `prices.parquet` 的 ETF 复权收盘；RF 用 Ken French 日度 RF（至 2021-11）接 FRED DTB3/252；VIX 用 FRED VIXCLS 的 GitHub 副本（到 2026-11-18；本批不用 VIX）。
- 信号：月末收盘定，下一交易日收盘成交（r553 日频：当天收盘定，下一交易日收盘成交）。
- 引擎 batch2_engine.py：只做多，持仓在两次调仓之间随价格漂移，调仓日换手 = Σ|目标 − 漂移后权重|；未投资部分按 RF 计息，策略侧扣 RF。成本 5bps 基准 × 换手，10bps 硬门，20bps 只降级标注。
- 交易次数 = 腿级交易（调仓日某条腿权重变化 ≥1 个百分点算一笔）。不足 100 笔 → blocked（预期 r551 季调、r552 年调会被拦，照样记台账）。
- 代理（事先指定，不看结果再改）：GOVT→IEF，VGIT→IEF，VIOV→IWN，VEU→EFA，VT→60% SPY + 40% EFA，BIL/现金→RF；DBC、MUB 无数据直接删去该腿；HYG 2007-04 才有，满 63 日后才入池。

## 3. 本批 13 条（规则照 BestFolio 页面写，偏差都在“改动”列）

| id | BestFolio 策略名 | 规则 | 改动 | family / relatives |
|---|---|---|---|---|
| r543 | Composite Momentum（BestFolio Research 2024） | SPY>200 日均线：SPY EFA EEM VNQ TLT IEF GLD 8 个月收益为正者取前 4，63 日逆波动加权；否则或无正收益 → 60% IEF + 40% GLD | 原池含商品，删 | tactical-allocation / r350 复合双动量、r214 |
| r544 | Risk Parity Momentum（Schwoerer 2023-04-21） | QQQ/GLD/TLT 高于 200 日均线者 60 日逆波动加权，全无持现金 | 无 | tactical-allocation / r14-holy-grail（同作者不同规则） |
| r545 | Permanent Portfolio (Gave)（2024-10-22） | 1/3 SPY + 1/3 现金 + 1/3（GLD/IEF 比值 > 其 84 个月均线持 GLD，否则 IEF） | 窗口 2011-11 起（181 个月） | permanent-portfolio / r7-permanent-portfolio |
| r546 | Risk Parity Gold + Small Cap Value（2025-05-04） | GLD/IWN/IEF 高于 200 日均线者 60 日逆波动加权，全无持现金 | VIOV→IWN | tactical-allocation / r544 |
| r547 | Robust Asset Allocation（Wes Gray 2014） | VTI/EFA/VNQ/GLD 各 25% 槽，12 个月收益 ≤0 的槽换成 IEF/TLT/TIP/AGG/SHY 中 12 个月最好的 | DBC 删（4 槽各 25%），VEU→EFA | tactical-allocation / r7-gtaa-absolute-momentum |
| r548 | Tactical Permanent Portfolio（Butler 2012-08-27） | SPY/TLT/GLD/现金 各 25%，前三者 12 个月收益 ≤0 那份转现金 | 无 | permanent-portfolio / r7-permanent-portfolio |
| r549 | Cash Trigger（Carter 2018） | SPY>200 日均线持 SPY，否则 TLT/HYG/SHY 中 63 日收益最高者 | MUB 删 | spy-timing / r7-gtaa |
| r550 | The 12% Solution（Carter 2017） | 60%：SPY/QQQ/IWM/MDY/SHY 63 日收益最高者（SHY → 现金）；40%：TLT/HYG 较高者 | HYG 无数据前只用 TLT | tactical-allocation / r15-five-asset-mom |
| r551 | Cockroach Portfolio（Tony Dong 2025-02-12） | XLP/XLU/XLV/IEF/GLD 各 20%，季调 | GOVT→IEF | static-allocation / r7-permanent-portfolio |
| r552 | Desert Portfolio（Gyroscopic 2017） | VTI30/IEF60/GLD10，年调 | VGIT→IEF | static-allocation / r7-permanent-portfolio |
| r553 | Adaptive Channel (ACA)（Stoken 2011） | SPY/IEF、VNQ/IEF 两对：风险腿破前 126 日高转进攻、破前 252 日低转防守；GLD/TLT：破 252 日高进、破 126 日低退；各 1/3；初始状态按 200 日均线 | 日频检查，切换日与月末再平衡 | tactical-allocation / r16-darvas、sweep-donchian |
| r554 | Permanent Portfolio (Lequeux)（2026） | 固定 20% VT + 20% TLT + 20% GLD；40%：SPY 12 月 ROC>0 且 ≥EFA 持 SPY，>0 但 <EFA 持 EFA，否则现金 | VT→0.6 SPY+0.4 EFA | permanent-portfolio / r548 |
| r555 | Three-Asset Trend（BestFolio） | VTI/EFA/AGG 各 1/3，不高于 200 日均线那份持现金 | VEU→EFA | tactical-allocation / r7-gtaa-absolute-momentum |

## 4. 判定与抢救

照门：t≥3.69 win；3.0–3.69 provisional；2–3 候选；<2 killed；留出段需 α>0、t≥1、Sharpe>0；10bps 硬门。抢救只给 t≥2.5、死因说得清（留出段或 10bps）的版本，每条最多一次，另写预注册。

## 5. 先验

这类规则多数靠避开 2008、2022 两段熊市拿 alpha，β 应在 0.2–0.6。预计 13 条里最多一两条到 2 以上；静态组合（r551、r552）大概率被交易次数拦。
