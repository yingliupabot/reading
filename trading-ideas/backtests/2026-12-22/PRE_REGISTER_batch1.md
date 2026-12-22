# PRE_REGISTER batch1 2026-12-22 (冻结于回测前)
gate v2026-12-09, n_eff=450, win t>=3.69, 暂定3-3.69, 候选2-3, 留出alpha>0/t>=1/Sharpe>0, 成本5bps基准/10bps硬门/20bps标注, 借券0.5%/年下限, 现金 CASH=max(0,1-多头权重和) rebate=0, Sharpe rf=0, 基准同期SPY, FF6二次验证, 分割月70/30日80/20 int()取整, 交易<100 blocked探索性。
数据: Yahoo adjclose 2026-12-22下载(2005起), Ken French RF/FF, FINRA margin xlsx 2026-12-22下载。窗口截2026-11-30(月)/2026-11-30(日,完整月)。

## r817-spyg-spyv-broad-style (backlog解锁)
来源 SSGA SPYG/SPYV, 亲戚 r781 RPG/RPV纯风格(killed t-0.22)差在宽基成长/价值。规则: 月末权重 SPYG+0.5 SPYV-0.5 CASH0.5, 月调, 2006-01起。trials=1, 来源候选数未知。缺陷2010-12换指数。

## r810-weinstein-stage2-breakout (backlog解锁)
来源 maxmarkets Weinstein, 无直接亲戚(行业动量亲戚多)。规则写死: 九行业 XLK XLF XLE XLV XLI XLP XLY XLU XLB 周线(周最后交易日收盘), Stage2 = 周收盘>30周SMA 且 30周SMA>4周前30周SMA 且 周收盘>=过去30周最高周收盘的98%(底座突破近似) 且 相对强度: 26周收益>SPY 26周收益。量能项: Yahoo量为拆股未复权量, 周量>10周均量才入选(写死)。满足者等权, 余现金, 周决策日收益gate 80/20, 2006-01起(需30周预热用2005数据)。trials=1。

## r809-williams-ultimate-oscillator-divergence (backlog解锁,改编明标)
来源 Fidelity UO(7/14/28)介绍, 无亲戚。机械背离写死: 篮子SPY/QQQ/IWM/DIA, UO按Williams公式(BP/TR,权重4/2/1)。信号日t: 收盘为20日最低收盘, 且 UO_t >= 过去20日UO最低+5, 且 UO_t<50。次日入场该ETF权重0.25持有10个交易日, 同ETF重叠信号不叠加(持有期忽略新信号)。余现金。日频80/20, 2006-01起。trials=1。缺陷: 背离定义为本轮机械化改编, 非原文摆动点法。

## r808-margin-credit-timing (backlog解锁,改编明标)
来源 DKP margin credit论文 + FINRA margin statistics。信号: margin credit = debit balances - free credit in margin accounts (1997起, 早期free credit margin缺失则用debit alone? 写死: 2006起三列齐全才用)。去趋势标准化: MC / 60月均线 -1, 扩张窗z-score(最少60月, 即2011起决策, 窗口2011-2026约15.9年月频贴线) ; 仓位 SPY权重 = clip(0.5+0.5*z,0,1) 连续仓位(改编, 原文择时二值切换预计<100腿), 月末决策用上月末已发布数据(lag1月: 决策月m用数据至m-1), 余现金。月频70/30。trials=1。缺陷: 连续仓位改编、z窗选择、FINRA发布滞后近似1月。
