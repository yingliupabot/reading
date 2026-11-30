# PRE_REGISTER — 2026-11-10 日报轮次（r14）

定死于任何回测数字之前。窗口/成本/门沿用现行规范：成本单边 5bps；Sharpe rf=0；
相对门 = 同期 SPY buy-and-hold Sharpe + 0.5，绝对门 0.6，有效门 = max(0.6, SPY+0.5)；
窗口先切前 80% 筛选段 / 后 20% 留出段（按 native 观测数，动手前定死）；
熊市段 = 窗口内 SPY 回撤 ≥20% 的时段（日收益 √252）；交易数 <100 判 blocked。

## 候选队列（按优先级）
1. r14-vol-edge — Volatility Edge（Zarattini/Aziz/Mele, SFI WP 25-91, 2025-06-25, rev 2025-10-28）
2. r14-holy-grail — Holy Grail Dual Momentum（Hentea 2020-01, Schwoerer 现金版）
3. r14-stride — STRIDE Turtle 55/20（JAbarca74/stride, 2026-10-19），核心 8 ETF、1x、无杠杆
4. r14-cc-btceth — BTC/ETH cash-and-carry 常开版（WiseQuant, 2019-11→2026-10）
5. r14-stacked-trend — Stacked Trend Allocator（r/LETFs, 2026-08）[弱，备选]
6. KDA As Published / Verdad Countercyclical — 规则细节未钉死（10 基金清单/状态权重），本轮先不测，
   留待规则钉死后再进队列；Delphic 滤波（Sharpe 0.49 < 门）与 SSRN 反转 tilt（纯多空小溢价）
   不是独立候选，只作抢救配料。
   **2026-11-10 补记：KDA 已钉死（见下 r14-kda 节），已测；Verdad 状态权重已钉死
   （BestFolio 策略页 HTML，见 r14-verdad 节），加入队列第 6；Katsanos 仍未钉死
   （TradingView 页面无 Pine 源码、无 80 只清单、无 RSBARS/相关性/成交量阈值），
   本轮不测，记延期。**

## r14-vol-edge 预注册
来源：Zarattini, Aziz, Mele "The Volatility Edge, A Dual Approach For VIX ETNs Trading",
Swiss Finance Institute Research Paper No. 25-91（2025-06-25，rev 2025-10-28）；
规则表以独立复现审计 https://market-graphs.com/praxis/papers/372649 为准（与作者 Substack 摘要一致）。
原文 claim：2008–2025，16.3%/年，Sharpe 1.0（日频口径；月频自相关修正后 0.87），与股票相关性 ~15%。

信号（日频，收盘判定、收盘执行——原文 15:45 信号/MOC 执行，日频收盘近似）：
- eRV30 = std(过去 10 个交易日 SPY 日收益) × √252 × 100
- eVRP = VIX − eRV30
- 期限结构：contango = VIX < VIX3M；backwardation = VIX > VIX3M
- 2×2 表：
  - eVRP > 0 且 contango → short vol，名义 = VIX/100 × 组合
  - eVRP ≤ 0 且 contango → short vol，名义 = 0.5 × VIX/100 × 组合
  - eVRP ≤ 0 且 backwardation → long vol，名义 = VIX/100 × 组合（VXX）
  - eVRP > 0 且 backwardation → 现金（收益 0）
- short vol 工具：XIV（-1x，2011-10-04→2018-02-15，退市前）→ SVXY（-0.5x，2018-02-16→）；
  SVXY 需 2 倍美元金额才得 -1x 敞口（名义 ×2 的美元仓位）。
- **工具替代（2026-11-10 数据核查后补记，规则不变）：XIV 在 Yahoo 已无数据（退市，yfinance
  "possibly delisted"）；stooq 现为 JS PoW 墙，curl 拉不到。改用 SVXY 贯穿 short 腿
  （2011-10-04 起即有，与 XIV 同为 -1x 同一指数至 2018-02-27 收盘；2018-02-28 起 SVXY 改为
  -0.5x——ProShares 公告，tradewize/sixfigureinvesting 双源确认；2018-02-28 起美元仓位 ×2）。
  Long 腿改用 VIXY（Yahoo 自 2011-01-04 连续，与 VXX 同指数 1x；VXX 的 Yahoo 序列自
  2018-01-25 起才有）。XIV 与 SVXY 在 2018-02 事件周的差异（XIV -96% 退市 vs SVXY -83%
  存活）对组合影响约 ≤2pp（仓位仅 VIX/100 ≈ 15–17%），不改变判决方向，注记。**
