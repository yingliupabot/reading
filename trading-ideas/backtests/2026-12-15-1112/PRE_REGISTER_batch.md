```yaml
---
id: r512–r542（31 个版本，见 §4 表）
batch: 1（本轮唯一一批；若有救援另起 PRE_REGISTER_batch2.md）
date_frozen: 2026-12-15（太平洋时间 11:20 前后，跑任何本批回测之前）
gate_version: v2026-12-09
family: 见 §2（每条单列）
relatives: 见 §2
frequency: monthly（月末收盘定信号、下一交易日收盘成交；日收益聚合成月收益评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 × 240) = 168（留出段从 2020-12 起）
split_rule: int
alpha_t_win: 3.69
n_eff: 450（过渡期全库语义家族数近似）
bonferroni_threshold: 3.69
holdout_t_min: 1.0
holdout_sharpe_min: 0
ff_alpha_t_min: 2.0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
borrow_fee_kill_ann: 0.05
min_trades: 100
---
```

2026-12-15 加挖轮（claude，Ying 当天 11:11 PT 要求再挖、挖到至少一条候选才停）。做法按频道 12-14 提的三条：批量初筛（本批 31 个版本一次预注册、全部记台账并进 catalog）、方向偏低 beta 多资产配置与 ETF 多空截面、抢救只救 t≥2.5 且死因说得清的。门不变。

## 1. 来源（每条一行，见 §4 表「来源」列）
学术论文 13 篇（Choueifaty & Coignard 2008；López de Prado 2016；Maillard, Roncalli & Teïletche 2010；Clarke, de Silva & Thorley 2011；Faber 2010 SSRN 1585517；Rachev et al. 2007；Jegadeesh 1990；Frazzini & Pedersen 2014；Moskowitz, Ooi & Pedersen 2012；Moskowitz & Grinblatt 1999；Bali, Cakici & Whitelaw 2011；Ang, Hodrick, Xing & Zhang 2006；George & Hwang 2004；Blitz, Huij & Martens 2011；Da, Gurun & Warachka 2014；Barroso & Santa-Clara 2015；Asness, Moskowitz & Pedersen 2013；Jacobsen & Visaltanachoti 2009），博客 2 个（Varadi CSSA 最小相关算法 2012；Logical Invest Universal Investment Strategy）。这些论文多数是个股或期货层面的结论，本批是把机制移植到能在云端拿到数据的 ETF 上（国家、行业、跨资产），移植本身就是改编，选择偏差见 §15。候选怎么挑：从「低 beta、跨资产或零成本多空、ETF 可交易、云端数据够」这几条出发，列出的点子全部测，没有先看结果再挑。

## 2. 亲戚 / 家族（查重：check-dupes --remote 已对每个来源链接查过；同来源命中的都是个股版本，本批是 ETF 移植，notes 里点名）
| id | family | relatives（差在哪） |
|---|---|---|
| r512 MDP | risk-based-allocation | r7-invvol-unlevered、r16-ocrp、r2-risk-parity-levered（逆波动/正交聚类/加杠杆，本条是最大分散化比优化） |
| r513 HRP | risk-based-allocation | 同上；无 HRP 先例 |
| r514 ERC | risk-based-allocation | r478-quant100-055-equal-risk-contrib-ma9（ERC + 均线，不同 universe）、r116 |
| r515 GMV | min-variance | r19-minvar、r459-quant100-056（行业 ETF 版；本条跨资产） |
| r516 最小相关 | risk-based-allocation | 同 r512 |
| r517 三资产 ERC | risk-based-allocation | r7-permanent-portfolio（等权）、r2 |
| r518–r520 Faber RS | faber-relative-strength | r360-faber-sector-rs（同一篇 SSRN 1585517 的行业版）、r8-gtaa-score、r7-gtaa-absolute-momentum |
| r521 Sharpe 动量 | multiasset-momentum-rotation | r24-teo-etf-momentum、r14-holy-grail（按收益排序；本条按 Sharpe） |
| r522–r523 UIS | uis-sharpe-optimizer | r6-spy-tlt-relmom、r8-spy-tlt-relmom-3m（股债相对动量，规则不同） |
| r524 国家一月反转 | country-etf-xs | r20-ibs-country（日频 IBS）、r225（36 月长期反转） |
| r525 国家 BAB、r526 行业 BAB | bab | r183/r183b（同一篇论文的 S&P 500 个股版）、r10-bab-splv-sphb、r372–r375（AQR 官方序列） |
| r527 国家 TSMOM、r528 行业 TSMOM | tsmom | p5-tsmom-etf（跨资产 ETF）、r18-commodity-tsmom、r329-aqr-tsmom |
| r529、r530 行业动量 | sector-etf-momentum | r6-sector-xsmom-top3（只做多前 3）、r330（KF49 行业）、r506（今早） |
| r531 国家 MAX、r541 行业 MAX | max-lottery | r12-max-lottery、r165-maxret（个股） |
| r532 国家 IVOL、r540 行业 IVOL | idiovol | r172-idiovol3f（个股） |
| r533 行业 52 周高 | 52wh-momentum | r13-52wh-gh（个股，同一篇）、r223（国家 ETF） |
| r534 行业残差动量、r535 国家残差动量 | residual-momentum | r181/r181b（同一篇的个股版）、r2-residual-momentum |
| r536 国家 FIP、r537 行业 FIP | frog-in-pan | r102-sp500-frog-in-the-pan（个股） |
| r538 国家风险管理动量 | country-etf-momentum | r24-country-momentum（同信号无波动缩放）、r223 |
| r539 跨资产截面动量 | multiasset-momentum-ls | r24-country-momentum、r508（今早：跨资产动量 + 相关性空头对冲） |
| r542 行业万圣节轮动 | seasonal-sector | r227（同月季节性）、r213（日历轮动） |

