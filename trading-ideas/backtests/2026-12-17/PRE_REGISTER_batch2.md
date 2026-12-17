# PRE_REGISTER batch2 2026-12-17 (B类新候选 B1/B4/B3/B5; B2与r595重复剔除)
gate v2026-12-09 n_eff=450 win t>=3.69 provisional>=3 candidate>=2; 留出 alpha>0,t>=1,Sharpe>0; 10bps硬门(tier>=candidate)
## 1 来源
B1 FinLab US ETF rotation conservative https://finlab.finance/en/strategies/us-etf-rotation-strategy (完整代码公开,作者2016起CAGR23.4% Sharpe1.18无成本, trials>=11含2 profile+9邻域). B4 Kakushadze 151 Strategies 4.2 alpha rotation https://quantstr.at/quant-strategies/alpha-rotation/ (作者自报跑输等权,照测; trials含12敏感性+6时点变体). B3 QS USO WTI到期后反弹 https://quantifiedstrategies.substack.com/p/a-24-hour-trading-strategy-in-uso (248笔均盈0.26%无成本口径未明). B5 QS lower-high/lower-low SPY N=1 (作者优化N=1..10,trials=10,写死N=1).
## 2 亲戚
B1: r222-qqq-sma200, r195/r214 HAA, r467/r469 SMA200开关. B4: r560行业动量top3, r229. B3: r68-spy-short-wti-expiry, r190-wti-bno-uso-spread. B5: Connors RSI2/Double7s短期反转家族.
## 3 Universe/数据
Yahoo Adj Close + High/Low (yfinance) 2005-01..2026-12-16. B1 QQQ/QLD/SSO/IEF/GLD/SHY. B4 XLB XLE XLF XLI XLK XLP XLU XLV XLY + Ken French日度FF3 (Mkt-RF/SMB/HML/RF). B3 USO + NYMEX CL到期日历自建. B5 SPY OHLC.
## 4 信号
B1 月末: QQQ>200日均线且126日收益>0 -> QLD/SSO各50%; 否则IEF/GLD/SHY按63日-21日收益最高者100%. 止损: 持仓日低<=入场月末收盘*0.94则当日收盘出该腿, 至月末现金 (实现选择声明, 作者引擎touched_exit可能有差). 窗口2007-01起 (QLD/SSO 2006-06上市+200日均线lookback).
B4 月末: 过去252交易日日收益对FF3回归截距alpha排名取前3等权持1月; 因子滞后版: 回归窗截止上月末 (因子发布延迟, 可交易版, 与作者headline差声明). 窗口2007-01起.
B3 CL到期日=交割月前一月25日前第3个工作日 (NYMEX规则近似, 假日以交易日历顺延); 到期后第1交易日收盘买USO, 第2交易日收盘卖, 其余现金. 日频收益, 2006-05起.
B5 SPY今日High<昨日High且Low<昨日Low -> 收盘买, 持1日收盘卖, 其余现金. 日频2006-01起.
## 5 执行/成本
信号收盘后次日生效 (B3/B5持有日收益即信号后1日). 5bps基准/10硬门/20报告 sum|dw|. 现金CASH=max(0,1-longs)吃RF, rebate=0, 无空头. spreads未列者默认20bps声明, 判定档统一5/10.
## 6 频率
B1/B4月频70/30; B3/B5日频80/20; int()取整.
## 7 窗口
B1/B4月频>=15年含2008熊市; B3/B5日频>=10年含熊市; 交易<100 blocked.
## 8 阈值
来源写死值不挑网格 (200/126/63/21/6%, 252/top3, N=1).
## 9 回归
同batch1: 减RF, OLS+NW取小, SPY基准.
## 10 试验账本
trials见第1节; 本批每条只跑写死版1个.
## 11 WF/CSCV 仅报告可省略
## 12 FF5+Mom报告, win进标签
## 13 成本三档
## 14 救援
killed写死因; 抢救须针对诊断且不收敛已杀家族否则放弃并写明.
## 15 先验风险
B1 2x杠杆ETF衰减+作者窗口2016起牛市; B4作者自报跑输; B3 USO展期衰减+日历近似; B5 N事后挑+均盈0.09%<往返成本量级.
