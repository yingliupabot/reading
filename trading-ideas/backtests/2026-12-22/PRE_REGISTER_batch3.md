# PRE_REGISTER batch3 2026-12-22 (冻结于回测前)
gate同batch2。日频用向量化等价harness(fast_finish): 权重t收盘定,t+1收益, 换仓成本在首日扣单边bps*sum|dw|(现金腿不计), 空头借券0.5%/yr逐日, 现金腿RF; 与common_bt.strat_daily等价, 脚本内对r828抽查对账。
r828 E1 ConnorsRSI篮子: 九行业+SPY+QQQ, CRSI=[RSI3+RSI(streak,2)+100日收益百分位]/3, CRSI<10且收盘>200DMA入场(次日), CRSI>50或持有10日出, 每票权重1/11固定, 余现金。亲戚r430/r431。trials=1(10/50版)。
r829 F1 Earl周频四资产: 510300.SS/513100.SS/518880.SS/511010.SS (510300代理沪深300全收益声明), 每周最后交易日按20日涨幅选最强满仓下周, 2013-08起日频gate。亲戚r766暂定。trials=2(同帖F2)。
r830 C3 PFM长持: 100% PFM月频2006-01起, 月再平衡腿次=月数。亲戚r23 NOBL。trials=1。
r831 E2 DMFI: 月末12月收益 HYG vs LQD强者>BIL则持强者, 否则IEF>BIL持IEF否则BIL; 2008-06起月频。先数切换<100降探索性。亲戚p2/r2。trials=1。
r832 AH2 再平衡阈值美国: SPY/IEF 26档delta虚拟60/40, S=mean(w-60%), S<0多SPY空IEF各100%, S>0反向, 日调。现金=max(0,1-1)=0。亲戚r3/r125。trials=2(AH3同族)。
r833 AH3 加澳再平衡: XIU.TO/XBB.TO与IOZ.AX/IAF.AX各袖同法信号, 两袖各50%名义(多股0.5空债0.5或反向), 窗口取澳袖共同起始后。汇率缺陷注明。trials=2。
r834 AH4 极端TSMOM反转: 13金融ETF, x_n=(sum r_n)/(sqrt(n)*std_n) n=21/126/252, 任一穿越+3做空/-3做多, 持21日, 每腿10%上限6腿每日新开<=3同票不重入。衍生规则声明。trials=1。
r821 BD1 Concretum因子动量: French 15异象(Size,Value,Profitability,Investment,Momentum,STRev,LTRev,E/P,CF/P,D/P,Accruals,Beta,NetShareIssues,Variance,ResidVariance) VW decile主测, 每因子D10-D1两腿各20%波动目标(12月log收益std缩放, 权重=0.20/(std*sqrt12)上限? 原文公式图未读到上限, 写死无上限但单腿权重cap2.0声明), 月末按12月因子收益多top3空bottom3各1/3名义因子权重, 现金=max(0,1-多头股票权重和), 借券0.5%/yr按空头股票权重, 成本5bps按因子权重变化*腿数近似(声明纸面)。2006-01起月频。trials=2(EW/VW作者两版, 只测VW)。
