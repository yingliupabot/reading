# PRE_REGISTER batch2/3/4（2026-12-18）
门 v2026-12-09，n_eff=450，win t≥3.69，暂定[3,3.69)，候选[2,3)，killed<2；日频分割80/20、月频70/30，留出alpha>0,t≥1,Sharpe>0；5bps基准/10bps硬门/20bps标注；现金CASH=max(0,1-多头权重和)，空头借券0.5%/年。Yahoo adjclose（OHLC按adj/close比例调整）。日频窗口2006-01→2026-12-16含2008/2020/2022。

## 日频批
- r647 QQQ到期日做空（QS）：每月第三周五开盘空100% QQQ、收盘平；休市跳过。亲戚r50/r54/r68。家族opex-calendar。
- r648 XLP Rubber Band（QS）：Band=max(High,10)-2.5*mean(High-Low,10)；Close<Band收盘买100% XLP，Close>昨日High收盘卖。信号成交同收盘（原文口径）。亲戚sweep-bb-meanrev/r64。
- r649 SPY五日低点破位买（Empirica/QS）：空仓Close<min(Low,前5日)收盘买；持仓Close>昨日High收盘卖。亲戚r625/close-near-low。
- r650 QQQ RSI3+EMA100斜率+VWAP折价（QS）：Wilder RSI(3)<22且EMA100>5日前EMA100且Close<=0.99*10日VWAP(典型价)；次日开盘买，RSI(3)>55收盘后次日开盘卖（预注册定次日开盘版）。亲戚r106/sweep-rsi2。
- r651 QQQ Cutler RSI3<10（QS）：简单平均RSI(3)<10次日开盘买；首个收盘>前收后次日开盘卖。与r650同家族qs-qqq-rsi，trials累计。
- r652 Markov三态仓位SPY（读Blog Lewis Jackson）：20日收益≥5%牛/≤-5%熊/余横盘；expanding转移矩阵（最小252日、无平滑、不足持现金）；仓位=P(牛|今)-P(熊|今)∈[-1,1]，日调。亲戚r297/r77。
- r653 Connors TPS SPY：SMA200上方、RSI(2)连两日<25第二日收盘买10%，收盘低于上笔入场价依次加20/30/40%（跌破SMA200不加），RSI(2)>70全出。亲戚sweep-rsi2/r460。家族connors。
- r654 Chan EWA布林多空对称：z=(close-MA20)/SD20；z<-2收盘满仓多、z≥0平；z>2空、z≤0平。书例对称扩展注明。亲戚sweep-bb-meanrev/r128。
- r655 Elder Impulse改编SPY：绿(EMA13升且MACD柱升)次日+100%，红(皆降)-100%，蓝现金。改编注明。亲戚r17/sweep-macd。

## KF角落批（月频2006-01→2026-10，官方VW序列，成本每月双腿全换5bps*2+借券0.5%/年，rebate=0即self_financing=False，现金腿0）
- r656 Small-Value-Big-Growth (25 Size×BM)；r657 Small-Robust-Big-Weak (Size×OP)；r658 Small-Conservative-Big-Aggressive (Size×Inv)；r659 Value-Robust-Growth-Weak (BM×OP)；r660 Robust-Conservative-Weak-Aggressive (OP×Inv)；r661 EP Hi-Lo十分位；r662 CFP Hi-Lo十分位；r663 Beta Lo-Hi十分位。family=kf-us-sorted，trials=同批8+既往KF美国单因子6，亲戚r352-r356。来源KF官网CSV。

## 月频批
- r664 Keller RAA：常态QQQ/IWN/GLD/IEF/TLT各20%月调；UNRATE(滞后1月可得值)>12月前且(VWO或BND的13612W≤0)时50/50 IEF/TLT。窗口2008-01(BND/VWO回望齐)→2026-11。亲戚r347/r18。
- r665 MNA+100/SPY-100月调（2009-12起）；r666 PFF+100/SPY-100月调（2007-04起）；亲戚r629/r630/r5。现金腿0。
- r667 Gerd Kommer代理ACWI60/HYG15/EMB15/DBC5/GLD5月调（2008-04起），三处代理差异注明。