- 再平衡带 ±2%（按审计）：只有目标权重变化 >2pp 才调仓，否则保持上一日仓位。
- 成本：每次调仓按 |名义敞口变化|（SVXY 按美元仓位变化）× 单边 5bps。
- 现金腿收益记 0（与 Sharpe rf=0 口径一致）。

窗口：日频，2011-10-04 → 2026-10-30（XIV/SVXY 可得起点；≥10 年下限；含 2018-02 volmageddon、
2020-03、2022 熊市、2026-10/11 波动 spike）。交易数 = 实际调仓次数（带内不调不计）。
分割点：native 日收益序列前 80% / 后 20%（按观测数，程序内 split80，不手动挑）。
SPY baseline：同期 SPY buy-and-hold 日收益（SPY_daily.csv 复权价）。
数据：Yahoo（yfinance）^VIX、^VIX3M、XIV、SVXY、VXX、SPY，Adj Close。
VXX 序列：Yahoo VXX 自 2009 年起连续（2019 VXXB 过渡由 Yahoo 拼接），本窗口内直接用 Adj Close。

已知死因对照（同族已杀：p1-vix-term-structure、r2-vix-premium、r2-vxth-tailhedge）：
- 本条与之不同：信号是 eVRP（VIX − 已实现波动）而非期货升贴水裸信号；
  long-vol 只在 eVRP≤0 且 backwardation 时出现（约 4% 天数），非月频常数对冲；
  期限结构门在 volmageddon 前把仓位打平（审计称）；动态名义 VIX/100。
  若仍 killed，死因按实际分段数字写。

## r14-holy-grail 预注册（候选 2，先钉死，测完 1 再动）
来源：Toma Hentea, Seeking Alpha 2020-01-31；Martin Schwoerer 现金版；
BestFolio 策略页 https://bestfolio.app/strategies/schwoerer-holy-grail（2026-11-09 数据版）。
BestFolio claim：2005-02→2026-11，11.7% CAGR，Sharpe 1.00（vs 现金口径），最大回撤 -18.7%。
10 基金（BestFolio 页面 HTML 内 10 个代码各出现 13 次，与博客资产类别清单一一对应）：
SPY（美大盘）、QQQ（科技）、MDY（中盘）、EFA（国际发达）、VWO（新兴，EEM 为 2005-03-10 前替身）、
FXI（中国）、VNQ（地产）、GLD（黄金）、TLT（长期国债）、LQD（投资级公司债）。
规则：每月末算 10 基金过去 3 个月总收益；风险开关：VBMFX（全债市）3 个月收益 < T-bill（BIL）
3 个月收益 → 全仓现金（BIL，Schwoerer 版；Hentea 原版为 TLT，不测原版）；
否则持有 3 个月收益最高的 4 只，各 25%，持有至下月末。
VBMFX 用 Yahoo VBMFX Adj Close；BIL 用 Yahoo BIL Adj Close（BIL 2007-05-25 起；窗口起点取
2007-06-01→2026-10-30，月频 ≥15 年 ✓，含 2008、2020、2022 熊市）。
执行：月末收盘判定、次月第一个交易日收盘执行（与 catalog 月频惯例一致，次月生效）。
成本：每次换仓按换手名义 × 单边 5bps。交易数 = 换仓腿数（月 × 腿）。
分割点：月收益序列前 80% / 后 20%（程序内 split80）。
SPY baseline：同期 SPY buy-and-hold 月收益。
与已杀 p2-dual-momentum-gem 的区别：GEM 是 12m 动量、二选一、AGG 避险；本条是 3m 动量、
10 选 4、现金开关——机制不同，独立测。

