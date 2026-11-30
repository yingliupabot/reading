# PRE_REGISTER — 2026-11-12 日报轮次（r16）

定死于任何回测数字之前。窗口/成本/门沿用现行规范：成本单边 5bps；
Sharpe rf=0；相对门 = 同期 SPY buy-and-hold Sharpe + 0.5，绝对门 0.6，
有效门 = max(0.6, SPY+0.5)；窗口先切前 80% 筛选段 / 后 20% 留出段
（按 native 观测数，lib.report 的 split80，动手前定死）；
熊市段 = 窗口内 SPY 回撤 ≥20% 的时段（日收益 √252）；交易数 <100 判 blocked。
月频执行惯例：月末收盘判定、次月第一个交易日收盘执行（与 r14/r15 一致）。
周频执行惯例：信号日收盘判定、次交易日收盘执行（除非下文明写开盘执行且有开盘价数据）。
月末取交易日时禁用 pd.offsets.MonthEnd 偏移（r15 教训：用月末清单位置取 (m, 下一月末] 的交易日）。

## 0. Pull-check（2026-11-12 03:44 PST）
- live catalog：`yingliupabot/reading` main `trading-ideas/ideas/catalog.json`，
  updated 2026-11-11，总计 178 条（killed 154 / published 12 / backlog 12），
  末条 r15-oops-longonly，与 11-11 发布后（commit 11c7192）一致，无第三方新提交。
- lyra-killed.json：21 条，与 11-09/11-10/11-11 一致。
- 重筛已关闭（步骤 2 不重复）。

## 0b. Backlog（12 条，全部仍 blocked，不重复测）
p8-credit-spread（需用户 FRED key）、r3-attention-reversal（Google 411）、
r5-short-interest-crosssection（FINRA 历史约 5 年）、
r5-mortgage-homebuilder-rotation（69 腿）、r5-pead-microcap（需 WRDS/IBES）、
r6-spy-tlt-relmom（61 腿）、r11-dogs-dow（stooq 批卡过期，Tiingo/EODHD 三选一等用户定）、
r12-mom-rsi-vix（12 笔）、r12-tqqq-qqq-band（约 30 笔）、
r13-noise-area-nq（需 NQ 1 分钟数据）、r15-stacked-trend（47 腿）、
r15-fed-model（2 次切换）。待用户定仍不动：Supertrend 3D vs PutWrite 二选一、
lyra 21 条是否纳入重筛、cash-and-carry 测量局限 (a)/(b)。

## 0c. 截面个股测试的 survivorship bias 披露（Clenow / De Bondt-Thaler / Darvas / NR7 / CANSLIM 共用）
- panel：r15 的 panel_close.pkl（现成分股 S&P 500，516 只）+ 本轮新下的
  panel_ohlcv.pkl（同 516 只，OHLCV，2006-01-01 → 2026-11-12，0 失败）。
  退市/被剔除的股票不在 panel 里，属 survivorship bias，方向上有利于策略。
  因此：killed 判决是稳健的（带有利 bias 都过不了门）；若某条意外过门，
  结论必须带 bias caveat，不得直接记为合规 win，须另做稳健性说明。notes 里逐条写明。

## 候选队列（按优先级）
1. r16-gtaa-weekly — Quantpedia Active Dual Momentum GTAA 周频版
2. r16-gpm — Generalized Protective Momentum（Keuning & Keller 已发表规则版）
3. r16-split-lookback — Split-Lookback Momentum Pair（先数交易数）
4. r16-trinity — Trinity As Published（Faber 2016，无 tilt 版；区别最弱，排后但仍测）
5. r16-debondt-thaler-3y — De Bondt & Thaler (1985) 三年长期反转
6. r16-clenow — Clenow《Stocks on the Move》回归斜率动量
7. r16-darvas — Darvas 箱体突破
8. r16-nr7 — Crabel NR7 窄幅突破（日线摆动版）
9. r16-ocrp — Orthogonal Cluster Risk Parity（Varadi 2026，默认 ERC 版）
10. r16-paa — Pragmatic Asset Allocation（Quantpedia tranching 原版；先数交易数）
11. r16-canslim — O'Neil CANSLIM 成长筛选月频版（EDGAR 数据工作量最大；预算不够则延期到下一轮，不硬赶）

