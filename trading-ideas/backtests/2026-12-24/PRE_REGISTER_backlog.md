# PRE_REGISTER backlog 批（2026-12-24 冻结，门 v2026-12-23 分层门）

门换了：旧门 v2026-12-09 作废，本批按 AGENT.md「分层门 v2026-12-23」判，
judge() 输出整份进 catalog 的 tier。成本：波段 5bps 地板，spreads.csv 表内取
max(5,价差)，表外 20bps。现金利息 judge() 内按 1-多头敞口。窗口 2006-01-01 起
（信号预热用 2005 年数据），数据止 2026-12-23。RF Ken French 日度。

## r869-fed-net-liquidity（backlog 解锁：FRED 恢复）
- market 美国ETF / frequency 周频 / fixed_names false / ours true
  （原文 macroliquiditycapital 2026-12-14 只有指标定义、无交易规则；
  规则是本站 2026-12-22 记 backlog 时定的，published=2026-12-22，ours=true）
- 规则：净流动性 = WALCL − WTREGEN − RRPONTSYD×1000（百万口径；
  WTREGEN 代替原文 WDTGAL，同为 TGA 周度余额，FRED 可拉）。
  每周五收盘决策：用截至上周五可得的最新周度值（H.4.1 周四发布周三余额，
  取 obs 日期 ≤ 决策日−7 天的最新值，13 周变化 = 本周值 − 13 周前值，
  周频序列按 obs 日期对齐）。13 周变化 >0 持 SPY 100%，否则 SHY 100%。
- 亲戚 r4-tga-liquidity-tilt。trials=1。先验：叙事驱动、发表后样本≈0，
  最高「等数据」且自研要 t≥3，大概率 C。

## r875-varadi-dvi-entry（backlog 解锁：DV 公式钉死）
- market 美国ETF / frequency 日频 / fixed_names false / ours false
- published 2011-11-29（R-bloggers 转载 Systematic Investor 敏感性分析，
  规则源自 Varadi CSS Analytics 更早的帖，取可查证的 2011-11-29 保守）。
- 规则（原文代码）：SPY 日线，SMA10；DV = percent_rank_252(runMean(C/((H+L)/2),1)−1)
  （SIT ta.r 的 DV(HLC,1,TRUE)）。收盘 > SMA10 且 DV<0.25 → 持 SPY 100%；
  收盘 < SMA10 且 DV>0.75 → 空仓（现金吃 RF）；其余保持前仓。初始空仓。
- 原文敏感性网格 SMA 10–100 × DV 1–5 共 50 组 + 无 DV 对照，本条取原文主组
  (10,1)，trials 记 51（来源内试验数）。
- 持有估计：趋势门控，平均持有可能 <5 天 → 若 judge 判短线须 ib_cost_bps 重算；
  预注册先按波段 5bps 跑，judge 输出 hold_days/short_line 后如为短线，
  用 ib_cost_bps(SPY 中位价, 0.3bps 价差) 重跑并以重跑为准（事先写死，非救援）。
- 先验：SPY 单标的择时对「拿着不动=SPY」对照最难，t 大概率 <2。

## r853-kalman-gld-gdx-pairs（backlog 解锁：原文代码参数钉死）
- market 美国ETF / frequency 日频 / fixed_names false / ours false
- published 2019-09-19（Robot Wealth 原文日期）。
- 规则（原文 R 代码）：x=GLD, y=GDX 复权收盘；Kalman 状态 [hedge, intercept]，
  delta=0.0001, Vw=delta/(1-delta)*I2, Ve=0.001, 初值 beta=0,P=0。
  预测误差 e 与 sqrt(Q)：e 上穿 +1sd → sig=−1（空价差），e 下穿 −1sd → sig=+1，
  其余保持（原文 na.locf 逻辑，连续同向信号忽略）。仓位原文股数
  posY=sig*1000 股 GDX、posX=−sig*1000*hedge 股 GLD；转权重按当日美元敞口
  归一化到 gross=1（w_GDX=sig*P_GDX/(P_GDX+|hedge|*P_GLD)，
  w_GLD=−sig*hedge*P_GLD/(P_GDX+|hedge|*P_GLD)），hedge 当日更新值。
  预热丢弃前 20 日信号（原文丢前几日；20 日事先写死）。
- 变体 r853b：原文同帖的 0.5sd「更激进」版，其余相同。trials=2。
- 亲戚 r285-gld-gdx-johansen-pairs（协整静态对冲比，本条 Kalman 动态）。
- 先验：原文自承信号后半段稀少、持有超一年，交易数可能 <100 → 不评；
  GDX 表外成本 20bps。

## 抢救规则
本批不预设抢救；C 档写死因+机制诊断，抢救另起 PRE_REGISTER 文件。

补注（2026-12-24 首跑后、看档位前的数据修正）：RRPONTSYD 序列 2013 年才有，
ON RRP 设施 2013-09 前不存在，余额恒为 0；首跑把 2013 前净流动性算成 NaN、
窗口被截到 2013-11。修正为 2013 前 RRP=0 重跑 r869，其余规则不变。
