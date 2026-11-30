# 点子挖掘日报 — 预注册 2026-11-05 03:43 PST 轮次

## 0. 通用口径（动手前定死，不许事后改）
- 成本：单边 5bps，按交易名义。
- Sharpe：rf=0，平均收益/标准差 × √年化频率。
- 比较基准一律同期 SPY buy-and-hold（同频率、同窗口、同分段重算）。
- 有效门 = max(0.6, 同期 SPY Sharpe + 0.5)；相对门与绝对门同时算。
- 分段：窗口先切前 80%（筛选段）+ 后 20%（留出段），分割点按观测数定死（见各条）；两段都过两门才算合规。全窗口数字只报告、不作过关依据。
- 熊市段：窗口内 SPY 自高点回撤 ≥20% 的交易日合并计算，策略日收益 vs SPY 日收益 Sharpe（频率 252）；熊市段 Sharpe 不低于同期 SPY 熊市段 Sharpe。
- 腿数口径（沿用 r8-tom / r9 惯例）：每笔买/卖交易 = 1 腿；两资产满仓切换 = 2 腿；初始建仓按实际开仓腿数计。腿数 <100 → blocked，不硬测。
- 筛选段/留出段 Sharpe 按策略原生频率算（月频=12，周频=52）；熊市段一律日收益（252）。
- 数据：Yahoo 复权价（Adj Close；分红再投）；FRED 公开序列见各条。无幸存者偏差修正声明见各条 notes。

## 1. Backlog 复探（本轮）
- p8-credit-spread：2026-11-05 实测 FRED BAMLH0A0HYM2（fred.stlouisfed.org/graph/fredgraph.csv）仍只回 2023-11-06→2026-11-03 共 793 行，3 年窗口未变，仍 blocked（需 FRED key）。注：fredgraph.fred.stlouisfed.org 子域名本机连不上（RemoteDisconnected），改走主站路径成功——是传输问题，不是数据变化。
- r3-attention-reversal：本机无 pytrends 环境（ModuleNotFoundError），仍 blocked。
- r5-short-interest-crosssection / r5-mortgage-homebuilder-rotation / r5-pead-microcap / r6-spy-tlt-relmom：结构性/历史定数，11-03/11-04 已复核，1 天内不可能改变，本轮不再重复跑，仍 blocked。
- 抢救清单（11-02 用户定分法）：11-03 轮次已全部有结论（TOM/GTAA-score/relmom-3m/invvol-tilt/perm-tilt/tone-surprise/insider-value 各经主测+一次抢救），11-04 轮次 IWM/SPY、久期动量、52wh 各经主测+一次抢救后关闭，周频反弹结构性放弃。抢救清单已穷尽，本轮不再重复抢救已关闭的线；新 killed 按失败原因各抢救一次（见 §4）。

## 2. 主测 5 条（全部新点子，查重：catalog 全文 + lyra 19 条均无对应条目）

### 01 r10-hfea-quarterly — HFEA 55% UPRO / 45% TMF，季度再平衡
- 来源：Bogleheads "Hedgefundie's Excellent Adventure" 原帖（2019-02-05 首发 40/60，2019-08 改为 55/45，此后 55/45 为 canonical；季度再平衡为原版）。链接：https://www.bogleheads.org/forum/viewtopic.php?p=4578095 ；总结：https://www.optimizedportfolio.com/hedgefundie-adventure/
- 规则：持有 55% UPRO + 45% TMF；每季度末（3/6/9/12 月末收盘）再平衡回 55/45。无择时 overlay。初始建仓 2009-06-30 收盘。
- 窗口：2009-07-01→2026-10-31（UPRO 2009-06-25 上市；17.3 年，月频 ≥15 年下限）。含 2020 暴跌与 2022 熊市（SPY 回撤均 ≥20%）。
- 频率：月收益（12）。分割点：前 80% 月数 = 筛选段，末 20% = 留出段（按月数切，动手前定死：共 208 个月，筛选 166 个月 2009-07→2023-04，留出 42 个月 2023-05→2026-10）。
- 腿数：实盘计，初始 2 腿 + 每次季调实际买卖腿数；<100 则 blocked（季度调约 69 次，预期 ~130 腿）。
- 与已杀亲戚的区别：catalog 无任何杠杆 ETF 策略；与 r2-risk-parity-levered（多资产 10% vol target 杠杆）机制不同（本条是固定权重杠杆股债、无 vol target、无择时）。
- 预期死因候选：2022 股债同跌 + TMF -65% 级回撤拖累留出段；牛市 beta 缺口。