## r16-gtaa-weekly 预注册
来源：Quantpedia, Sona Beluska, 2026-05-22，数据至 2026-03-25。
标的（9 只）：SHY、IEF、UUP、GLD、USO、SPY、EFA、QQQ、EEM。
信号（周频）：每周三收盘算两组动量——每只 ETF 的 10 周 RoC 与 25 周 RoC
（RoC = 当期复权价 / N 周前价 − 1）。
执行：两个子策略各 50% 权重。子策略 A：按 10 周 RoC 取前 3；子策略 B：按 25 周
RoC 取前 3；每个子策略内前 3 等权（各 1/3）。绝对动量过滤：某只入选 ETF 若其
对应 lookback 的 RoC ≤ 0，该份仓位不投、按 BIL 收益计（与 Quantpedia 原文
“0% 现金”的偏差：本库现金腿惯例记 BIL，notes 里写明）。
执行时点：周三收盘判定、次交易日（周四）收盘执行——与原文“weekly rebalancing
at Wednesday's close”的收盘执行表述一致，次交易日收盘是本库周频惯例（r15 同款），
不事后挑。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数。
窗口：周频 2007-01 → 2026-11（USO 2006-04 上市 + 25 周 warmup，首次信号约 2006-10；
取 2007 年起约 19 年；含 2008、2020、2022 熊市）。分割点：周收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 周收益。
与已杀条目区别：r7-gtaa-absolute-momentum（Faber 月频、10 月均线、5 资产 Ivy）、
r8-gtaa-score（月频分数暴露）同族，但差异实质：周频 vs 月频、双 lookback 50/50 混合
vs 单一 10 月均线、9 只宇宙含 USO/UUP/QQQ、绝对过滤逐只进现金而非整组合切换。
另与 r15-five-asset-mom（月频、5 只、多窗口平均得分取前 3、无现金门）不同。

## r16-gpm 预注册
来源：BestFolio 研究博客，2026-09-11 首发、2026-10-12 重写（改回 Keuning & Keller
已发表规则）、2026-10-18 更新。
标的（12 只风险资产）：SPY、QQQ、IWM、VGK、EWJ、EEM、VNQ、DBC、GLD、HYG、LQD、TLT。
Step 1 打分：每只风险资产原始动量 = 1、3、6、12 个月总收益的平均值；再乘以
(1 − corr) 调整——corr = 该资产过去 12 个月月收益与 12 只等权组合过去 12 个月
月收益的 Pearson 相关系数。得分 = 动量均值 × (1 − corr)。
Step 2 数正数：n = 得分 > 0 的风险资产只数。保护份额 = (12 − n)/6：
n=12 时 0%，每少一只正分多 1/6，n=9 时 50%，n ≤ 6 时 100%。
剩余份额在得分最高的 3 只风险资产间等分。
保护腿：IEF 与 SHV 用同样方法打分（动量均值 × (1 − corr)），持有得分较高者、
100% 保护份额投它。预注册假设：保护腿的相关系数参照系定为与 12 只风险资产
等权组合的 12 个月月收益相关（与风险资产同一参照系），notes 里写明；动手前定死、不事后挑。
执行：每月月末算分，次月第一个交易日收盘执行；月频再平衡。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数。
窗口：月频 2009-01 → 2026-11（SHV 2008-01 上市 + 12 个月打分 warmup，首次信号约
2009-01；17 年；含 2020、2022 熊市；2008 熊市因 SHV 未满 warmup 不在窗口内，notes 写明）。
分割点：月收益序列前 80% / 后 20%。SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别：库里没有“相关系数调整的动量分 + 广度缩放保护”条目。最接近
r14-kda、r7-gtaa-absolute-momentum、r15-five-asset-mom，但 GPM 的两点机制全新：
得分乘 (1 − corr)；保护份额随正分资产数连续缩放（1/6 步进），不是 0/100 二值切换。

