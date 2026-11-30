# PRE_REGISTER — 2026-11-11 日报轮次（r15）

定死于任何回测数字之前。窗口/成本/门沿用现行规范：成本单边 5bps；Sharpe rf=0；
相对门 = 同期 SPY buy-and-hold Sharpe + 0.5，绝对门 0.6，有效门 = max(0.6, SPY+0.5)；
窗口先切前 80% 筛选段 / 后 20% 留出段（按 native 观测数，动手前定死）；
熊市段 = 窗口内 SPY 回撤 ≥20% 的时段（日收益 √252）；交易数 <100 判 blocked。
月频执行惯例：月末收盘判定、次月第一个交易日收盘执行（与 r14 Holy Grail/KDA 一致）。

## 0. Pull-check（2026-11-11 03:44 PST）
- live catalog：`yingliupabot/reading` main `trading-ideas/ideas/catalog.json`，updated 2026-11-10，
  总计 164 条（killed 142 / published 12 / backlog 10），末条 r14-verdad-3c，与 11-10 发布后一致，无第三方新提交。
- lyra-killed.json：21 条，与 11-09/11-10 一致。
- 重筛已关闭（步骤 2 不重复）。

## 0b. Backlog（10 条，全部仍 blocked，不重复测）
p8-credit-spread（需用户 FRED key）、r3-attention-reversal（Google 411）、
r5-short-interest-crosssection（FINRA 历史约 5 年）、r5-mortgage-homebuilder-rotation（69 腿）、
r5-pead-microcap（需 WRDS/IBES）、r6-spy-tlt-relmom（61 腿）、r11-dogs-dow（stooq 批卡过期，
Tiingo/EODHD 三选一等用户定）、r12-mom-rsi-vix（12 笔）、r12-tqqq-qqq-band（约 30 笔）、
r13-noise-area-nq（需 NQ 1 分钟数据）。待用户定仍不动：Supertrend 3D vs PutWrite 二选一、
lyra 21 条是否纳入重筛、cash-and-carry 测量局限 (a)/(b)。

## 0c. 截面个股测试的 survivorship bias 披露（H1/H3/H4 共用）
- panel_close.pkl：2026-11-09/10 下载的现成分股（S&P 500 成分，516 只，404 只 2006→2026 全历史）。
  退市/被剔除的股票不在 panel 里，属 survivorship bias，方向上有利于策略（输家被系统性剔除）。
  因此：killed 判决是稳健的（带有利 bias 都过不了门）；若某条意外过门，结论必须带 bias caveat，
  不得直接记为合规 win，须另做稳健性说明。notes 里逐条写明。

## 候选队列（按优先级）
1. r15-week-reversal — Lehmann(1990)/Jegadeesh(1990) 一周短期反转截面（H4）
2. r15-vix-adaptive-mom — VIX Adaptive Momentum Top 1（P1）
3. r15-five-asset-mom — Five-Asset Momentum Rotation（P2）
4. r15-gatev-pairs — Gatev et al.(2006) 距离法配对交易（H1）
5. r15-oops-spy — Larry Williams Oops 日线版 SPY（H2）
6. r15-adaptive-hedge — Adaptive Hedge 对冲工具轮动（独立组合口径，P4）
7. r15-stacked-trend — Stacked Trend Allocator 合成敞口版（P3）
8. r15-minervini-template — Minervini 趋势模板 SEPA 第一关（H3）
9. r15-piard-seasonality — Piard 年度季节性（P5；先按 legs 口径数交易数）
10. r15-fed-model — Fed Model 盈利率差择时（H5；先数切换次数，<100 直接 blocked）