### 02 r10-halloween — 万圣节指标 Sell in May（SPY 11–4 月 / 现金 5–10 月）
- 来源：Bouman & Jacobsen (2002), "The Halloween Indicator, 'Sell in May and Go Away': Another Puzzle", AER 92(5), 1618–1635。链接：https://www.investopedia.com/terms/h/halloween-strategy.asp
- 规则：每年 11 月 1 日–4 月 30 日持 SPY；5 月 1 日–10 月 31 日持现金。执行：4 月末收盘卖 SPY 买现金，10 月末收盘卖现金买 SPY。现金腿 = 3 个月国库券（FRED DTB3 日收益率/360 按日计提，全窗口统一口径，不用 SHY 以免 2002 年前断档）。
- 窗口：1993-11-01→2026-10-31（SPY 1993-01 上市；33 年，月频）。含 2000/2008/2020/2022 熊市。
- 频率：月收益（12）。分割点：共 396 个月，筛选 317 个月 1993-11→2020-03，留出 79 个月 2020-04→2026-10。
- 腿数：每年 2 次切换 × 33 年 = 66 次切换 = 132 腿 + 初始 1 腿，预期 >100。
- 与已杀亲戚的区别：与 TOM 月末效应（月内时点）、税损一月反转（1 月）机制不同（本条是半年季节）；与 r9-weekly-downweek-bounce（周频反弹）不同。
- 若 DTB3 拉取失败：fallback 为 SHY 现金腿 + 窗口改 2002-11 起，则腿数 96+1=97 <100 → 直接判 blocked（不硬测），并如实记录。

### 03 r10-fx-carry-g10 — G10 外汇 carry（long 最高息 3 / short 最低息 3，月调）
- 来源：Lustig, Roussanov & Verdelhan (2011), "Common Risk Factors in Currency Markets", Rev. Financ. Stud. 24(11)。论文原样：按远期折价分 6 组、货币池 up to ~37 币；本条为 practitioner 简化：G10 9 币、top3/bottom3，需在 notes 写明不是 literal 复现。链接：SSRN abstract 1139447。
- 规则：每月末，按 CIP 隐含远期折价 ≈ (r_foreign − r_US) 排序 9 个 G10 货币（EUR/JPY/GBP/CHF/CAD/AUD/NZD/SEK/NOK），用上月末 3M 同业拆息（FRED IR3TIB01*，修正 r2 的当月利率 lookahead）；做多最高息 3 只、做空最低息 3 只，等权，持 1 个月。月收益 = 即期变动（USD 计价）+ (r_f − r_us)/12 计提。利率缺失的货币当月不参与排序（最少 7 币，沿用 r2 做法）。
- 数据：FRED DEX* 即期（日度，取月末）+ IR3TIB01* 3M 利率（月度）。
- 窗口：1999-03-31→2026-10-31（EUR 1999-01 起；与 r2-fx-momentum 同窗口起，323 个月）。含 2008/2020。
- 频率：月收益（12）。分割点：共 332 个月，筛选 266 个月 1999-03→2021-04，留出 66 个月 2021-05→2026-10。
- 腿数：月调 6 个仓位，换手计实际开平腿数，预期 >1000。
- 与已杀亲戚的区别：与 r2-fx-momentum（按过去 1 个月收益率排序）信号正交（r2 notes：两者月收益相关 -0.082）；carry 在 r2 里只是 baseline 脚注（+108.20%，Sharpe 0.428，全窗口、无分段/留出），从未按新门正式测过。本轮是首次正式预注册测试，且修正了利率 lookahead。
- 预期死因候选：全窗口 Sharpe 已知约 0.43 档，门约 1.0，门差大；2020-03 carry 崩盘拖累熊市段。