## r14-stride 预注册（候选 3，先钉死）
来源：GitHub JAbarca74/stride（2026-10-19，MIT），README + dev.to 说明文。
规则（简化为 catalog 可测版，简化处明示）：
- 宇宙（核心 8 ETF，2006-01→2026-10；IBIT/ETHA 2024 年才成立，不满足 10 年窗口，剔除，
  记为与原文的偏差）：SPY、EFA、IEF、TLT、GLD、SLV、DBC、UUP。
- 每资产独立 Turtle：价格 > 55 日最高 → 做多入场；跌破 20 日最低 → 出场；
  趋势过滤：仅当价格 > SMA200 时做多；移动止损：最高价 − 2N，N = 20 日 ATR。
- 加仓（pyramid +1N）：原文有，本测试不做加仓（简化，单仓位），注记。
- 仓位：波动率平价——每资产风险 1% 权益 / 1N（即名义 = 1% / (N/价格)），
  全组合不加杠杆（原文 Kelly/杠杆层去掉，1x 上限，注记）；单资产名义上限 25% 权益。
- 日频，信号收盘判定、次交易日收盘执行；成本每次调仓名义 × 单边 5bps。
- 窗口：2006-01-03→2026-10-30（日频 ≥10 年 ✓，含 2008、2020、2022 熊市）。
  交易数 = 全部资产入场+出场次数之和。
- **执行细节补记（动手前定死）：OHLC 用 Adj Close/Close 调整因子修正 High/Low（分红/拆股调整）；
  入场信号：收盘价 > 前 55 日最高 High 且收盘价 > SMA200；出场信号：收盘价 < 前 20 日最低 Low，
  或收盘价 < 入场后最高 High − 2N；信号收盘判定、次交易日收盘执行。仓位：入场时名义 =
  min(1%/(N/价格), 25%, 剩余仓位至 100%)，剩余 <2% 则跳过该次入场；权重入场后固定、不加仓、
  不随 N 重调；出场按入场名义 × 单边 5bps，入场同理。组合名义上限 100%（1x）。**
- 分割点：日收益序列前 80% / 后 20%（程序内 split80）。
- 与已杀 r12-qqq-btc-donchian 的区别：宇宙是 8 只宏观 ETF 而非 QQQ/BTC；
  入场 55 日突破、出场 20 日低点 + 2N 移动止损 + SMA200 过滤，而非逐日重估回现金；
  机制不同，独立测。

## r14-kda 预注册（候选 5，2026-11-10 规则钉死后补记）
来源：Ilya Kipnis, "Kipnis Defensive Adaptive Asset Allocation (KDA)", 2019-01-24（R-bloggers）
+ AllocateSmartly 2019-02-26 复现文；BestFolio "KDA As Published"（2000-09→2026-11，
Sharpe 0.92（vs 现金口径），CAGR 9.5%，最大回撤 -16.2%，2007-10→2009-03 +18.9%）。
投资宇宙（10）：SPY、VGK、EWJ、EEM、VNQ、RWX、IEF、TLT、DBC、GLD；
金丝雀宇宙：EEM、AGG（Kipnis 原版 VWO/BND，同敞口，AllocateSmartly 用 EEM/AGG）；
 crash 保护：IEF（动量分 >0 时）否则现金 BIL。
动量分（月末收盘）：score = 12×(p0/p21−1) + 4×(p0/p63−1) + 2×(p0/p126−1) + (p0/p252−1)，
pN 为 N 个交易日前收盘价。
金丝雀：两只分 >0 → 100% 投资宇宙；一只 >0 → 50% 投资 + 50% crash 保护；都不 >0 → 100% crash 保护。
选股：投资宇宙按动量分取前 5，剔除分 ≤0 者。
配置：最小方差（long-only、权重和 1），协方差 Σ_ij = σ_i(21d)×σ_j(21d)×ρ^w_ij，
ρ^w = (12×ρ21 + 4×ρ63 + 2×ρ126 + ρ252)/19（波动率用 21 日，相关系数按 1/3/6/12 月加权）；
权重 <2% 的仓位去掉、按比例重分（AllocateSmartly 实现细节，注明）。
执行：月末收盘判定、下月持有（catalog 月频惯例；AllocateSmartly 假设同收盘执行，差 1 天，注明）。
成本：每月换手（buys+sells）× 单边 5bps。
窗口：月频 2009-01→2026-10（214 个月；RWX 数据自 2007-01，252 日回溯后首个决策 2008-12 月末；
含 2020、2022 熊市 ✓；15–20 年月频上限内 ✓）。
分割点：月收益序列前 80% / 后 20%（程序内 split80）。
与已杀条目关系：catalog 内无 HAA/金丝雀/最小方差条目（已查 catalog + lyra）；与 p2-GEM、
r7-GTAA 的区别：双金丝雀开关 + 前 5 选股 + 最小方差配置（非等权/非均线），机制不同，独立测。
执行细节：scipy.optimize.minimize（SLSQP，long-only）解最小方差；若某月可选资产 <2 只则等权；
若全仓 crash 保护且 IEF 分 ≤0 则 100% BIL。