## r15-week-reversal 预注册
来源：Lehmann, QJE 1990；Jegadeesh 1990；Alpha Architect 综述。
标的：panel 内个股（S&P 500 现成分股，见 0c）。
信号（周频）：每周五收盘，按上周收益率（周五收 vs 前一周五收）排序；
做多最低十分位、做空最高十分位，等权。
执行：skip-1-day 变体——周五收盘判定，跳过周一，周二收盘建仓，下周二收盘平仓再平衡。
仓位：每侧 50% 资本（$0.5 多 + $0.5 空 / $1 资本），组合收益 = (R_long − R_short)/2。
成本：每周全仓换手（平旧 $1 + 开新 $1 名义 / $1 资本）× 单边 5bps = 每周 10bps。
窗口：2006-01 → 2026-10（周频，约 1080 周；含 2008、2020、2022 熊市）。
分割点：周收益序列前 80% / 后 20%（程序内 split80）。
SPY baseline：同期 SPY buy-and-hold 周收益。
交易数 = 每周调仓腿数（多空两腿 × 周数，数千）。
与已杀条目区别：r10-sector-strev-1w 是 9 只行业 ETF 层面；本条是个股截面；
r9-weekly-downweek-bounce 是 SPY 单指数择时。机制/层级不同，独立测。

## r15-vix-adaptive-mom 预注册
来源：Andrew Miller, Alpha Architect 2017；David Mesicek 2026 样本外复核；
BestFolio 2026-10 批次（2026-09-21）。
标的：SPY、VXF、EFA、AGG，避险腿 BIL。
信号（月频）：每月末算 VIX 状态——20 日 VIX 均值 >32 → lookback 1 个月；
否则 40 日 VIX 均值 ≤18 → lookback 10 个月；否则 lookback 3 个月。
每只按该 lookback 的总收益排名，持有最高 1 只 100%；若其 lookback 收益 <0 则 100% 持 BIL。
执行：月末收盘判定、次月第一个交易日收盘执行。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数。
窗口：月频 2007-01 → 2026-10（约 238 月；10 个月 lookback 需 2006 年价格 ✓；
含 2008、2020、2022 熊市）。分割点：月收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别：r8-vix-tier 是 VIX 分档降仓（日频）；p2-dual-momentum-gem 是固定 12m 双动量；
本条 VIX 只改 lookback 速度、4 只跨资产相对动量 top1。只测 1x Top 1 版，
不测 BestFolio 2026-10-29 SmartLeverage 1.5x 变体。

## r15-five-asset-mom 预注册
来源：Paper to Profit newsletter (Stuart, 2026)；BestFolio 2026-10-12（更新 2026-10-22）；
框架 Macijauskas and Maditinos (2014)。
标的：VTI、AGG、VNQ、DBC、GLD（5 只）。
信号（月频）：每月末每只得分 = 其 1/3/6/9/12 个月收益率的平均值；排名取前 3。
执行：前 3 等权各 33.3%，每月再平衡；无杠杆、无现金门（防御靠轮进债券/黄金）。
成本：每月换手名义 × 单边 5bps。交易数 = 换仓腿数。
窗口：月频 2007-03 → 2026-10（约 236 月；DBC 2006-02 成立，12m lookback 后首个决策 2007-02；
含 2008、2020、2022 熊市）。分割点：月收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别：r14-holy-grail 是 10 只、单 3m lookback、取前 4 + 金丝雀；
r7-gtaa 是 10m 均线绝对动量；r6-sector-xsmom-top3 是行业截面。
注记：BestFolio 自身披露篮子来自大范围组合搜索、GLD 是挖出来的成分（过拟合警示），
如实记入 notes。

