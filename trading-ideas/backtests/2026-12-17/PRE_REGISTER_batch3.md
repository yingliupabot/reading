# PRE_REGISTER batch3 2026-12-17 (A1 TFAA)
gate v2026-12-09 n_eff=450 win>=3.69 provisional>=3 candidate>=2; 留出alpha>0,t>=1,Sharpe>0; 10bps硬门
1 来源: Sungkyu Lee Threefold Asset Allocation SSRN 7757240 2026-12-10修订; 作者样本2008-08..2026-07 215期, 净10bp年化10.59%, 自承参数样本内开发无样本外. trials: 作者参数开发未披露试验数, 记>=1并声明.
2 亲戚: r17-haa, r104-adaptive-asset-allocation, r14-kda, r18-daa, r20-baa-g12, r348-vaa-g4 (均killed); 差在单TIP金丝雀+前6不要求正动量+36月协方差50%对角收缩+25%上限+IEF/BIL二选一.
3 Universe/数据: Yahoo Adj Close; 进攻SPY QQQ IWM EFA EEM VNQ GLD DBC IEF TLT, 金丝雀TIP, 防守IEF BIL.
4 信号: 动量分=1/3/6/12月收益简单平均(月末收盘). TIP分>0进攻: Global10排名前6(并列ticker字母序), 36月月收益协方差向对角收缩50%, 约束最小方差(和=1,>=0,单票<=25%), 协方差历史不足等权. TIP分<=0防守: IEF/BIL动量分高者100%(并列BIL; BIL份额记现金吃RF声明). 月末信号次月持有.
5 执行/成本: 5/10/20bps sum|dw|; CASH=max(0,1-longs); 无空头.
6 频率: 月频70/30 int取整.
7 窗口: 信号首月2008-07(12月lookback, DBC 2006-02上市)持有2008-08..2026-11约220期>=15年含2008熊市; 腿次>=100预期.
8 阈值: 来源写死(前6/36月/50%/25%)不挑网格.
9 回归: 减RF OLS+NW取小 SPY基准. 10 试验账本见1. 11 WF仅报告可省略. 12 FF5+Mom报告. 13 成本三档. 14 救援: killed针对诊断一次或放弃写明, 不收敛金丝雀家族已杀变体. 15 先验: 参数样本内开发, 金丝雀家族全线killed, 最小方差偏债.