## 3. Universe 与数据源版本
- 价格：GitHub 公开数据集 Johnbrick123/sp500-data 的 prices.parquet（release「data」，本轮 19:12 UTC 下载；含 51 只 ETF 与 S&P 500 历史成分股日线，adj_close），与 0445 轮同一份。
- RF：Ken French 日度 RF（GitHub 副本 fernando-duarte/ERP）到 2021-11-30，之后 FRED DTB3/252（GitHub 副本 eitank123/InverterModel），make_rf.py 拼接。官网和 FRED 云端连不上。
- MA10 = SPY EFA EEM IWM VNQ TLT IEF LQD TIP GLD（都在 2005-03 前上市，窗口起点前有 ≥252 日历史）。F5 = SPY EFA IEF VNQ GLD（Faber 原文 5 类：美股、外国股、债、REIT、商品；面板没有商品指数 ETF，事先定死用 GLD 顶商品）。RP3 = SPY TLT GLD。CTY = SPY EWA EWC EWG EWH EWJ EWS EWU EWY EWZ EWT（11 国）。SEC = XLB XLE XLF XLI XLK XLP XLU XLV XLY。
- 风险配置不放 SHY：近现金资产会让最小方差类权重塌到短债，alpha 只剩期限溢价，没有研究意义（事先排除，不看结果）。
- 幸存者偏差：ETF 全部至今仍在交易，未含退市 ETF；国家/行业 universe 是事先列定的大国与 SPDR 九行业。