## r15-gatev-pairs 预注册
来源：Gatev, Goetzmann & Rouwenhorst, RFS 2006。
标的：panel 内 404 只全历史个股（见 0c；原论文 CRSP 全市场，免费版用现成 S&P 500 全历史子集，偏差已披露）。
形成期：过去 12 个月。每月末，把每只股票的累计总回报序列归一化到 1，
计算所有配对之间归一化价格的平方偏差和（SSD），选偏差最小的前 20 对。
交易期：随后 6 个月，每月滚动形成新组合（6 个重叠组合，每月启动一个）。
信号（日频）：交易期内，某对价差（归一化价格之差）偏离超过形成期价差标准差的 2 倍，
次日收盘开仓——价差为正做空腿 1 / 做多腿 2（反之亦然），每腿 $1 等额；
价差下次穿越 0 时平仓，或交易期结束强制平仓。
仓位：20 对等权，市场中性多空；6 个重叠组合等权平均为组合日收益。
成本：每对每轮回（开仓 $2 + 平仓 $2 名义）× 单边 5bps。
窗口：日频 2006-01 → 2026-10（形成期需 2005 年价格——panel 自 2006-01-03 起，
首个形成期 2006-01→2006-12，首个交易期 2007-01→2007-06；有效窗口 2007-01→2026-10，
≥10 年 ✓，含 2008、2020、2022 熊市）。分割点：日收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 日收益。
交易数 = 全部配对开仓次数之和（预计数百）。
与已杀条目区别：r7-goog-dualclass-pair 是单对同股不同权、无信号；
r5-pca-residual-reversal 是 PCA 残差截面；r5-merger-arb-spread 是事件驱动。

## r15-oops-spy 预注册
来源：Larry Williams《Long-Term Secrets to Short-Term Trading》Oops 形态（原版日线规则；
TV xtradernet 脚本是日内改编版，不采用）。
标的：SPY 日线 OHLC（Yahoo）。
信号（日频）：
- 多头：当日开盘 < 昨日最低价，且当日最高 ≥ 昨日最低价 → 以昨日最低价为止损买入价建仓。
- 空头：镜像——当日开盘 > 昨日最高价，且当日最低 ≤ 昨日最高价 → 以昨日最高价为止损卖出价建仓。
- 保护止损：多头放在信号当日最低价，空头放在信号当日最高价。
- 退出：First Profitable Open（FPO）——入场后第一个开盘价高于入场均价的交易日，开盘平仓；
  若先触及止损（某日最低 < 多头信号日最低 / 最高 > 空头信号日最高），在该日以止损价平仓。
  同一日开盘先于盘中，FPO 优先于止损。
- 日线近似说明：日内是否触发 stop 无法从日线精确观测，用当日 high/low 是否触及阈值作代理，
  已写明；只做满仓一只标的，信号之间空仓。
成本：每轮回名义 × 单边 5bps × 2（进+出）。
窗口：日频 2006-01-03 → 2026-10-30（≥10 年 ✓，含 2008、2020、2022 熊市）。
分割点：日收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 日收益。
交易数 = 轮回次数（预计每年数十次，20 年数百）。
与已杀条目区别：catalog 无跳空失败形态；sweep-williams-r 是 Williams %R 指标；
r9-weekly-downweek-bounce 是周频择时；r13-tom-day1 是日历效应。

## r15-adaptive-hedge 预注册
来源：Stéphane Renevier；BestFolio 2026-11 批次。
标的（6 只对冲工具）：TLT、DBC、GLD、UUP、FXF、SH；现金腿 BIL。
信号（月频）：每月末每只得分 = 其 1/3/6/9/12 个月收益率的平均值；排名取前 2。
执行：前 2 各 50%；但每只只有在其 5 个窗口收益中至少 3 个为正时才持有，
否则该仓位放 BIL。已持有的对冲工具只要仍排前 3 就保留（hysteresis）。
执行：月末收盘判定、次月第一个交易日收盘执行。
成本：每月换手名义 × 单边 5bps。交易数 = 换仓腿数。
窗口：月频 2007-07 → 2026-10（约 231 月；FXF/SH 2006-06 成立，12m lookback 后首个决策 2007-06；
含 2008、2020、2022 熊市）。分割点：月收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 月收益。
口径说明：按设计它是配在股票组合旁边的袖；按 r2-vxth-tailhedge 先例作独立组合测，
notes 里明写“设计用途是袖、独立测只是可比性口径”，不因“像袖”放水或改门。
与已杀条目区别：库里无对冲工具轮动条目；r2-vxth 是固定 90/10 常数尾部对冲；
p1-vix-term-structure 是 VIX 期限结构 short-vol 轮动。

