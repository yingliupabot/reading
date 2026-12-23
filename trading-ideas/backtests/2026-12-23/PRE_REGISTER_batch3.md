# PRE_REGISTER batch3 日/周/crypto r864-r868（2026-12-23，跑前写死）
门同batch1；日频80/20分割；纯多头/多空现金CASH=max(0,1-多头)，空腿借券0.5%/年，成本5/10/20bps。
r864 VIX9D/VIX门控：CBOE官方VIX9D/VIX日收盘，比值≤1.05次日满仓SPY，>1.05次日SHY（现金等价用SHY真实收益）。改编声明阈值1.05取自原文短波门控未调。窗2011-01→2026-12-22日频。亲戚p1/r276。
r865 Chan开盘缺口反转SPY日内：gap=Open_t/Close_{t-1}-1（Yahoo adj OHLC，adj因子同乘），σ=过去20日gap样本std不含当日、均值不扣除。gap>+1σ开盘空100%收盘平，gap<-1σ开盘多100%收盘平，其余空仓吃RF。日内收益=±(Close/Open-1)，成本每触发日2腿×bps，空头日借券0.5%/252。窗2006-01→2026-12-22，触发数须≥100。基准SPY日收益同日对齐（策略日收益序列含空仓日）。亲戚r25-gap-go顺势版反号。trials≥10。
r866 Price Action Lab四对轮动：四对MDY/IEI,IJR/IEF,QQQ/MBB,GLD/TLT各25%槽。周五收盘比率R，2期平滑=SMA2(R)（待核原文，核不到则本条降backlog不测），ROC=SMA2_t/SMA2_{t-1}-1，>+4%持分子，<-4%持分母，中间保持上一持仓，初始空仓。信号周五收盘、次交易日生效。窗共同2007起周频信号日频收益。trials未知偏高。
r867 EIA馏分油库存→HO：EIA周度馏分油库存（PET WDISTUS1或等价官方序列，探针定），信号=库存相对过去5年同ISO周均值偏离符号，公布周三后次日做多/空HO=F连续期货满仓至下信号。期货口径：名义100%、保证金现金吃RF（CASH=1），收益=HO=F日收益×方向+RF，成本切换2腿。窗2006起。数据口子探不通降backlog。trials同族第4腿。
r868 AlphaPilot BTC/ETH leader/laggard：Binance Vision现货日线BTCUSDT/ETHUSDT延长含2022（现货无funding，声明与永续版差异；空腿借币成本按0.5%/年下限+成本bps，funding未计为缺陷），40日log收益定leader/laggard，投票=价格高于/低于35/40/45/50日SMA数/4，腿权重=投票×min(0.40/30日年化波动,2)，总敞口>2.9同比例缩放，leader多laggard空，现金CASH=max(0,1-多头)。日频调仓权重次日生效。窗ETH上市后2017-08起至2026-12-22（crypto全历史含2022，ETH可得史）。trials高未知。
救援同batch1。
r866补记（跑前）：PAL原文亦只写2-period smoothed未定义平滑法；本条以SMA2为声明改编测试，notes标明，非原文精确复刻。
