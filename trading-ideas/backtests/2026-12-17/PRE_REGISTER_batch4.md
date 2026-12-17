# PRE_REGISTER batch4 2026-12-17 (CEFG-2/3/5/8 月频 + CEFG-4 吞没)
gate v2026-12-09 n_eff=450 win>=3.69 provisional>=3 candidate>=2; 留出alpha>0,t>=1,Sharpe>0; 10bps硬门
1 来源: CEFG2 DXJ/EWJ WisdomTree招募书; CEFG3 USCI SummerHaven SDCI方法论(版本变更声明); CEFG5 CWB Bloomberg可转债指数; CEFG8 QAI NYLI/IQ Hedge复制指数(回归黑箱,按r604 PDP先例接受ETF可交易); CEFG4 Nison/Morris看涨吞没(形态家族上百种挑1,trials声明).
2 亲戚: CEFG2货币carry/r24; CEFG3 r119/r120商品基差; CEFG5 r600-r604对冲模板; CEFG8 MCRO同机制不重复; CEFG4 sweep-rsi2/r272/r430.
3 数据: Yahoo Adj Close月末; CEFG4九行业SPDR OHLC复权缩放(AdjClose/Close比例缩放OHLC).
4 信号: CEFG2 月末DXJ+1/EWJ-1 (2010-04对冲起始截断); CEFG3 USCI/SPY各50%; CEFG5 CWB+1/SPY-1; CEFG8 QAI/SPY各50%. CEFG4: 前日阴线+当日阳线实体吞没(open<=前close且close>=前open)+前5日收益负(close[t-1]<close[t-6]) -> t+1开盘买(以t+1日收益近似,声明),持5交易日,多信号等权总仓<=100%(每信号权重=1/当日活跃信号数上限... 实现: 每日权重=活跃信号ETF等权,无信号现金).
5 成本: 5/10/20bps sum|dw|; 空头借券0.5%/年; CASH=max(0,1-longs) rebate=0.
6 频率: 月频70/30; CEFG4日频80/20.
7 窗口: CEFG2 2010-05..2026-11; CEFG3 2010-09..; CEFG5 2009-05..; CEFG8 2009-04..; 均>=15年月频含2020/2022熊市. CEFG4 2006..2026日频.
8 阈值写死不挑网格. 9 回归减RF OLS+NW取小. 10 trials见1. 11 WF可省略. 12 FF报告. 13 成本三档. 14 救援针对诊断一次或放弃. 15 先验: 对冲对=空beta/倾斜; 50-50再平衡alpha大概率近零; 吞没自报50.1%弱.