## r15-stacked-trend 预注册
来源：r/LETFs 2026-08 原帖；BestFolio 2026-11 批次。
标的：SPY、GLD、IEF 三个袖；现金腿 BIL。
信号：每只各跑一条 200 日趋势门，带 ±3% 缓冲带（价格 > 200 日均线 ×1.03 为上、
< ×0.97 为下、之间保持原状态；初始状态：价格 > 均线为上，否则为下）。
执行：每月月末检查三条门；趋势向上的袖持有、向下的袖空仓、三个全下时持 BIL。
- 窗口修正（数据核查后补记，动手前定死）：BIL 自 2007-05-25 才有数据，现金腿与融资成本
  都需要 BIL 收益，决策起点从 2007-01 改为 2007-06-30，窗口 2007-07→2026-10（19.3 年月频 ✓）。
仓位（预注册钉死的合成版）：每个趋势向上的袖记 100% 名义敞口（1 个向上 =100%、2 个 =200%、
3 个 =300%），以无杠杆 ETF 收益 × 敞口倍数合成；超 100% 的部分按 BIL 收益计融资成本，
即组合日收益 = Σ(向上袖的日收益) − (E−1) × BIL 日收益（E 为向上袖数；E=0 时公式给出 BIL 收益）。
notes 里明写这是“堆叠逻辑的无杠杆合成版、非原基金实盘版”（原基金 GDE/NTSX 历史太短，
2006–2026 全窗口无法直接跑）。
成本：每次袖进出按名义变化 × 单边 5bps。交易数 = 袖进出腿数。
窗口：月频检查、日频信号，2007-01 → 2026-10（200 日均线需 2006 年价格 ✓；
含 2008、2020、2022 熊市）。分割点：日收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 日收益。
与已杀条目区别：r7-gtaa 总敞口恒 100%；r7-permanent-portfolio 固定等权；
r8-invvol-tilt / r8-perm-tilt 是固定组合加 equity tilt，不是多袖堆叠。

## r15-minervini-template 预注册
来源：Mark Minervini《Trade Like a Stock Market Wizard》2013 第八章趋势模板。
标的：panel 内个股（见 0c）。
信号（月频）：每月末对 universe 内每只股票检查 8 条，全过才入选：
1. 收盘价 > 150 日均线且 > 200 日均线；2. 150 日均线 > 200 日均线；
3. 200 日均线向上，至少比 1 个月前高；4. 50 日均线 > 150 日均线且 > 200 日均线；
5. 收盘价 > 50 日均线；6. 收盘价比 52 周最低价高至少 30%；
7. 收盘价在 52 周最高价 25% 以内；
8. 相对强度评级 ≥70——IBD RS Rating 是专有数据，用 12–1 个月收益率在截面内的百分位排名 ≥70
   作为免费代理（PRE_REGISTER 写明：代理不是原版）。
仓位：入选股按相对强度（12–1m 收益）排序取前 20 只等权；下月再平衡，未通过模板的剔除；
单只止损 7.5%（Minervini 原版 7–8%，取中值；日线检查，收盘跌破入场价 ×0.925 则次日收盘出场，
该只当月不再入选）。
执行：月末收盘判定、次月第一个交易日收盘执行。
成本：每次换手名义 × 单边 5bps。交易数 = 换仓腿数（月 × 20 只）。
窗口：月频 2007-01 → 2026-10（约 238 月；200 日均线 + 52 周需 2006 年价格 ✓；
含 2008、2020、2022 熊市）。分割点：月收益序列前 80% / 后 20%（按月收益观测数）。
SPY baseline：同期 SPY buy-and-hold 月收益。
范围说明：只测趋势模板选股一关，不含 VCP 突破入场、财报加速、催化剂三腿；
结论只写“趋势模板选股”，不写“SEPA 全系统”。
与已杀条目区别：r13-52wh-gh 是单一 52 周高点邻近度排序；r2-volmanaged-momentum 是截面动量 +
波动率管理；本条是 8 条件联合过滤 + 等权持有。