## r14-verdad 预注册（候选 6，2026-11-10 规则钉死后补记）
来源：Graham Infinger, Verdad, 2021-04 两篇研究笔记；BestFolio "Verdad Countercyclical
(Standard)" 策略页（数据至 2026-11-09）。Claim：1980→2026，13.2% CAGR，Sharpe 0.83
（vs 现金口径），最大回撤 -25.5%；2007-10→2009-03 -23.6% vs SPY -55.2%；
2021-05 发布后 9.4%/年 vs SPY 13.2%。
状态（每月定一次，用月末前 2 个交易日的 spread/slope 值，次月生效）：
- spread = BAA10Y（Moody's Baa − 10 年国债收益率，FRED 日频）；slope = DGS10 − DGS1（FRED 日频）。
- 各自与过去 10 年（日频观测，3652 日滚动窗口）的中位数比较。
- spread > 中位数 → Growth：50% SPY、40% IWN（小盘价值）、10% GLD（黄金）。
- spread ≤ 中位数 且 slope < 中位数 → Inflation：50% SPY、10% IWN、40% GLD。
- spread ≤ 中位数 且 slope ≥ 中位数 → Slowdown：50% LQD（投资级公司债）、40% IEF（7–10 年国债）、10% IWN。
趋势规则（日频，逐袖判断）：SPY 袖与 GLD 袖各设 200 日均线门——连续 5 个收盘价低于
200 日均线 → 该袖转入 IEF；连续 5 个收盘价高于 200 日均线 → 回来；其余时间保持。
信号收盘判定、次交易日收盘执行。IWN、LQD 袖无趋势门。
权重：状态基础权重；转入 IEF 的袖权重叠加到 IEF 上。
成本：每次权重变化按变化名义 × 单边 5bps（月度状态切换 + 日频趋势切换）。
窗口：日频 2006-01-03→2026-10-30（≥10 年 ✓，含 2008、2020、2022 熊市；
FRED 数据自 1986，10 年中位数自 1996 可算 ✓；IWN 自 2000 ✓）。
分割点：日收益序列前 80% / 后 20%（程序内 split80）。
与已杀条目关系：catalog + lyra 内无 Verdad/HAA/金丝雀条目；与 r7-GTAA 的区别：
GTAA 是绝对动量均线切换，本条是信用周期三态 + 趋势门，机制不同，独立测。

## 抢救记录（2026-11-10 轮次）
- r14-vol-edge：放弃抢救。死因是结构性低 beta（平均部署 24.7% 名义）+ VRP 压缩；
  筛选段差 0.573、留出段差 1.364；留出段门 1.919 由 SPY 自身 1.419 决定，任何低 beta
  vol 策略都够不着；加杠杆改的是策略本身且会炸熊市段。放弃理由见 catalog notes。
- r14-holy-grail：放弃抢救。筛选段过（+0.073）、熊市段大胜，但留出段差 1.204；
  留出段门 2.100 由 SPY 自身 1.600 决定；现金开关在债弱股强时误伤是真诊断，
  但修开关也补不上 1.20——分散轮动在 SPY Sharpe 1.60 的窗口里到不了 2.10。
- r14-stride：放弃抢救。筛选段差 0.667、留出段差 1.222；1x Turtle 的危机 alpha
  在，牛市 beta 不在；加仓/加杠杆都改策略本质且不补 Sharpe。放弃。
