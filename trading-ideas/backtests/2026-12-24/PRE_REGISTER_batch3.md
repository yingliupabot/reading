# PRE_REGISTER batch3（2026-12-24 冻结，门 v2026-12-23 分层门）

共同口径：judge() 次日开/收取差、四对照取最小；成本波段 5bps 地板、
spreads.csv 表内 max(5,价差)、表外 20bps；若 judge 输出 short_line
（平均持有<5 天或短买>1/3），用 ib_cost_bps(窗口中位未复权价近似=复权价中位,
价差表值或表外 20) 逐标的重跑并以重跑为准（事先写死）。窗口 2006-01-01 起
（信号预热用更早数据），数据止 2026-12-23，Yahoo 复权 OHLC，RF Ken French 日度。
发表日口径：规则原样用作者首次公开日；移植/改编明标并用改编日。
抢救：本批不预设，C 档写死因，抢救另起文件。

## r884-varadi-percentile-channels
Varadi Percentile Channels，SI 复现 2015-02-09 published。
https://systematicinvestor.github.io/Channel-Breakout2
宇宙 LQD/DBC/VTI/ICF + SHY 现金腿。60/120/180/252 日价格 75/25 分位通道：
上穿 75 分位信号 +1、下穿 25 分位 −1、中间保持；四周期平均 allocation。
月末权重照原文 channel.rp 代码：w=|allocation/vol20|/Σ|allocation/vol20|，
allocation<0 的权重清零，剩余给 SHY。月频，美国ETF。
亲戚 r516/r875。trials：原文 ew/rp/channel.ew/channel.rp/QATAA 五模型，
本条取 channel.rp 主版，trials=5。

## r885-trendycmacro
Quantpedia Ďurian & Vojtko 2023-03-17 published（2023-08-18 修订版用 HOUST，
本条用修订版规则、发表日取原版 2023-03-17 保守？——不，规则是修订版，
published=2023-08-18）。
https://quantpedia.com/avoid-equity-bear-markets-with-a-market-timing-strategy-part-3/
月末：宏观三指标同比（RRSFS/INDPRO/HOUST，FRED，滞后 1 月取最新可得值）
全正且当前做多→继续 SPY；否则须 SPY>200 日均线、SPY 对 BIL 超额收益
200 日 Rachev 比率>1、10Y>3M（FRED DGS10/DGS3MO）三条件全满足才做多 SPY；
其余 BIL。月频。亲戚 r556/r363。trials 未知。
缺陷：FRED 修订值非时点、交易数可能 <100。

## r886-trending-fast-slow
论文 JPM 2022-02，Allocate Smartly 现金版测试 published=2022-05-01（约，保守取月初）。
https://allocatesmartly.com/trending-fast-and-slow/
月末：SPY 21 日年化波动 ≥17% 用 1 月价格变化、<17% 用 12 月变化；
变化>0 持 SPY 否则 BIL。月频。亲戚 r860/r860b。trials 未知。

## r887-si-high-yield-timing
Systematic Investor 2014-11-10 published。
https://systematicinvestor.github.io/High-Yield-Bond-Timing
日频：SPY 收盘>20 日 SMA 持 HYG 100%，否则 SHY。亲戚 r117/r465。trials 未知。

## r888-yield-based-rotation
Harrison Schwartz / Allocate Smartly 测试，published=2020-01-01（约，原文更早未核，保守）。
https://allocatesmartly.com/testing-a-yield-based-asset-class-rotation-strategy/
日频比较（5 日均值、滞后 3 日，Allocate 平滑版）：10Y−2Y→SPY、
DFII20→TLT、10Y 盈亏平衡−(10Y−2Y)→GLD，取最高者 100%。
FRED DGS10/DGS2/DFII20/T10YIE。亲戚 r17-faber-tactical-yield。trials 未知。
缺陷：收益率水平跨资产比较量纲任意、发表日约数。