## r15-piard-seasonality 预注册
来源：Fred Piard 季节性日历；BestFolio 2026-10 批次。
标的：EWS（新加坡）、EWZ（巴西）、EWG（德国）+ BIL。
信号：纯日历——11 月至次年 4 月持有新加坡 + 巴西；10 月至 12 月及 3、4 月持有德国；
其余时间持 BIL。
执行（预注册钉死）：在季国家等权（11–12 月三国各 33.3%，1–2 月新+巴各 50%，
3–4 月三国各 33.3%，10 月仅德国 100%）；不在季月份 100% BIL。
每月初按日历调仓（执行日：每月第一个交易日收盘）。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数（按 catalog 月频惯例“月 × 腿”计；
预估每年约 8 腿 × 20 年 ≈ 160 腿，动手时实数；<100 直接判 blocked）。
窗口：月频 2007-06 → 2026-10（约 233 月；BIL 自 2007-05-25 才有数据，现金腿需要 BIL 收益，
故起点从 2006-01 改为 2007-06，动手前定死；含 2008、2020、2022 熊市）。
分割点：月收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别：r10-halloween 是 SPY 单资产夏冬切换；本条是三国差异化季节日历。

## r15-fed-model 预注册（先数切换次数）
来源：Quantpedia "FED Model"（Asness 2003 式 yield gap 预测回归）。
信号：Yield gap YG = ln(1 + E/P) − ln(1 + Y)，E/P 用 Shiller 数据集当期 E/P，
Y 为 10 年期美债收益率（FRED DGS10 月均值）。
频率：月频。每月末用截至当月的所有历史数据做一元预测回归（超额股票收益 ~ YG，
expanding window），若预测超额收益 > 0 则下月 100% 持有 SPY，否则 100% 持有 SHY。
执行：月末收盘判定、次月第一个交易日收盘执行。
成本：每次切换按名义 × 单边 5bps。交易数 = 切换次数。
**先数规则**：动手前先算 2006–2026 的切换次数；<100 直接判 blocked（记 backlog 条目，
notes 写清切换次数），不硬测；≥100 再走完整流程。
窗口：月频 2006-01 → 2026-10（Shiller 月频数据 + FRED DGS10；含 2008、2020、2022 熊市）。
分割点：月收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别：r11-cape-alloc 是 CAPE 绝对水平线性配置；r10-yield-curve-duration 是
2s10s 曲线斜率 duration 择时；本条信号是盈利率与债收益率之差（跨资产相对估值）。
注记：Quantpedia 自述样本外回测“略负”、alpha 衰减；Shiller 数据每月更新、取数用当月可得最新值，
避免前视（回归只用截至当月的数据）。

## 抢救记录（本轮待填）
- 每条 killed：notes 写清失败原因（哪段门不过、门差多大、机制诊断），然后按原因抢救一次或写放弃理由。
- 11-02 定的值得抢救六项已全部在 r8 测过并 killed，无遗留待抢救项。

## 抢救变体预注册（2026-11-11，抢救前定死，各只试一次）
- r15-gatev-pairs-15s：r15-gatev-pairs 的抢救。诊断：筛选段过（1.143/0.994）、熊市段大胜
  （1.926/-0.438），只败留出段（1.725 vs 门 1.870，差 0.145），机制本身强、门差小。
  改法：入场阈值 2σ → 1.5σ（配对交易文献的标准敏感度：更低阈值 → 更多轮回、更快捕获均值回归），
  其余规则（12m 形成、20 对、6m 交易期、6 重叠组合、次日收盘执行、成本）全部不变。
- r15-five-asset-mom-top2：r15-five-asset-mom 的抢救。诊断：两段都不过但差距中等
  （筛选 0.737/1.125 差 0.387；留出 1.548/1.900 差 0.352），熊市段过；机制方向对、分散稀释了信号。
  改法：持仓前 3 → 前 2（等权各 50%），得分与再平衡规则不变。