## r16-split-lookback 预注册
来源：BestFolio 2026-10-27 五动量批次；策略页 Split-Lookback Momentum Pair。
标的（6 只）：SPY、EFA（代 IEFA，IEFA 2012-10 才上市，BestFolio 自己也用 EFA 作
上市前 stand-in；本库直接用 EFA，notes 写明）、SCZ、GLD、TLT、TIP。
执行：组合分两个独立的 50% sleeve。慢 sleeve：按 12 个月收益在 6 只中取第 1 名，
必须跑赢 BIL（12 个月收益 > BIL 同期收益）才持有，否则该 50% 持 BIL。
快 sleeve：按 1、3、6 个月收益的平均值取第 1 名，同样必须跑赢 BIL，否则该 50% 持 BIL。
两 sleeve 各持一只（可能相同、可能不同；相同时即集中、不额外对冲）。
频率：月频，每月月末算分、次月第一个交易日收盘执行。
成本：每次换仓按换手名义 × 单边 5bps。先数交易数：每月每 sleeve 最多 1 笔换仓，
预估 20 年约 120–240 笔，临界偏上；<100 直接 blocked。
窗口：月频 2008-12 → 2026-11（SCZ 2007-12 上市 + 12 个月 warmup，首次信号约
2008-12；18 年；含 2020、2022 熊市）。分割点：月收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别：与本轮 r16-gtaa-weekly 同属“双 lookback 50/50 混合”家族，亲缘明写：
月频 vs 周频、每 sleeve 只持 top-1（集中）vs 每子策略持 top-3、6 只宇宙 vs 9 只宇宙、
绝对过滤是“整 sleeve 切 BIL”vs“逐只落选进现金”。与 r15-five-asset-mom（月频 top-3、
无现金门）与 p2-dual-momentum-gem（月频、3 只、二选一）也不同。

