# PRE_REGISTER batch4（2026-12-24 冻结，门 v2026-12-23）

共同口径同 batch3（judge 次日开/收取差、四对照最小、成本、short_line ib 重跑）。
发表日：移植/新组合用改编公开日，最高等数据。

## r896-robot-month-end-flow
Robot Wealth Edge Alchemy，约 2025 年发表（确切日未核，保守取 2025-01-01，
published_source 标约数）。https://edgealchemy.robotwealth.com/p/how-wealth-managers-pay-you-to-trade
每月第 15 个交易日收盘比较 SPY/TLT 月内至今收益，买落后者 100% 持至月末，
其余现金（权重在月末决策日清零）。日频决策。亲戚无同类。trials 未知。

## r897-qs-narrow-range-7
Quantified Strategies 2026-12-01。https://quantifiedstrategies.substack.com/p/volatility-entry-trading-strategies
SPY 当日高低区间为近 7 日最小→做多；收盘>前一日高点离场。日频。
亲戚 r16-nr7。trials：合集多条。

## r898-quant100-52w-high-top3
quant-100 #027，仓库 2026-12-02（George & Hwang 2004 移植 ETF）。
https://github.com/Essa-Shakeel/quant-100/blob/main/SPEC.md
EQ15=SPY QQQ IWM DIA EFA EEM+9 行业，月末 close/252 日最高 close 前 3 各 1/3。
亲戚 r13/r533/r466。

## r899-quant100-sector-seasonality
quant-100 #068，2026-12-02（Heston & Sadka 2008 移植）。
9 行业月末按过去 3–10 年同日历月平均收益（至少 3 年）前 3 各 1/3，持整月。
预热 3 年，窗口 2009 起。亲戚 r63/r143。

## r900-quant100-nr7-hold5
quant-100 #085，2026-12-02（Crabel 1990 底层）。
SPY 振幅近 7 日最小且 close>SMA200 且 close>(H+L)/2 触发，做多随后 5 个收益日，
再触发顺延，其余现金。亲戚 r16-nr7。

## r901-quant100-dia-spy-pairs
quant-100 #037，2026-12-02（Gatev 2006 移植）。
s=ln(DIA)−ln(SPY)，z 60 日；z>2 做 −0.5 DIA/+0.5 SPY，z<−2 反之，|z|<0.5 平仓。
亲戚 r15/r853。

## r902-gayed-vix-sector-rotation
Gayed/Dierking/Bowler SSRN 2020-12-01。
https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3718824
防御 XLU/XLP/XLV 各 1/3，周期 XLK/XLI/XLB/XLY 各 1/4；VIX 收盘触 33 切周期、
触 12 切防御，带内保持；起始防御。日频信号。亲戚 r294/r568。
缺陷触发优化拟合、切换稀少。trials≥12。

## r903-fitschen-aberration-basket
Fitschen 1986/1993，书 2013 published=2013-01-01（约）；期货篮子→9 行业 ETF
为本站移植，明标。布林带 80 日 2σ：上穿上轨做多、跌破中轨离场；
下穿下轨做空、升破中轨离场。各 1/9。亲戚 r487。

## r904-wilder-volatility-basket
Wilder 1978 published=1978-01-01（约）；期货→9 行业 ETF 移植明标。
ATR Wilder 平滑 7 日×3，SIC 本笔极值收盘锚定 stop-and-reverse，始终在市；
初始方向按首个可算日 7 日涨跌（实现约定明示）。各 1/9。亲戚 r489。

## r905-cssa-growth-inflation-sector
CSSA Varadi 2025-03-20。https://cssanalytics.wordpress.com/2025/03/20/the-growth-and-inflation-sector-timing-model/
增长上=SPY>SMA200；通胀上=(XLE/2+XLI/6+XLF/6+XLB/6)/(XLU+XLV+XLP)/3 比值
>其 200 日中位数。四象限单仓 XLK/XLE/XLV/XLP（增上通下/增上通上/增下通上/增下通下）。
日频。亲戚 r22。缺陷发表新、象限事后挑。

## r906-empirica-jnk-credit-switch
EmpiricaLab 2026-10-11。https://empiricalab.substack.com/p/simons-portfolio-25-rules
JNK SMA3>SMA12 持 JNK 否则 SHY。日频。亲戚 r2。
JNK 2007 上市前权重零。

## r907-empirica-keltner-spy
同上 2026-10-11。SPY 收盘<EMA6−1.3×ATR6 做多，收盘>典型价 (H+L+C)/3 离场。
日频。亲戚 r488。