- r15-minervini-market：r15-minervini-template 的抢救。诊断：熊市段大败（-0.835 vs SPY -0.438），
  模板全是选股层条件、无市场层开关，熊市里抱着高 beta 成长股挨打；累计 +1094% 胜 SPY +654%
  但 Sharpe 低正是高 beta 双向放大。改法：加市场门——月末 SPY 收盘价 > 其 200 日均线才持有
  模板前 20，否则 100% BIL（该市场方向腿本就是 Minervini 原方法的组成部分，非新发明）。
  其余规则（8 条件、RS 代理、前 20、7.5% 止损）全部不变。
- r15-oops-longonly：r15-oops-spy 的抢救。诊断：双向全败（筛选 -0.931、留出 -0.183、熊市 -1.054），
  但 hunt 文件预注册时已写明“只做多头亦可作为变体”。改法：只做多头信号，空头信号忽略，
  其余规则（触发、止损、FPO、成本）全部不变。
- 放弃抢救：r15-week-reversal（信号方向反了，翻转即 1 周动量、收敛到已杀 r13-30d-high 同族）、
  r15-vix-adaptive-mom（留出段差 1.006，牛市 beta 缺口结构性；现金门是熊市保护的来源）、
  r15-adaptive-hedge（设计用途是袖，独立口径 Sharpe 0.49 远低于门；改成带 SPY 的组合等于另立新策略）、
  r15-piard-seasonality（日历固定、无可优化的机制；BestFolio 自述 2010 年后已大幅跑输 SPY）。

## 本轮发现并修复的 bug（2026-11-11，发布前）
- MonthEnd 偏移陷阱（影响 r15-stacked-trend、r15-minervini-template、r15-minervini-market 三条，
  首版数字全部作废、已重跑）：`m + pd.offsets.MonthEnd(1)` 在 m 不是日历月末时返回当月月末
  而非下月月末；三条脚本的月末取的是“每月最后一个交易日”（常不是日历月末），导致约 30%
  的持有月被静默跳过——stacked 版日收益缺 1464 天（3401 vs 应有 4844），minervini 版缺失月
  被当成 0 收益月（累计 +1094% 低估、最大回撤 -29.67% 低估）。修复：持有月改按月末清单位置取
  (m, 下一月末] 的交易日（holding_days）。修正后数字：stacked 筛选 0.775/留出 1.298/
  熊市 0.863/全窗口 0.894、累计 +1975.65%（原 +984.89%）；minervini 筛选 0.681/留出 1.161/
  熊市 -0.755/全窗口 0.798、累计 +2107.46%（原 +1093.73%）、最大回撤 -47.69%（原 -29.67%）；
  minervini-market 筛选 0.970/留出 1.006/熊市 -0.008/全窗口 0.936、累计 +1986.42%（原 +608.27%）。
  三条判决不变（stacked 仍 blocked 47 腿；minervini 与 market 仍 killed）。教训：月末取交易日时
  禁用 MonthEnd 偏移；resample("M") 的日历月末标签脚本（vix-adaptive、five-asset、
  adaptive-hedge）不受影响，因其 m 本就是日历月末。
- r15-adaptive-hedge：UUP 历史自 2007-03 起，2007-07→2008-02 的 12 个月收益为 NaN，
  首版 np.mean 得 NaN 分、排序未定义；修复为 nanmean + 按可用窗口计正收益个数。
  修正后筛选段 0.418→0.477、累计 +136%→+170%，判决不变。
- r15-week-reversal：panel 联合日历含周末与非美假日（如 2017-07-04），首版按 panel 日历
  取周五/周二会撞上 SPY 无价日；修复为准 SPY 日历重排 panel。另 2006-04-14（耶稣受难日）
  不在交易日历，W-FRI 重采样标签已过滤。
- r15-fed-model 计数：multpl 月首日期与月末重采样无精确匹配，reindex 后 ffill 传不到值
  （全 NaN）；修复为 reindex(method='ffill')。
- Shiller 原始 xls 已 404（shillerdata.com 与耶鲁 econ.yale.edu 均不可达），Fed Model 的 E/P
  改用 multpl 月度盈利收益率表（1871 年起）；DGS10 用 FRED fredgraph.csv。