- r14-kda：放弃抢救。筛选段差 0.442、留出段差 1.079；最小方差集中低波资产是机制，
  留出段门 2.209 由 SPY 自身 1.709 决定；任何分散 TAA 都够不着。放弃。
- r14-cc-btceth：放弃抢救。双 Sharpe 门大胜（筛选 10.88、留出 16.25），只败熊市段
  Sharpe（-1.910 vs SPY -1.079）；但熊市段累计策略 -0.28% vs SPY -15.56%，
  失败是 Sharpe 口径的 artifact（熊市日资金费微负且波动极小），不是经济亏损；
  抢救（资金费 ≤0 时平仓）收敛到已杀 p4-btc-funding-carry 的翻转摩擦死因；
  另一抢救（熊市日空仓）会使熊市段 Sharpe 无定义，仍判不过。放弃，并向用户
  标注熊市段门对近套利策略的口径问题（不擅自改门）。
- r14-verdad：抢救一次（见下）。其余放弃理由同上。
- r14-stacked-trend：不测。Claim Sharpe 0.62（vs 现金）低于任何合理门；叠加权重未钉死。
- r14-donchian-4h：不测。作者自己的留出段已失败（中位 Sharpe 0.54→0.17），只作证伪，价值低。
- r14-katsanos：延期。TradingView 页无 Pine 源码、无 80 只清单、无阈值，无法预注册。

## r14-verdad-3c 抢救变体预注册（2026-11-10，抢救 r14-verdad 用）
诊断：留出段最差的月份（2026-04 -9.5pp、2022-10 -8.2pp、2025-05 -7.2pp）集中在
SPY 熔断式反弹月；其中一部分是状态配置（Slowdown/Inflation 的股仓 0–50%，作者核心机制，
不动），另一部分是趋势门 5 日确认在 V 形反弹中回场太慢（SPY 袖在反弹初段仍趴在 IEF）。
抢救：只改一个参数——趋势确认 5 个收盘 → 3 个收盘（进出同改），其余规则与 r14-verdad
完全一致（状态、三态权重、200 日均线、成本、窗口、分割点）。先验选 3，不扫网格。
若仍不过门，放弃，不再试别的参数。

## r14-cc-btceth 预注册（候选 4，先钉死）
来源：WiseQuant, "The Only Trading Strategy That Never Had a Losing Year", YouTube, 2019-11→2026-10。
规则：常开，无参数。50% BTC / 50% ETH；每 $1 资本，75¢ 买现货、25¢ 作 short perp 保证金（3x 杠杆）；
杠杆偏离 2x–5x 区间时调回 3x；收每 8h 资金费；现货 taker 0.10%、perp taker 0.05%、
每边 +0.02% 滑点——但本 catalog 统一口径单边 5bps，改用 5bps/腿（注记与原文费率的差异，
  原文费率更高，本测试是乐观版）。
数据：Binance 公开数据——BTCUSDT/ETHUSDT 现货日收 + perp 资金费率（8h）。
窗口：crypto 全历史，2019-11→2026-10（含 2022 熊市 ✓）。
执行：日频近似——资金费按日汇总（3 笔/日），现货日收益；调仓日按杠杆偏离判定。
交易数 = 再平衡次数（原文 314 次）。
分割点：日收益序列前 80% / 后 20%。
与已杀 p4-btc-funding-carry 的区别：p4 是"funding>0 持有、≤0 平仓"反复翻转（483 次进场，
摩擦吃掉全部 carry）；本条常开不翻转，只在杠杆偏离时调仓——死因结构不同，独立测。
若 Binance 资金费率历史拉不到 2019-11，窗口按实际可得起点缩短并注记；<3 年则 blocked。
**实测：Binance 档案里 BTCUSDT/ETHUSDT 资金费率自 2020-01-01 起（2019-11、2019-12 两月 404），
窗口改为 2020-01→2026-10（6 年 10 个月，含 2022 熊市 ✓；与原文相比少了 2019-11/12 两个月 stub，
原文称该段仅 +0.2%，影响可忽略，注记）。现货日收改用 Yahoo BTC-USD/ETH-USD
（Binance API 自本机 geo-block，价格与 Binance 现货基本一致，注记）。**