### 04 r10-sector-strev-1w — 行业 ETF 周频短期反转（long 上周最差 3 / short 上周最好 3）
- 来源：Jegadeesh (1990), "Evidence of Predictable Behavior of Security Returns", J. Finance 45(3), 881–898（月度反转）；Lehmann (1990) 周频版。解读：https://alphaarchitect.com/quantitative-momentum-research-short-term-return-reversal/
- 规则：universe = 9 只原始 Select Sector SPDR（XLB/XLE/XLF/XLI/XLK/XLP/XLU/XLV/XLY；1998-12-16 成立；剔除 XLRE/XLC 保窗口一致）。每周五收盘，按过去 5 个交易日复权收益排序；做多最差 3 只、做空最好 3 只，等权，美元中性，持 1 周，下周五收盘再平衡。
- 窗口：1999-01-04→2026-10-30（约 27 年，周频）。含 2000–02/2008/2020/2022 熊市。
- 频率：周收益（52）。分割点：按周数切，前 80% 周为筛选段（1999-01→2021-06），后 20% 为留出段（2021-07→2026-10），周数以实际交易周计，动手前定死。
- 腿数：每周调仓最多 12 腿，预期 >1000。
- 与已杀亲戚的区别：与 r6-sector-xsmom-top3（行业动量 top3）同一 universe、相反符号（动量买赢家、反转买输家），交易方向完全相反；与 r5-pca-residual-reversal（因子残差反转）信号不同（本条用原始收益率）；与 52wh 择时（单标的时间序列）不同。
- 局限声明：做空行业 ETF 的借券成本不在 5bps 模型内（流动性 ETF，成本小但非零）；周频换手高，每周成本约 0.1%（年化 ~5%），若反转幅度小于成本即为死因。
- 预期死因候选：sector 层面反转幅度远小于个股层面（文献 1%+/周是个股），成本吃掉 edge；2020-03 等趋势市反转腿被碾压。

### 05 r10-bab-splv-sphb — Betting Against Beta，ETF 版（long SPLV / short SPHB，beta 中性化，月调）
- 来源：Frazzini & Pedersen (2014), "Betting Against Beta", J. Finance Econ. 111, 1–25（BAB 因子 1926–2009 Sharpe 约 0.75）。链接：https://pages.stern.nyu.edu/~afrazzin/pdf/Betting%20Against%20Beta%20-%20Frazzini%20and%20Pedersen.pdf
- 规则（主规格）：每月末，按过去 up-to-12 个月日收益（上市初期 expanding，最少 3 个月）估算 SPLV 与 SPHB 对 SPY 的 beta；低 beta 腿加杠杆至 beta=1、高 beta 腿降杠杆至 beta=1（权重 = 1/beta，两腿 beta 中性）；月调。首次调仓 2011-09 月末（SPLV/SPHB 2011-05-05 上市，满 3 个月数据后）。
- 频率：月收益（12）。窗口：2011-09-01→2026-10-31（15.2 年，刚过月频 ≥15 年下限）。含 2020 暴跌与 2022 熊市。
- 分割点：共 182 个月，筛选 146 个月 2011-09→2023-10，留出 36 个月 2023-11→2026-10。
- 腿数：月调 2 腿，预期 ~360。
- 预注册稳健性（报告、不作判决依据）：美元中性 100/100 版（long SPLV / short SPHB 等美元权重）。
- 局限声明：(1) SPLV 按 realized vol 选、SPHB 按 beta 选，与论文"个股按 beta 排"的排序变量不完全一致，是代理实现；(2) 窗口刚过 15 年下限；留出段（2023-11→2026-10）内无 ≥20% 熊市，熊市段检验主要落在筛选段；(3) 做空 SPHB 的借券成本不在 5bps 模型内。
- 与已杀亲戚的区别：机制是杠杆约束导致高 beta 资产被系统性高估（Black 1972 beta 套利），与 QMJ（质量/盈利）、TSMOM（时间序列动量）、r7-invvol-unlevered（跨资产按波动率倒数配权、无 beta 中性化、无做空高 beta）均不同。
- 预期死因候选：留出段为强牛市，SPY Sharpe 门高（>1.7 档），BAB 低 beta 腿 beta 缺口大；Novy-Marx & Velikov (2018) 质疑 BAB 收益部分来自 rank-weighting 与小盘/盈利 tilt，ETF 版避开小盘、检验更干净但也可能更弱。

## 3. 执行顺序
同一时间只 1 条 in_progress；按 01→05 顺序测；测到合规的就停下，更新 catalog，走 yingliupabot 发布（发布前再次 pull-check + 校验 JSON）。

## 4. 失败→抢救循环（本轮新 killed 各一次）
每条 killed 在 notes 写清失败原因（哪段门不过、门差、机制诊断），然后按原因抢救一次（改机制/参数，或把真实存在的成分与另一信号组合成新条目走完整流程）；一看就不可救（无信号、幅度 < 成本、改法收敛到已杀条目）的趁早放弃，放弃理由写进 notes。简报每条 killed 一行：失败原因 + 抢救尝试（新条目 id）或放弃理由。
