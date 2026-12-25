# PRE_REGISTER 2026-12-25（冻结，门 v2026-12-23 分层门）

共同口径：judge() 次日开/收取差、四对照取最小；成本波段 5bps 地板、
spreads.csv 表内 max(5,价差)、表外 20bps；judge 输出 short_line 时用
ib_cost_bps(窗口中位复权价, 价差表值或表外 20) 逐标的重跑并以重跑为准。
窗口 2006-01-01 起（预热用更早数据），数据止 2026-12-23 收盘，
Yahoo 复权 OHLC，RF Ken French 日度。发表日：原样规则用作者首次公开日；
查不到用收录日并注明。抢救不预设：C 档写死因，改参数即自研（最高等数据
且 t≥3），本轮不跑抢救版，除非死因是纯数据口径且改法在原文内。

## r916-qs-three-down-closes
QS 2025-11-20 published（旧研究汇编，原日未核，用本篇日）。
https://quantifiedstrategies.substack.com/p/trading-strategies-that-enter-at-the-close
SPY 连 3 日收盘逐日下跌→决策日权重 1、次日权重 0（持有一日）。日频。
亲戚：Turnaround Tuesday 家族（不限星期、要求三连跌）。trials 未知。

## r917-qs-fxi-low-ibs-narrow
QS 2026-12-01 published。https://quantifiedstrategies.substack.com/p/volatility-entry-trading-strategies
FXI：IBS≤0.10 且当日波幅<0.6×ATR14（Wilder）→权重 1，次日权重 0
（出场两变体预注册选次日收盘版，trials 记 2）。日频。亲戚 r20-ibs-country、
r196-quant100-033-ibs-spy（池/信号不同）。

## r918-triple-rsi-spy
QS 2026-07-08 published（X 原帖，Empirica 2026-10-12 复现）。
https://empiricalab.substack.com/p/triple-rsi-spy
SPY：RSI5(Wilder)<30、RSI 连跌 3 日、3 日前 RSI<60、收盘>SMA200 入场；
RSI5>50 出场。日频。亲戚 r786 四抄底并集（本条单独版）、Connors R3。

## r919-spy-five-day-low
Empirica 2026-11-14 published（QS 原日未核，用复现文日）。
https://empiricalab.substack.com/p/spy-five-day-low
SPY 空仓时收盘<前 5 日 low 最小值入场；收盘>昨日 high 出场。日频。
trials：作者自曝存档经 238 次筛选，记 238。亲戚 r920（入场信号不同）。

## r920-spy-volband-ibs
QS 2026-02-01 published（约，Empirica 转述）。
https://empiricalab.substack.com/p/microsoft-pullback-rule
SPY：收盘<过去 10 日最高 high−25 日波幅均值（QS 原版口径，非 ATR）
且 IBS<0.3 入场；收盘>昨日 high 出场。日频。亲戚 r907 Keltner。

## r921-setupalpha-52wh-breakout
SetupAlpha 2026-12-02 published。
https://setupalpha.com/blogs/learn/realtest-4-famous-trend-following-edges-compared-spy-code
池 SPY/GLD/TLT/DBC/VNQ/XLE/XLP/IYH 各 1/8 袖：收盘≥此前 252 日最高 high
入场，收盘<SMA200 出场。日频。亲戚 r13-52wh-gh、r224（截面排序不同）。
trials：同文 4 规则。

## r922-raven-sector-above200
RavenQuant 2026-12-10 published。https://ravenquant.com/sector-rotation-strategy-etf-backtest/
11 行业 SPDR（XLRE/XLC 上市前槽位现金），月末检查：收盘>SMA200 持有，
槽位 1/11，未合格现金。月频。亲戚 r6-sector-xsmom-top3、r6-sector-equal-weight。
trials：同文 7 规则。

## r923-raven-sector-golden-cross
同 r922 来源/日期/池/槽位；月末 50 日均线>200 日均线持有。月频。trials 同文 7。

## r924-photontest-classic-etf
PhotonTest 2026-12-18 published，https://github.com/photon-research/photontest
预注册测 Leverage=1.0 版（1.5 版不跑）：Rotation 40%（SPY/QQQ/EFA/EEM/TLT/
IEF/GLD/DBC，ROC21/63/126/252 均值排名前 3、分数>0 否则该槽 SHY，月频）+
SPY/TLT 10%（63 日涨幅大者，月频）+ TLT/GLD 趋势各 7.5%（收盘>SMA200，日频）
+ TLT 月末 20% + IEF 月末 20%（每月最后 5 个交易日持有，权重写在该 5 日）。
trials≥12（作者自曝）。亲戚 r448 TLT 月末、双动量轮动家族。

## r925-joe-timing-spy
Kothari & O'Doherty 工作论文 2021-01-01 published（约，期刊 2023）。
https://paperswithbacktest.com/strategies/job-postings-and-aggregate-stock-returns
JOE=JTSJOL/CE16OV×100（FRED，JTSJOL 滞后 2 月、CE16OV 滞后 1 月取最新可得）。
扩张窗口回归下月 SPY 超额收益（月收益−RF 月化）对 JOE，训练样本 2001 起；
Campbell-Thompson：斜率>0（与理论负号不符）用历史均值预测，预测<0 截 0。
权重=forecast/(4×过去 60 月超额收益方差)，截 [0,1.5]，余仓 BIL（权重>1 时 BIL=0）。
月频。缺陷：FRED 修订值非 vintage。亲戚 r597、r25、r4-nfci。

## r926-investmquest-ma-rotation-qqq
InvestMQuest，发表日未核、数据截至 2026-11-13，published=2026-11-13（保守，
发表后样本短）。https://tools.investmquest.com/invest/q/leveraged-2x-ma-rotation-us.html
只测 QQQ 版（SPY 版同文另一版不跑，trials 记作者 175 组参数扫描+2 市场版）：
QQQ 收盘对 SMA10、SMA250 各带 2% 滞回判定站上/跌破；双站上持 QLD、
单站上持 QQQ、双破现金。日频。亲戚 r622。

## r927-cboe-bxr-buywrite
Cboe BXR 2004-06-18 launch published。指数日序列 Cboe 官网 CSV；
strat=指数日收益，月初首个交易日扣 10bps 滚动成本（2x 版扣 20bps），
own=top=IWM，trades=月数×2，hold=21 日，月频，site_tier。
亲戚 r27-bxm（SPX 版已 killed，本条 Russell 2000）。
缺陷：指数本身不扣交易成本，10bps 为本站假设；2025-05 起期权价格源改 OPRA。

## r928-cboe-bxn-buywrite
Cboe BXN 2005-09-01 published（约）。同 r927 口径，own=top=QQQ。
亲戚 r27-bxm、r21-qqq-qyld-switch。缺陷同 r927。