## r889-keller-trend-steroids
Alpha Architect / Keller 2018-12-07 published。
https://alphaarchitect.com/trend-following-on-steroids/
月频：金丝雀 BND/VWO 的 13612W 动量（12×1m+4×3m+2×6m+1×12m 收益）
任一 ≤0 离场→SHV/IEF/UST 中 13612W 最高者 100%；皆>0 持 SPY。
亲戚 r18-daa/r348。trials：Keller 家族多版。缺陷 UST 2x 杠杆 ETF、债券腿升息环境。

## r890-antonacci-regional-top2
Antonacci SSRN 2011-05-10 published。
https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1833722
宇宙 IWB/IEV/EWJ/EPP/IEF/SHY/GLD，月末 6 月收益前 2 各 50%。月频。
亲戚 p2/r455/r350。trials 未知。缺陷纯轮动、海外暴露（美上市 ETF 合规）。

## r891-connors-percentb-basket
Connors & Alvarez《High Probability ETF Trading》2009 published=2009-01-01（约）。
9 行业 SPDR 各 1/9 袖子：布林带 5 日 1σ %b；多头收盘>SMA200 且 %b 连 3 日<0.2
入场、%b>0.8 离场；空头镜像收盘<SMA200 且 %b 连 3 日>0.8 入场、%b<0.2 离场。
日频。亲戚 r430-r432/r653/r787。trials：书中多策略。
缺陷：篮子宇宙为本站补的细节（原书 20 ETF），明标。

## r892-connors-multiple-days-basket
同书 2009。9 行业 SPDR 各 1/9：多头收盘>SMA200、收盘<SMA5、5 日至少 4 日
收盘低于前日入场，收盘>SMA5 离场；空头镜像。日频。亲戚 r432/r272/r625、QS SPY 版同规则。

## r893-ehlers-cyber-cycle-basket
Ehlers《Cybernetic Analysis》2004 published=2004-01-01（约）。
9 行业 SPDR 各 1/9，Cyber Cycle alpha=0.07、Signal alpha2=0.1（公式见
HUNT_catCEFG E3）；Signal 下穿前值做多、上穿做空（翻仓始终在市）；
持仓>8 日且浮亏（以入场收盘计）平仓等下一信号。日频。
亲戚 r606。缺陷换手高、篮子宇宙本站补。

## r894-driesprong-oil-timing
Driesprong, Jacobsen & Maat JFE 2008-08 published=2008-08-01（工作论文 2007-07，
取期刊版保守）。
月频 expanding 回归 r_spy,t = a0+a1×r_oil,t-1（油价 FRED DCOILWTICO 现货月均
变化，SPY 月收益），burn-in 1990-01 起估、2006 起交易；预测下月收益
> 当月 RF 月收益持 SPY 否则 BIL。亲戚 r15-fed-model。trials：18 国+世界。
缺陷系数重估、效应可能已消退、FRED 油价修订。

## r895-cooper-vrp-switch
Cooper Easy Volatility Investing SSRN 2013-04 published=2013-04-01。
日频 MA5(VIX − HV10)>0 持 SVXY 否则 VXX；HV10=SPY 日对数收益 10 日
标准差×√252×100。原文 XIV→SVXY 替换明标（2018 后 −0.5x）。
亲戚 r273，家族 C2/C3 同篇 trials 合并记 5。缺陷产品断裂、尾部风险。

## 数据修正附记（2026-12-24，失败条目未见结果前）
r885 BIL 2007-05-30 才上市、r887 HYG 2007-04 才上市：权重在标的上市前置零，
窗口从上市后首个决策日起（仍 ≥15 年月频/≥10 年日频、含 2008 熊市）。
r895 Yahoo 只有 2018 年新 VXX 序列（旧 VXX 2009–2019 已退市、无免费序列）：
权重 2018 前置零，窗口 <10 年预期不评，记 blocked+探索性数字，不硬测。
r893 递归 NaN 传播 bug 修复（预热期信号置零），规则不变。
r894 估计样本修正：SPY 本机缓存始于 2005-06，expanding 回归 120 月 burn-in
把交易窗口截到 2015（不评）。改用 ^GSPC 月收益估系数（1990 起，论文本就用
市场指数），交易仍 SPY/BIL，2006 起。截断版数字不作数、已披露。
