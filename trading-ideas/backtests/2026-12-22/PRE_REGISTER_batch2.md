# PRE_REGISTER batch2 2026-12-22 (冻结于回测前, BD猎手候选)
gate v2026-12-09 n_eff=450 win>=3.69 暂定3-3.69 候选2-3 留出alpha>0/t>=1/Sharpe>0 成本5/10硬/20 借券0.5%/yr 现金=max(0,1-多头) rebate0 Sharpe rf0 基准SPY 分割月70/30日80/20 交易<100 blocked。数据Yahoo adj OHLC 2026-12-22, 窗口2006-01-01起截2026-11-30(HYG晚上市除外注明)。
r822 BD-3 Quantpedia IBS断路器: 池QQQ/IWM/EWJ/EWH/FXI/EWU/EWG/EWQ/EWP/EWA/EPI/EWD/EWS/EWI/EWY, 每日IBS=(C-L)/(H-L), IBS<0.80次日权重1/15(固定分母,空仓份额现金; 与猎手1/N变体差在不放大, 写死固定), >=0.80现金。亲戚r20-ibs-country已杀。trials记作者扫参0.80-0.95共4档? 写trials=4(阈值档)+本条1。
r823 BD-2 债券双动量: 池AGG/IEF/HYG/TLT, 每周最后交易日决策, 126日收益>0且收益/126日日收益std排名top2各50%, 不足现金。HYG 2007-04上市, 窗口2007-05起周频日收益gate。亲戚r426。trials=1。
r824 BD-4 QS XLP多周期: 收盘>250日前且>22日前且3日最低收盘→次日全仓XLP; 持仓中收盘>昨收→次日空仓现金。亲戚r648。trials=1(作者参数未知扫参)。
r825 BD-8 QS熊市做空: SPY收盘>昨收且<200日SMA→次日-100% SPY一天, 其余现金(现金=max(0,1-0)=1, 做空回款不计息口径下现金腿1计息? 注: 自建权重多头0现金1, 借券0.5%/yr)。亲戚r792。trials=1。
r826 BD-5 EmpiricaLab IBS QQQ: IBS<0.2次日全仓QQQ, IBS>0.8次日空仓。亲戚r822同族/r650。trials=1。
r827 BD-6 QS Donchian三资产: SPY/TLT/GLD各1/3槽, 收盘>此前75日最高收盘→次日入槽, 收盘<此前75日最低→次日出槽现金。亲戚r595已杀同文。trials=2(同文六ETF版已测)。
r817修正: 月度0.5/-0.5/CASH0.5, 每月再平衡漂移换手实算, 腿次2*月数。
r808探索性: FINRA free_margin 2010-02起, 60月均线+60月z burn-in后仅83月<180月频下限, 判blocked探索性, 只报全窗alpha t(留出25月<30 gate不出), 不改规则缩短burn-in。