## r16-trinity 预注册
来源：Meb Faber, “The Trinity Portfolio” (Cambria, 2016-07 白皮书，BestFolio 标注原发表
2015-11-04）；BestFolio 11 月批次“As Published”版（无 tilt）。
固定一半（50%）：按 Faber 全球资产配置（GAA）权重买入持有、每年 12 月重置回目标权重：
美股 18%、发达市场股票 13.5%、新兴市场股票 4.5%、美国公司债 19.8%、长期国债 13.5%、
外国政府债 14.4%、TIPS 1.8%、大宗商品 5%、黄金 5%、REITs 4.5%。
战术一半（50%）：每月月末，对同一批 10 只资产按 1、3、6、12 个月收益的平均值打分，
取前 5；每只占组合的 10%（即战术一半的 20%），仅当其价格高于 10 个月均线时持有，
否则该 10% 份额持 BIL；次月第一个交易日收盘执行。
基金（无 tilt 版）：SPY、EFA、EEM、LQD、TLT、BWX、TIP、DBC、GLD、VNQ。
预注册说明：(a) 大宗商品用 DBC（本库惯例；Tactfolio 复核用 GSG，动手前定死用 DBC、不事后换）；
(b) Faber 原版对美股/国际股有价值+动量 tilt，BestFolio 明言 plain index funds 复制不了、
其 As Published 版已去掉 tilt，本候选跟 BestFolio 版、测无 tilt 版，notes 写明。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数。
窗口：月频 2008-10 → 2026-11（BWX 2007-10 上市 + 12 个月动量 warmup，首次战术信号约
2008-10；18 年；含 2020、2022 熊市；2008 熊市大部不在窗口内，notes 写明）。
分割点：月收益序列前 80% / 后 20%。SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别（诚实标注：本轮区别最弱的一条）：结构上是 r7-gtaa-absolute-momentum
（100% 战术）与 r7-permanent-portfolio（100% 固定等权多资产）的 50/50 拼合。
但仍算独立策略的三点：固定一半不是等权、是 Faber 的 GAA 权重；战术一半打分是
1/3/6/12 月平均（r7-gtaa 是单 10 月均线二值门）；这是 Faber 2016 已发表的独立策略、
有自己的样本外记录（2015 年后）。判决时如实记这一亲缘。

## r16-debondt-thaler-3y 预注册
来源：De Bondt & Thaler, "Does the Stock Market Overreact?", Journal of Finance 40(3), 1985。
标的：panel 内个股（S&P 500 现成分股，见 0c；原版用 CRSP 全 NYSE，notes 写明 universe 差异）。
形成期：过去 36 个月累计市场调整超额收益（个股 36 个月收益 − 同期 SPY 收益）。
频率：月频。每月末按形成期收益排序：做多过去 36 个月最差的 35 只（输家），
做空过去 36 个月最好的 35 只（赢家），等权。
持有期：36 个月，每月滚动形成新组合（36 个重叠组合并行，Jegadeesh–Titman 式重叠法）。
仓位：多空等额，零成本组合（报多空组合收益 + 多头腿单独收益）。
执行：月末收盘判定、次月第一个交易日收盘执行。
成本：每月新开 1/36 组合（多空两腿）+ 到期平仓 1/36 组合，按换手名义 × 单边 5bps。
窗口：月频数据 2006-01 → 2026-11，实际交易起点 2009-01（36 个月形成期前置）。
分割点：月收益序列前 80% / 后 20%。SPY baseline：同期 SPY buy-and-hold 月收益。
交易数 = 每月调仓腿数（数千）。
与已杀条目区别：r15-week-reversal（1 周形成/1 周持有）时间尺度差两个数量级，
机制是长期过度反应而非短期流动性反转；r3-taxloss-january 是日历效应（只做 12 月/1 月），
本条是全年滚动的 36 个月反转，只在“一月集中”上有交集（原论文也指出输家超额收益集中
在一月，notes 写明）；r3-fallen-angels（published）是事件驱动（指数剔除/强制抛售），
不是价格过度反应。

## r16-clenow 预注册
来源：Andreas F. Clenow《Stocks on the Move》（2015）；规则三处互证：
Teddy Koker 2019-05-19、TraderMarkus 2022-01-18、QuantConnect 论坛。
标的：panel 内个股（S&P 500 现成分股，见 0c；书中 universe 即 S&P 500）。
动量分：对过去 90 日对数收盘价做指数回归（log price 对时间回归），
年化斜率 = exp(斜率×252) − 1，再乘以该回归的 R²。
频率：每周交易一次，周三收盘判定、次交易日（周四）收盘执行。
买入：仅当 SPY 收盘价高于其 200 日均线时才开新仓；低于则只卖不买（不主动清仓）。
资格过滤：剔除收盘价低于 100 日均线的股票；剔除过去 90 日内出现过 ≥15% 跳空缺口的股票
（缺口 = 当日开盘 vs 前日收盘，|open/prev_close − 1| ≥ 15%，用 panel OHLC）。
卖出（每周检查）：持仓股跌出动量排名前 20%、或跌破 100 日均线、或出现 ≥15% 缺口、
或离开指数（panel 内无此情形），即卖出。
买入：用卖出腾出的现金，按动量分从高到低买入，直到现金用完（无固定只数上限）。
仓位：ATR 风险平价 sizing——每只股数 = 账户价值 × 0.1% / 该股 20 日 ATR；
每两周（隔周）按最新 ATR 重算仓位大小。注意：这不是等权组合，每只持仓的日波动
对账户的贡献约相等。Finetiq 版“取前 25 只”是其自加参数，不采用。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数（数千）。
窗口：周频 2006-01 → 2026-11（约 20 年；含 2008、2020、2022 熊市）。
分割点：周收益序列前 80% / 后 20%。SPY baseline：同期 SPY buy-and-hold 周收益。
与已杀条目区别：与 r15-minervini-template 同属“个股截面动量选股”家族，但机制不同——
Minervini 是 8 条件模板过滤 + 等权取前 20；Clenow 是单一连续动量分（回归斜率 × R²）
排序 + 前 20% 持有 + ATR 风险平价 sizing + SPY 200 日开仓门，无模板、无等权、无固定只数。
另与 r2-volmanaged-momentum（25 组合 12–1m 收益截面动量 + 波动率管理）不同：
信号是 90 日回归斜率质量分而非 12–1m 累计收益，sizing 是 ATR 风险平价而非波动率缩放。

## r16-darvas 预注册
来源：Nicolas Darvas《How I Made $2,000,000 in the Stock Market》（1960）；
规则按 genianalysis / investingpaths 的三日确认版钉死。
标的：panel 内个股，日线 OHLC + 成交量（panel_ohlcv.pkl）。
箱体构造：(1) 股票先创新 52 周高才进入候选；(2) 箱顶 = 该高点随后 3 个交易日
未被超越即确认；(3) 箱底 = 箱顶确认后回落中、连续 3 个交易日未创新低的最低点；
(4) 若箱底确认前价格先突破箱顶，该箱作废、从新高点重算。
买入：收盘价突破箱顶（收盘确认，非盘中刺破），且突破当日成交量高于 20 日均量；
次日开盘买入（用 panel 开盘价执行）。
止损：买入同时设止损于箱底下方一档（箱底价 × 0.99）；止损是结构位、不是百分比。
持有与加仓：上涨过程中形成新的更高箱体时，止损上移至新箱底下方；不设止盈目标，
任由止损决定出场。加仓一腿省略（只测首仓）。
卖出：收盘价跌破当前箱底即出场；或触发止损（以当日 low 触及止损价判定，执行价为止损价）。
频率：日频扫描、事件驱动；仓位：每次信号一只股、等权重轮换（多信号同日出现时
按突破幅度排序取前 5 只；其余信号丢弃不追）。同一时间最多持有 5 只，每只等权 20%。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数。
窗口：日频 2006-01 → 2026-11（约 20 年；含 2008、2020、2022 熊市）。
分割点：日收益序列前 80% / 后 20%。SPY baseline：同期 SPY buy-and-hold 日收益。
与已杀条目区别：与 sweep-donchian（唐奇安通道）确有亲缘（investingpaths 明言机械骨架
即 Donchian 突破），但四点区别够分家：(1) universe 门：只看创新 52 周高的股票；
(2) 箱体构造：3 日确认的高/低点，不是固定 20 日窗口的最高/最低价；
(3) 退出：箱底破位 + 逐箱上移的跟踪止损，无固定反向通道出场、无止盈目标；
(4) 放量确认：突破须放量（>20 日均量）。另与 r13-52wh-gh（52 周高点邻近度截面动量，
6 个月重叠持有）不同：那是按邻近度排序持有 6 个月，本条是单只突破入场 + 箱底跟踪止损。
notes 里须写明与 sweep-donchian 的亲缘。

## r16-nr7 预注册
来源：Toby Crabel《Day Trading With Short Term Price Patterns and Opening Range
Breakout》（1990）；规则按 Clear Tape 的日线摆动版钉死（Crabel 原版日内 ORB
因无免费分钟线 10–20 年数据而不用）。
标的：panel 内个股，日线 OHLC（panel_ohlcv.pkl）。
信号日（setup）：当日 range（high − low）严格小于过去 6 日中每一日的 range
（即 7 日最小，含当日；并列不算）；或当日为内含日（inside day：high 低于昨日 high
且 low 高于昨日 low）——二者满足其一即为信号日。
趋势过滤：信号日收盘价 > 50 日均线，且 50 日均线 > 200 日均线（只做多头方向）。
入场：信号日次日收盘价高于信号日 high 时，按该收盘价买入；若次日未突破，信号作废。
止损：信号日 low 下方一档（low × 0.99）；入场后 ATR 跟踪止损接管——
止损 = 22 日最高价 − 3 × ATR(22)，二者取高者（只上移不下移）。
目标：入场价 + 2R（R = 入场价 − 初始止损距离）；当日 high 触及目标即按目标价出场。
出场优先级：先到先出——2R 目标、止损/ATR 跟踪止损任一触发即出场。
频率：日频扫描、事件驱动；仓位：每次信号一只股，同日多信号按信号日 range 最小者
优先取前 5 只等权（其余信号丢弃不追）。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数。
窗口：日频 2006-01 → 2026-11（约 20 年；含 2008、2020、2022 熊市）。
分割点：日收益序列前 80% / 后 20%。SPY baseline：同期 SPY buy-and-hold 日收益。
与已杀条目区别：最接近 sweep-donchian（20 日通道突破）——NR7 是波动收缩后的突破
（7 日最窄 range + 趋势过滤 + 2R 目标 + ATR 跟踪止损），Donchian 是固定窗口通道突破、
无目标位、无趋势过滤，信号逻辑不同。r13-30d-high（30 日高点接近度截面，5 日持有）
是按邻近度排序的截面策略，本条是单只波动收缩事件驱动。r15-oops-spy 是缺口形态，
与窄幅收缩无关。lyra 的 spy-intraday-breakout-continuation 是分钟线日内突破延续，
本条是日线摆动版、个股截面，不重合。

## r16-ocrp 预注册
来源：David Varadi, CSS Analytics, 2026-10-04 原文；BestFolio 11 月批次策略页（默认版）。
标的（12 只）：SPY、EFA、EEM、EWJ、IEF、TLT、LQD、HYG、TIP、DBC、GLD、IYR。
数据与再平衡：每月月末，用过去 252 个交易日的日算术收益率算权重，次月第一个交易日
收盘执行；始终满仓、无杠杆、无现金门。
Stage 0 — 去重：在日算术收益上做三轮确定性剔除：(1) |相关系数| ≥ 0.995 的精确复制品
（去反向、去杠杆，保留与宇宙其余部分正向、波动率最低者）；(2) 对每只幸存者做其余
幸存者的非负最小二乘（NNLS，收益与其取负各做一次），R² ≥ 0.995 即视为无空头的
正线性组合而剔除；(3) |相关系数| ≥ 0.98 的近重复再过一遍，保留波动率最低的代表。
下游只用幸存者。
Stage 1 — 找因子（OMP）：幸存者标准化为单位波动率，等权平均得“等风险宇宙指数”；
用正交匹配追踪贪心选股：每步选与当前残差最相关的资产、OLS 重拟合，累计解释方差
达到 95% 即停；随后做 backward-elimination：删掉任一后仍能达到 95% 目标的因子
（默认保留此步）。选出的资产即因子（通常 3–5 个）。
Stage 2 — 分组：每只幸存者分到与其相关系数最高的因子名下，形成聚类。
Stage 3 — 配置：组内做等风险贡献（ERC，循环坐标下降求解、不求逆），组间对组复合
收益再做一次 ERC。整个流程不求逆协方差矩阵。
版本选择：测默认 ERC 版（Varadi 表中 12-class Sharpe 1.11），不测 Stage 4 的 Woodbury
最小方差变体（Sharpe 1.18，那是另一个变体）。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数（月频约 216 次调仓）。
窗口：月频 2008-04 → 2026-11（HYG 2007-04 上市 + 252 日 warmup，首次调仓约 2008-04；
18 年；含 2008、2020、2022 熊市）。分割点：月收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别：库里没有聚类风险平价条目。最接近 r2-risk-parity-levered（加杠杆多资产
risk parity + vol target）与 r7-invvol-unlevered（无杠杆逆波动率）——两者都是“对单只
资产做风险平价/逆波动率”，没有聚类、没有去重、没有因子锚定。OCRP 的机制
（Stage 0 去重 + OMP 找正交因子 + 组内组间双层 ERC）是全新的。
notes 须记：BestFolio 同期有一篇周五 write-up 唱反调（跑输 60/40、真实 ETF 上去重松动），
结论里如实记，不构成筛掉理由。

## r16-paa 预注册
来源：Quantpedia, Radovan Vojtko et al., “Pragmatic Asset Allocation Model for
Semi-Active Investors”（2023-12/2024-01 成文，数据 1927-12 至 2023-08）。
注意：不用 BestFolio 2026-10-27 五动量批次里的同名简化版（7 只 ETF、复合动量取前 3、
月频，与 r15-five-asset-mom 过近）。本候选是 Quantpedia 原版（分 tranche + 季度调仓 +
12 个月持有期 + 收益率曲线门 + 对冲组合 + 止损）。
标的（ETF 版）：QQQ、ACWI、EEM、IEF、GLD、BIL。
分 tranche 结构：组合分 4 个等权 tranche（各 25%）。每个 tranche 每年只调仓一次、
持有 12 个月；四个 tranche 的信号日错开在季度末（12-31、03-31、06-30、09-30），
执行日为信号日后 1 个月（即 01-31、04-30、07-31、10-31，原文明确 1 个月等待期）。
每个 tranche 的配置（信号日算、执行日投）：(1) 动量：在 QQQ/ACWI/EEM 三只中取
12 个月动量（当月价/12 个月前价 − 1）最高的前 2 只；(2) 趋势过滤：只持有当月价
高于过去 12 个月均价（12M MA）的资产，否则剔除；(3) 每只入选资产占 tranche 的一半
（即组合的 12.5%）；若只 1 只通过趋势过滤，另一半（12.5%）进对冲组合；若 0 只通过，
整个 tranche（25%）进对冲组合；(4) 收益率曲线门：若 3 个月美债收益率 > 10 年期
美债收益率（FRED 月频：DGS3MO vs DGS10），整个 tranche 进对冲组合、不投股票；
(5) 对冲组合：对 GLD/IEF/现金三者重复同样的“动量前 2 + 趋势过滤”做法（现金的动量
与趋势恒为 0、恒通过，即现金是保底入选者；GLD/IEF 按 12 个月动量排名、月价 > 12M MA
才持有），等权分对冲组合的份额；(6) 止损：只在季度末检查日（12-31、03-31、06-30、
09-30）检查——tranche 内持有的资产若此时月价已跌破 12M MA，在下一个 tranche 执行日
（下个月末）卖出、转入对冲组合，不等到 12 个月持有期满；不在季度检查日之外交易。
预注册钉死：(a) ACWI 用 MSCI ACWI ETF（2008-03 上市）作代理，不用 VT；
(b) 止损卖出后所得进对冲组合（按卖出当月对冲组合的构成投），不进纯现金。
成本：每次换仓按换手名义 × 单边 5bps。先数交易数：4 个 tranche × 17 年，
每 tranche 年约 2 买 + 2 卖 ≈ 270 笔（对冲组合切换另计），预计过 100 笔下限；
<100 直接 blocked。
窗口：月频 2009-04 → 2026-11（ACWI 2008-03 上市 + 12 个月动量 warmup，首个 tranche
信号 2009-03、执行 2009-04；17 年；含 2020、2022 熊市；2008 熊市不在窗口内，notes 写明）。
分割点：月收益序列前 80% / 后 20%。SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别：库里没有 tranche/分批持有结构。最接近 r7-gtaa-absolute-momentum
与 r8-gtaa-score（整组合月频一次性调仓）。本条差异实质：季度调仓 + 12 个月持有期 +
4 tranche 滚动；收益率曲线门（3M > 10Y 全切对冲）是库里没有的宏观门
（r10-yield-curve-duration 是用 2s10s 调久期、不是全切开关）；对冲组合本身也是
动量+趋势选出来的（GLD/IEF/现金三选二），不是固定现金。

## r16-canslim 预注册
来源：William O'Neil《How to Make Money in Stocks》（1988，第四版 2009）；阈值按 AAII 引用版。
标的：panel 内个股（S&P 500 现成分股，见 0c）。
频率：月频再平衡（每月末收盘筛，次月第一个交易日收盘执行）。
入选条件（每月末同时满足，缺一不可）：
1. C——最新季度 EPS 同比增长 ≥25%；
2. A——过去 3 年年均 EPS 增长 ≥25%，且 ROE ≥17%；
3. 季度营收同比增长 ≥25%；
4. L——相对强度：12 个月收益率在截面内百分位 ≥80（IBD RS Rating 的免费代理，
   与 r15-minervini-template 的 RS 代理同款，notes 写明是代理不是原版）；
5. N 的可测部分——收盘价在 52 周最高价 15% 以内（price ≥ 0.85 × 52 周高）；
6. M——仅当 SPY 收盘价高于其 200 日均线时才开新仓（低于则只卖不买）。
仓位：入选股按相对强度排序取前 15 只等权；下月再平衡，未通过筛的剔除。
卖出：任一只跌破买入价 7.5% 即止损出场（O'Neil 铁律 7–8%，定死 7.5%）；
另设止盈：涨 20% 卖一半、余下随月频再平衡处理。
数据：Yahoo 日频复权价 + SEC EDGAR companyfacts API（免费、无 key）。
三个数据处理点（动手前定死）：(1) 用披露日（filed 日期）而非财报期截止日取数，防前视；
(2) 10-Q 季度值多为 YTD 累计，需差分还原单季度；(3) XBRL 强制披露自 2009 年起，
有效窗口约 2009–2026（17 年），仍满足 monthly 15–20 年下限，报告里写明窗口起点
是数据可得性决定的、不是 2006。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数（数百）。
窗口：月频 2009-01 → 2026-11。分割点：月收益序列前 80% / 后 20%。
SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀条目区别：最接近 r15-minervini-template（8 条件模板 + RS 代理取前 20）——
重叠在 RS ≥80 与 52 周高点附近两条，但 CANSLIM 的核心是 C/A 两条盈利加速过滤
（EPS 同比 ≥25%、3 年年均 ≥25%、ROE ≥17%），这是基本面信号，不是纯技术模板。
另与 r5-pead-microcap（backlog，微盘财报后漂移）不同：那是公告后漂移、只做微盘；
本条是公告前成长筛选、只做 S&P 500。notes 里须写明与 Minervini 的两条重叠。
N/I 两字母的“新产品/机构持仓”属定性判断，明确省略，只测可钉死的子集。

## 抢救记录（本轮待填）
- 每条 killed 在 notes 里写清失败原因（哪段门不过、门差多大、机制诊断），然后按原因
  抢救一次或写明放弃理由。抢救出的新条目按新点子走完整流程。
- 值得抢救的判定：留出段差 <0.3 或机制有明确可修的单一缺陷；其余放弃。
