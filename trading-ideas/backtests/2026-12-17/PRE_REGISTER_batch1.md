# PRE_REGISTER batch1 2026-12-17 (backlog unlock: r610-r613, r425, r426)
gate_version: v2026-12-09; n_eff: 450; win t>=3.69; provisional 3.0-3.69; candidate 2-3; killed t<2 or holdout fail or 10bps fail
## 1. 来源
r610 DVY / r611 VIG / r612 SCHD / r613 HDV: 2026-12-16 C类股息家族排后 backlog, 代表 r601 SDY 已 killed; 本轮按"够硬条件全测"补测其余四条 (家族代表已杀不是硬拒理由). r425 Pragmatic Asset Allocation (Vojtko & Javorska, AllocateSmartly 复现页规则全文). r426 Paul Novell Tactical Bond (AllocateSmartly 规则全文).
## 2. 亲戚/家族
r610-613 亲戚 r601-sdy, r600/r602-r604 同批因子ETF对冲, r586, r11-dogs-dow; 家族 dividend-etf-hedged, 本批后 trials 累计 5. r425 亲戚 r18-daa, r104, r358-mama-bear; 家族 taa-tranche. r426 亲戚 r17-faber-tactical-yield, dual momentum 家族; 家族 tactical-bond.
## 3. Universe与数据源
Yahoo Adj Close 日线 (yfinance), 2005-01-01..2026-12-16 拉取, 窗口截到 2026-11-30 月末. r610 DVY(2003-)/SPY; r611 VIG(2006-04)/SPY, 2021指数切换声明; r612 SCHD(2011-10)/SPY; r613 HDV(2011-03)/SPY. r425 ACWI/QQQ/EEM/IEF/GLD/BIL + ^TNX/^IRX 月末收益率. r426 SHY/IEF/TLT/TIP/LQD/HYG/EMB/BIL + 国际债腿 BNDX(2013-06起), 此前 BWX(2007-10起) 代理并声明 (AllocateSmartly 同做法).
## 4. 信号定义
r610-613: 每月末权重 +1 股息ETF / -1 SPY, 次月持有, 月度再平衡回 +1/-1. r425: 四 tranche 各25%, 分别在1/4/7/10月末交易, 信号用前一月末: 10y>3m 才选风险资产 (ACWI/QQQ/EEM 按12月收益排序取前2, 各12.5%, 须收盘>12月均线, 不足部分转防御); 防御 IEF/GLD/BIL 同法取前2 (BIL份额记现金); 曲线倒挂全防御. 非交易 tranche 每季检查 stop: 持仓>12月且前月末收盘<12月均线则该份额转现金至下次交易. 全组合每月再平衡到目标权重. r426: 月末算8只债券ETF 6月收益, 取前3, 各1/3, 须收益>0且>BIL 6月收益否则该份现金; 次月持有.
## 5. 执行/成本/价差/借券
月末收盘信号, 次月收益 (harness: 权重决策日次日起生效). 单边5bps基准/10bps硬门/20bps报告, 按 sum|dw| 计 (现金腿不计). spreads.csv 未列 DVY/VIG/SCHD/HDV 等默认保守20bps已声明, 但判定成本档仍按门规5/10bps统一档 (与 r600-r604 同口径). 空头借券0.5%/年下限逐日扣. 现金口径: CASH=max(0,1-多头权重之和), short rebate=0 (2026-12-15口径); r610-613 多头=1故CASH=0. 纯多头 r425/r426 现金份额吃RF.
## 6. 频率
月频收益, ppy=12, 分割70/30 int()向下取整.
## 7. 窗口与分割点
最早2006; 每条自数据与lookback允许的首个完整月起至2026-11, 分割点=int(n*0.7). 月频须>=15年 (180期) 且含SPY回撤>=20%熊市段; SCHD/HDV约15年刚过下限且无2008熊市, 声明. 交易数(腿次)<100判blocked探索性.
## 8. 阈值
无可调阈值; 全部参数为来源写死值, 不挑网格.
## 9. 回归设定
策略与SPY收益各减RF (Ken French月度RF, 滞后补末值并记rf_filled), OLS+NW(滞后floor(4*(T/100)^(2/9)))取小t; 留出段 alpha>0, t>=1.0, Sharpe>0.
## 10. 试验账本
每条 trials=1 (本规格); 股息家族累计5条 (r601+r610-613), 来源为指数清单非结果挑选.
## 11. Walk-forward/CSCV
仅报告不判定; 时间不够时省略, 不挤占测试量.
## 12. 因子回归
FF5+Mom月度 alpha/NW t 报告; win才进标签判定 (factor_tilt t<2).
## 13. 成本压力
5/10/20bps三档全跑; 10bps档 tier须达candidate以上 (t>=2且留出过) 才过硬门, 与往轮 harness 同读法.
## 14. 救援规则
killed写死因+机制诊断; 抢救一次须针对诊断且不收敛已杀家族, 否则写放弃理由. 股息对冲若全负, 不再开beta中性变体 (收敛已杀因子家族).
## 15. 先验风险
股息对冲=空beta+价值倾斜, 牛市留出段大概率塌; SCHD/HDV窗口无2008; r425曲线倒挂开关近年失效 (AllocateSmartly自述); r426 BWX代理与BNDX口径差; Yahoo复权与指数费用已含ETF费率.