## 4. 信号定义（月末 D 定信号，D 后一个交易日收盘成交）
通用：协方差/波动用 D 及之前的日收益；月收益用月末收盘。多空截面「多前 3 空后 3」各 ±1/3，美元中性。
| key | 规则 |
|---|---|
| r512 | MA10，252 日日收益年化协方差 Σ；max (w·σ)/√(w'Σw)，w≥0、Σw=1（SLSQP） |
| r513 | MA10，252 日 Σ；相关距离 √((1−ρ)/2) 单链接聚类排序，递归二分，子簇内逆方差、簇间按 1−V_a/(V_a+V_b) 分配 |
| r514 | MA10，252 日 Σ；ERC 不动点迭代（w ← w·(mean RC/RC)^0.5），无杠杆、满仓 |
| r515 | MA10，252 日 Σ；min w'Σw，w≥0、Σw=1 |
| r516 | MA10，252 日；ρ̄_i = 资产 i 与其余资产相关的均值；w ∝ max(0,1−ρ̄_i)/σ_i（Varadi 思路的简化版，不是 MCA 原算法的秩变换） |
| r517 | RP3，同 r514 |
| r518 | F5，分数 = (1、3、6、12 月收益) 平均；前 3 名各 1/3 |
| r519 | r518 + 入选者月末收盘 ≤ 含当月在内 10 个月末收盘均值时那 1/3 持现金 |
| r520 | F5，同分数只持第 1 名 100% |
| r521 | MA10，126 日日收益均值/标准差最高 3 只各 1/3 |
| r522 | SPY/TLT，权重 0–100% 每 10% 一档共 11 档；过去 72 日组合日收益 年化均值/年化波动^2.5 最大者 |
| r523 | SPY/TLT/GLD，10% 一档网格（66 组），同 r522 打分 |
| r524 | CTY，上月收益最低 3 多、最高 3 空 |
| r525 | CTY，β_i = 252 日日收益对 CTY 等权篮子的 OLS beta，收缩 0.6β+0.4；秩 z、去均值，低 beta 腿权重 ∝ 负部、高 beta 腿 ∝ 正部各归一，多 w_L/β_L、空 w_H/β_H（两腿 beta 各为 1） |
| r526 | SEC，同 r525（基准为 SEC 等权篮子） |
| r527 | CTY，s = sign(12 月收益 − 同期 RF 累计)；w = s × 0.40/σ_63 ÷ N，σ_63 = 63 日日收益标准差 ×√252 |
| r528 | SEC，同 r527 |
| r529 | SEC，过去 6 个月收益多前 3 空后 3 |
| r530 | SEC，上月收益多前 3 空后 3 |
| r531 | CTY，过去 21 日最大日收益最低 3 多、最高 3 空 |
| r532 | CTY，63 日对 CTY 等权篮子回归残差标准差最低 3 多、最高 3 空 |
| r533 | SEC，收盘/252 日最高收盘最高 3 多、最低 3 空 |
| r534 | SEC，过去 36 个月月收益对 SEC 等权篮子 OLS，取 t−11…t−1 的 11 个残差：和/标准差；多前 3 空后 3 |
| r535 | CTY，同 r534（对 CTY 等权篮子） |
| r536 | CTY，PRET = t−12 到 t−1 月末收益；ID = sign(PRET)×(负收益日占比 − 正收益日占比)（同一区间日收益）；分数 = rank(PRET) − rank(ID)，多前 3 空后 3 |
| r537 | SEC，同 r536 |
| r538 | CTY，12-1 月动量多前 3 空后 3；整体乘 min(2, 12%/σ̂)，σ̂ = 未缩放策略过去 126 日日收益标准差 ×√252 |
| r539 | MA10，12-1 月动量多前 3 空后 3 |
| r540 | SEC，同 r532 |
| r541 | SEC，同 r531 |
| r542 | SEC，下月为 11–4 月：多 XLB/XLI/XLE/XLY/XLK 各 1/5、空 XLP/XLU/XLV 各 1/3；5–10 月相反 |
阈值来源：全部照搬来源或业内通行默认（252 日协方差、3/6/12 月、10 月均线、40% 波动、72 日、2.5、12% 目标波动），没有在本库数据上调过。

## 5. 执行 / 成本 / 借券
- 收盘 D 定信号、D+1 收盘成交、吃 D+1 起的收益。成本单边 5bps × |Δw| 计入净值；10bps 硬门、20bps 降级标注（三档 lib.run_cost_stress）。0445 轮同口径，没有逐腿套 spreads.csv（表里多数 ETF 价差 ≤ 5bps，国家 ETF 不在表内；默认 20bps 只在 20bps 档体现）。
- 只做多配置（r512–r523）：未投资部分按 RF 计息，策略侧扣 RF。多空与时序（r524–r542）：每腿收益先减当日 RF 再按权重加总（期货式 / 零成本记账，空头卖出所得按 RF 计息），策略侧不再扣 RF（gate self_financing=True）；空头名义逐日扣 GC 0.5%/年借券费。国家与行业 ETF 均为大市值 ETF，按易借处理（费率无实测，假设值）。
- 每腿用 ETF 现货买卖；r527/r528 毛敞口可超过 1（波动缩放），按 Reg T 2 倍以内可做；r538 上限 2 倍。

## 6. 频率
月度；gate ppy=12。

## 7. 窗口与分割点
2006-12-01→2026-11-30 共 240 个月，含 2008–09 与 2020、2022 熊市；split = int(0.7×240) = 168，留出段 2020-12→2026-11（72 个月）。

## 8. 阈值
win t≥3.69 且两关过；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（本批统一口径）= 窗口内腿级交易：调仓成交日每条腿权重变化 ≥1 个百分点算 1 笔（含开平仓）；<100 判 blocked。另报 ETF 层面开仓/翻向次数。说明：r512–r517 这类常年持有全部资产的配置，开仓次数天然只有个位数，按腿级交易计更能反映月度再平衡的独立决策数；这一口径事先定死，对全部 31 条一致。

## 9. 回归设定
策略超额 = alpha + beta × (SPY − RF)，月频；t = min(OLS, NW(floor(4(T/100)^(2/9))))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用（lib.py 原样沿用 0445 轮）。

## 10. 试验账本
本批 31 个版本（批量初筛，一次冻结）。家族内累计版本见 §2 亲戚。救援最多每条 1 次，只给 §14 条件的条目。DSR/SPA/PBO 未算。

## 11. Walk-forward / CSCV
只报逐年净收益、毛版（0bps）。未做。

## 12. 因子回归
只对 win/暂定做 FF5+Mom（月度因子需 Ken French 月度文件的 GitHub 副本；找不到就写未算）。

## 13. 成本压力测试
5/10/20bps 三档，结果写 cost_sensitivity；报换手与年化成本拖累。

## 14. 救援规则（按频道 12-14 第三条收窄）
- 只救全窗口 t ≥ 2.5 且死在留出段或 10bps 压力档、死因能说清的条目；t < 2.5 一律不救，省预算找新点子。
- 救援只许改一处、且必须是来源里给过的另一个配置或通行参数（例如回看 126 日代替 252 日、前 2 代替前 3）；另起 PRE_REGISTER_batch2.md 写定后再跑，算新版本（id 加 b）。
- 全窗口 t ≥ 2 但留出段不过的、全窗口 2 ≤ t < 2.5 的：记 killed（死因写清），不救。

## 15. 先验风险
- 风险配置（r512–r517）：债券权重高，beta 低，alpha 主要来自 2006–2020 的债券牛市和黄金；留出段（2020-12 起，加息、债券熊市）最可能塌。
- 截面多空（国家/行业）：只有 9–11 只资产，前 3/后 3 噪声大；个股层面的异象搬到指数层面多数变弱，全窗口 t 多半 <2。
- Faber/UIS/Sharpe 动量：与库内同类轮动策略高度相关，多数 t 在 1–2.5。
- 整体：31 条里预期能到 t≥2 的不多于 3–5 条；能到 3 以上的可能为 0。
