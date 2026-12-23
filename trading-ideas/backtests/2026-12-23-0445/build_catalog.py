"""2026-12-23（claude，0445 PT）把本轮 results_*.json 写成 catalog 条目（结构沿用 2026-12-18-0445/build_catalog.py，
另补 strategy_type / frequency / asset 三个展示字段和 alpha_ann、beta、gate_tier、label 等 result 字段，对照 muse 当天条目格式）。
用法：python3 build_catalog.py ../../ideas/catalog.json   （只追加本轮 14 条，不动别的条目）"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
DAY = "2026-12-23"
DIR = "trading-ideas/backtests/2026-12-23-0445/"
HEAD = ("2026-12-23 新点子（claude 每日挖掘，无人值守；完整流程，规则跑前写进 PRE_REGISTER_batch*.md；现行门 v2026-12-09，"
        "gate.py evaluate(n_eff=450)，win 门槛 3.69；本轮 6 个新点子 14 个版本：0 win、0 暂定、0 候选，11 killed、3 blocked（交易数 <100）；"
        "另一 agent 当天 04:15 PT 已用到 r868，本轮从 r878 起编号）。")
SP = "时点 S&P 500 成分（剔除 SPY）、Johnbrick123/sp500-data 日价（复权收盘，价格到 2026-12-21）；调仓日收盘等权建仓、持有期漂移；零成本多空（self_financing），空头借券 GC 0.5%/年，做空回款不计息；成本单边 5bps × 换手。"
SPL = "时点 S&P 500 成分、Johnbrick123/sp500-data 日价；每月末等权建仓、持有期漂移；只做多满仓（策略侧扣 RF）；成本单边 5bps × 换手。"
TM = "SPY 复权收盘（Johnbrick123/sp500-data）+ 日 RF（Ken French 日 RF 到 2021-11-30 接 FRED DTB3/252，GitHub 副本）；占用本金的择时，策略收益 = w·SPY + (1−w)·RF，策略侧扣 RF；成本单边 5bps × |Δw|；月内每日按固定 w 计（等价每日再平衡，换手只计月末调整，偏乐观）。"
SB = dict(source="paper", source_name="Bollerslev, Patton & Quaedvlieg (2022), Realized Semibetas: Disentangling 'Good' and 'Bad' Downside Risks, Journal of Financial Economics 143(1)（工作稿 2021-04）",
          source_url="https://public.econ.duke.edu/~ap172/BPQ_semibeta_14apr21.pdf")
NP = dict(source="blog", source_name="QuantConnect Research 21160: Momentum in Capital Gain Stocks（2026，受 Cannon & Lynch 2025 'Return Extrapolation and Dividends' SSRN 3816782 启发）",
          source_url="https://www.quantconnect.com/research/21160/momentum-in-capital-gain-stocks/")
DJ = dict(source="paper", source_name="Doshi & Jacobs (2026), A Cross-Sectional Decomposition of Firms' Market Betas（工作稿 2026-03-04）",
          source_url="https://www.bauer.uh.edu/hdoshi/docs/ssrn-5279556.pdf")
PW = dict(source="paper", source_name="Pollet & Wilson (2010), Average Correlation and Stock Market Returns, Journal of Financial Economics 96(3)",
          source_url="https://ideas.repec.org/a/eee/jfinec/v96y2010i3p364-380.html")
GW = dict(source="paper", source_name="Guo & Wachter (2026), Correlation Neglect in Asset Prices, NBER Working Paper 35753",
          source_url="https://www.nber.org/system/files/working_papers/w35753/w35753.pdf")
TV = dict(source="community", source_name="TradingView 开源脚本 ETF Rotation Momentum Volatility（作者 Konscio）",
          source_url="https://www.tradingview.com/script/DV1Y6awM-ETF-Rotation-Momentum-Volatility/")
XS = ["cross-sectional", "long-short", "monthly", "sp500"]
SBR = ["r101-sp500-downside-beta", "r183-sp500-betting-against-beta", "r643-sp500-coskewness", "r692-semivariance-asymmetry-xs"]
E = {
 "r878-sp500-realized-semibeta-mix": dict(SB, st="截面因子", fq="月频", asset="S&P 500截面",
   title="已实现 semibeta（Bollerslev, Patton & Quaedvlieg 2022）：S&P 500 当月日收益算 β^N、β^{M−}，一半押高 β^N、一半反押高 β^{M−}，五分位多空，月调",
   claim="把 beta 按股票和市场的涨跌符号拆成四块，只有同跌的 β^N 有正溢价、股票涨而市场跌的 β^{M−} 有负溢价；原文 S&P 500 五分位市值加权，月度调仓 Sharpe 0.42（FFC4 alpha 2.41%，t 2.13），日度 0.92。",
   tags=XS + ["beta", "downside-risk"], family="sp500-realized-semibeta", relatives=SBR, pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=3,
   rule=SP + "每月末用当月日收益（≥15 日）算 β^N = Σ r⁻f⁻/Σf²、β^{M−} = −Σ r⁺f⁻/Σf²（f = SPY 日收益）。一半资金 β^N 最高 1/5 多、最低 1/5 空，一半资金 β^{M−} 最低 1/5 多、最高 1/5 空，两条零成本多空各 0.5 份。原文市值加权、这里等权（数据里没有市值）。",
   death="第一关，全窗口 t −2.97（方向反了），alpha 年化 −5.66%、beta 0.49；留出段 alpha −6.48%/年、t −1.97；10bps 下 t −3.81。毛版 t −1.87。拆开看：押高 β^N 那条腿毛版 t −2.41（就是变相做多高 beta，2022 年 −21%），反押 β^{M−} 那条腿毛版 t −0.49。机制：在 S&P 500 里 β^N 和总 beta 高度相关，原文的溢价在 2007 年后的大盘股里表现为 BAB 式的负 alpha；月度只有约 21 个日收益，semibeta 噪声大，年换手 32 倍。",
   rescue="预注册变体 r878b（63 日窗口）t −2.23、r878c（63 日、周调）t −1.49，都 killed。三版毛版都是负的（按预注册毛版 t ≥ 1.5 才救），不救。"),
 "r878b-sp500-realized-semibeta-mix-63d": dict(SB, st="截面因子", fq="月频", asset="S&P 500截面",
   title="已实现 semibeta 63 日窗口版（r878 的预注册变体）",
   claim="同 r878，窗口拉长到过去 63 个交易日降噪、降换手。",
   tags=XS + ["beta", "downside-risk"], family="sp500-realized-semibeta", relatives=["r878-sp500-realized-semibeta-mix"] + SBR, pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=3,
   rule=SP + "同 r878，semibeta 用过去 63 个交易日日收益（≥45 日）。",
   death="第一关，全窗口 t −2.23，alpha 年化 −4.91%、beta 0.53；留出段 alpha −4.14%/年、t −0.99、Sharpe 0.17；10bps 下 t −2.59。毛版 t −1.65。押高 β^N 腿毛版 t −2.38，反押 β^{M−} 腿 −0.16。",
   rescue="这是 r878 的预注册变体，毛版为负，不救。"),
 "r878c-sp500-realized-semibeta-mix-63d-weekly": dict(SB, st="截面因子", fq="周频", asset="S&P 500截面",
   title="已实现 semibeta 63 日窗口周调版（r878 的预注册变体，原文周度比月度强）",
   claim="同 r878b，每周最后一个交易日调仓，周度评估（80/20）。",
   tags=["cross-sectional", "long-short", "weekly", "sp500", "beta", "downside-risk"], family="sp500-realized-semibeta", relatives=["r878-sp500-realized-semibeta-mix", "r878b-sp500-realized-semibeta-mix-63d"] + SBR, pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=3,
   rule=SP + "同 r878b（63 日窗口），每周末调仓，周度评估、80/20 切分。",
   death="第一关，全窗口 t −1.49，alpha 年化 −3.59%、beta 0.52；留出段 alpha −3.77%/年、t −0.66；10bps 下 t −2.07。毛版 t −0.71。反押 β^{M−} 腿毛版 t 0.61（唯一为正的一条，但离 2 很远），押高 β^N 腿 −1.36。",
   rescue="这是 r878 的预注册变体，毛版为负，不救。"),
 "r879-sp500-nonpayer-momentum-long": dict(NP, st="动量/趋势", fq="月频", asset="S&P 500截面",
   title="不分红股动量只做多（QuantConnect 21160 / Cannon & Lynch 2025）：S&P 500 过去一年没分红、11 个月动量不低于全成分第 80 百分位的等权做多",
   claim="外推型投资者在不分红（靠资本利得）的股票上更活跃，动量集中在这类股票；帖子 2016-07→2026-07 Sharpe 0.602 对 SPY 0.552，25 个参数格子 23 个胜 SPY。",
   tags=["cross-sectional", "long-only", "monthly", "sp500", "momentum", "dividends"], family="dividend-conditioned-momentum",
   relatives=["r584-sp500-consistent-momentum", "r181-sp500-residual-momentum", "r102-sp500-frog-in-the-pan"], pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py", versions=2,
   rule=SPL + "数据的 dividends 列判断过去 252 个交易日有没有现金分红；动量 = P(上月末)/P(12 个月前月末) − 1。阈值 = 当期全部成分动量的第 80 百分位（帖子是全美前 1000 只、NYSE 第 95 百分位，大盘股里放宽到 80 以保证篮子 ≥5 只，跑前定死）；不分红且动量 ≥ 阈值的等权做多（平均 25 只，不分红股平均 97 只），合格 <3 只持 SPY（没发生过）。没有剔除公用事业和金融（没有行业代码）。",
   death="第一关，全窗口 t −1.11，alpha 年化 −2.63%、beta 1.11；留出段 alpha −8.12%/年、t −1.42；10bps 下 t −1.25。毛版 t −0.97。年化 +7.94% 对 SPY +10.62%，2008 年 −45.7%。机制：S&P 500 里不分红的高动量股基本是高 beta 的科技、成长股，帖子 10 年样本里的超额来自 beta 和 2016 年后的成长行情，扣掉 beta 后为负；2007 年后大盘股动量本身也很弱（参见 r25）。",
   rescue="预注册变体 r879b（不分红股内部五分位多空）t 0.14，killed。两版毛版都 <1.5，按预注册不救。"),
 "r879b-sp500-nonpayer-momentum-ls": dict(NP, st="动量/趋势", fq="月频", asset="S&P 500截面",
   title="不分红股内部动量多空（r879 的预注册变体，检验机制）：只在不分红股里按 11 个月动量五分位多空",
   claim="如果动量集中在不分红股，不分红股内部的赢家减输家应当有 alpha。",
   tags=XS + ["momentum", "dividends"], family="dividend-conditioned-momentum",
   relatives=["r879-sp500-nonpayer-momentum-long", "r584-sp500-consistent-momentum"], pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py", versions=2,
   rule=SP + "只在过去 252 日没分红的当期成分里按 11 个月动量分五分位（每条腿平均 19 只），最高 1/5 多、最低 1/5 空；不分红股 <20 只的月份空仓（没发生过）。",
   death="第一关，全窗口 t 0.14，alpha 年化 +0.77%、beta −0.26；留出段 alpha −5.23%/年、t −0.58、Sharpe −0.14。毛版 t 0.36。2009 年 −53.4%（动量崩盘），最大回撤 −75.2%。机制没在大盘股里出现：不分红股内部的动量和全体动量一样在 2007 年后没有溢价，崩盘风险还更集中。",
   rescue="这是 r879 的预注册变体，毛版 <1.5，不救。"),
 "r880-sp500-negative-beta-component": dict(DJ, st="截面因子", fq="月频", asset="S&P 500截面",
   title="负协方差 beta 分量 β⁻（Doshi & Jacobs 2026）：S&P 500 当月日收益两两协方差算 β⁻，最高 1/10 多、最低 1/10 空，月调",
   claim="把 CAPM beta 按与每只其他股票协方差的正负拆成 β⁻ 和 β⁺，只有 β⁻ 有溢价：CRSP 1962–2023 十分位多空市值加权 43bp/月（t 2.51）、等权 68bp/月（t 4.45）；原文自己显示最大市值组不显著（9bp，t 0.80）。",
   tags=XS + ["beta"], family="sp500-beta-decomposition-negative-covariance",
   relatives=["r878-sp500-realized-semibeta-mix", "r101-sp500-downside-beta", "r183-sp500-betting-against-beta", "r438-sp500-leverage-effect-upside-corr"], pre="PRE_REGISTER_batch3.md", script="backtest_batch3.py", versions=2,
   rule=SP + "每月末用当月日收益（≥15 日、收益齐全的成分）算协方差矩阵 Σ；市场 = 当期成分等权（没有市值），σ²_m = wᵀΣw，β⁻_i = Σ_{j≠i} min(Σ_ij/N, 0)/σ²_m；β⁻ 最高（最不负）1/10 多、最低 1/10 空，等权。另报诊断（不算试验）：β⁺ 十分位多空毛版 t −2.40、总 beta 十分位多空毛版 t −1.50。",
   death="第一关，全窗口 t 0.16，alpha 年化 +0.42%、beta −0.12；留出段 alpha −1.43%/年、t −0.28、Sharpe −0.15；10bps 下 t −0.59。毛版 t 1.08、alpha +2.84%/年，年换手 38 倍、成本拖累约 1.9%/年吃掉了一大半。机制：和原文大市值组的结果一致，大盘股里 β⁻ 的溢价很弱；β⁻ 高的多是低 beta 防御股，2008 年 +33.6%、2009 年 −20.1%，像一个月度噪声很大的低 beta 因子。",
   rescue="预注册变体 r880b（63 日窗口）t −0.18，killed。两版毛版都 <1.5，按预注册不救。"),
 "r880b-sp500-negative-beta-component-63d": dict(DJ, st="截面因子", fq="月频", asset="S&P 500截面",
   title="负协方差 beta 分量 β⁻ 63 日窗口版（r880 的预注册变体）",
   claim="同 r880，协方差用过去 63 个交易日估计，降噪、降换手。",
   tags=XS + ["beta"], family="sp500-beta-decomposition-negative-covariance",
   relatives=["r880-sp500-negative-beta-component"], pre="PRE_REGISTER_batch3.md", script="backtest_batch3.py", versions=2,
   rule=SP + "同 r880，窗口为过去 63 个交易日（缺日 >5 的成分剔除，其余缺失按 0 填）。诊断：β⁺ 多空毛版 t −1.96、总 beta 多空毛版 t −1.44。",
   death="第一关，全窗口 t −0.18，alpha 年化 −0.49%、beta −0.14；留出段 alpha −3.45%/年、t −0.67、Sharpe −0.31。毛版 t 0.40。2008 年 +66.0%、2009 年 −23.6%，最大回撤 −71.3%。",
   rescue="这是 r880 的预注册变体，毛版 <1.5，不救。"),
 "r881-spy-average-correlation-timing": dict(PW, st="宏观择时", fq="月频", asset="SPY",
   title="平均相关择时 SPY（Pollet & Wilson 2010）：S&P 500 成分过去 63 日平均两两相关的 120 月 z 值决定 SPY 仓位 0.5–1.5 倍，月调",
   claim="个股之间平均相关性升高代表总风险升高，正向预测下一季度市场超额收益；原文是 1963–2006 季度回归，没有给交易规则。",
   tags=["timing", "monthly", "spy", "correlation"], family="spy-average-correlation-timing",
   relatives=["r773-sector-correlation-acceleration", "r228-sector-dispersion-timing", "r80-skew-dispersion-timing", "r108-spy-volatility-managed"], pre="PRE_REGISTER_batch4.md", script="backtest_batch4.py", versions=3,
   rule=TM + "每月末算当期成分（63 日收益齐全，约 500 只）日收益相关矩阵非对角元素均值 AC；z = (AC − 过去 120 个月均值)/标准差（不含当月，至少 60 个月）；SPY 仓位 w = clip(1 + 0.5z, 0.5, 1.5)，下一交易日起生效。缩放系数和上下限是跑前拍的，没调。全窗口平均仓位 0.98，169 个月有调整。",
   death="第一关，全窗口 t −1.15，alpha 年化 −1.54%、beta 1.18；留出段 alpha −1.23%/年、t −0.51；10bps 下 t −1.20。毛版 t −1.09。最大回撤 −67.6% 对 SPY −50.8%，2008 年 −52.1%。机制：危机里平均相关飙升，规则在 2008 年秋季加到 1.5 倍仓位，正好吃满下跌；2007 年后高相关并没有预示更高的后续收益。",
   rescue="预注册变体 r881b（相关 z 减方差 z）t 0.48 killed；r881c（二元版）换仓 36 次 <100 blocked。毛版都 <1.5，按预注册不救。"),
 "r881b-spy-correlation-minus-variance-timing": dict(PW, st="宏观择时", fq="月频", asset="SPY",
   title="平均相关减平均方差择时 SPY（r881 的预注册变体，原文两个方向一起用）：仓位 clip(1 + 0.25(zAC − zAV), 0.5, 1.5)",
   claim="原文：控制平均相关后，个股平均方差的上升与未来超额收益负相关；两者相减当择时信号。",
   tags=["timing", "monthly", "spy", "correlation"], family="spy-average-correlation-timing",
   relatives=["r881-spy-average-correlation-timing"], pre="PRE_REGISTER_batch4.md", script="backtest_batch4.py", versions=3,
   rule=TM + "AC 同 r881；AV = 同窗口个股日收益方差的等权均值；两者各自按过去 120 个月做 z；w = clip(1 + 0.25(zAC − zAV), 0.5, 1.5)。全窗口平均仓位 1.00，225 个月有调整。",
   death="第一关，全窗口 t 0.48，alpha 年化 +0.57%、beta 1.02；留出段 alpha −0.04%/年、t −0.03、Sharpe 0.93（留出段 alpha t 不到 1）；10bps 下 t 0.44。毛版 t 0.52。年化 +11.28% 对 SPY +10.62%，最大回撤 −46.7% 对 −50.8%：减方差项让它在 2008、2020 年降了仓，但 alpha 太小。",
   rescue="这是 r881 的预注册变体，毛版 <1.5，不救。"),
 "r881c-spy-average-correlation-binary": dict(PW, st="宏观择时", fq="月频", asset="SPY", blocked=True,
   title="平均相关二元择时 SPY（r881 的预注册变体）：平均相关不低于过去 120 个月中位数持 100% SPY，否则 50%（探索性，交易数不足）",
   claim="同 r881，用二元仓位代替连续仓位。",
   tags=["timing", "monthly", "spy", "correlation", "exploratory"], family="spy-average-correlation-timing",
   relatives=["r881-spy-average-correlation-timing"], pre="PRE_REGISTER_batch4.md", script="backtest_batch4.py", versions=3,
   rule=TM + "AC 同 r881；AC ≥ 过去 120 个月 AC 中位数 → 100% SPY，否则 50% SPY + 50% 现金。全窗口平均仓位 0.75。",
   death="blocked：20 年只换仓 36 次，不到 100 次的下限，按规则判 blocked，下面是探索性数字。全窗口 t −0.74，alpha 年化 −0.60%、beta 0.85；留出段 alpha −1.01%/年、t −0.67；毛版 t −0.68。即使交易数够也过不了第一关。",
   rescue="交易数不足的结构性问题，换参数也不会多出换仓；不救。"),
 "r882-spy-correlation-neglect-timing": dict(GW, st="日历效应", fq="月频", asset="SPY",
   title="Correlation Neglect 市场择时（Guo & Wachter 2026）：上一个 newsy/repetitive 月 SPY 超额收益偏离均值，newsy 目标月反转、repetitive 目标月延续，按 5% 波动缩放，仓位 ±3",
   claim="季度第一个月（newsy）的收益正向预测第二个月（延续），第二个月的收益负向预测下季度第一个月（反转），作者归因于投资者忽视月份间的相关；1926–2024 两臂差 −0.548（t −4.29），称样本内 beta 中性择时 Sharpe 约 0.4。",
   tags=["timing", "monthly", "spy", "earnings-cycle"], family="earnings-cycle-autocorrelation-timing",
   relatives=["r496-correlation-neglect-industry", "r79-spy-earnings-calendar-composite4"], pre="PRE_REGISTER_batch5.md", script="backtest_batch5.py", versions=2,
   rule=TM + "同一来源的 r496（muse 2026-12-15）是 KF49 行业截面改编（t −1.09 killed）；本条是原文的主结果：市场层面时间序列择时，r496 没测过。newsy = 1/4/7/10 月、repetitive = 2/5/8/11 月；目标月 t 的预测量 z = ±(SPY 超额收益_{nr(t)} − 1995-02 起扩展均值)（repetitive 取 +、newsy 取 −），第三个月 z = 0；缩放 k = 5%/(过去未缩放策略收益 z·mkt 的年化标准差)；仓位 w = clip(k·z, −3, 3)，空 SPY 时空头名义按 GC 0.5%/年计借券费。全窗口平均仓位 0.01（−1.50 到 +0.89），三分之二的月份有仓位。",
   death="第一关，全窗口 t 1.09（离 2 差 0.91），alpha 年化 +1.15%、beta 0.05；留出段 alpha −1.42%/年、t −1.26、Sharpe 0.64，第二关也不过；10bps 下 t 0.93。毛版 t 1.28。最大回撤只有 −8.0%，熊市段 Sharpe 0.95，但 2021 年后预测方向失灵。机制：原文最强的证据来自 1926–2006 长样本，近 20 年约 160 个有效月，系数估计噪声大；作者称的 Sharpe 0.4 是样本内。",
   rescue="预注册变体 r882b（满仓 SPY 上叠加）t 1.26，killed。两版毛版 1.28/1.41 都 <1.5，按预注册不救；留出段两版都是负 alpha，换参数就是调参。"),
 "r882b-spy-correlation-neglect-overlay": dict(GW, st="日历效应", fq="月频", asset="SPY",
   title="Correlation Neglect 择时叠加满仓 SPY（r882 的预注册变体，可投资版）：仓位 clip(1 + 缩放预测量, 0, 2)",
   claim="同 r882，在 100% SPY 上叠加择时信号。",
   tags=["timing", "monthly", "spy", "earnings-cycle"], family="earnings-cycle-autocorrelation-timing",
   relatives=["r882-spy-correlation-neglect-timing", "r496-correlation-neglect-industry"], pre="PRE_REGISTER_batch5.md", script="backtest_batch5.py", versions=2,
   rule=TM + "预测量和缩放同 r882；w = clip(1 + k·z, 0, 2)，第三个月 100% SPY。全窗口平均仓位 1.01（0 到 1.89）。",
   death="第一关，全窗口 t 1.26（离 2 差 0.74），alpha 年化 +1.40%、beta 1.05；留出段 alpha −1.34%/年、t −1.21、Sharpe 0.84；10bps 下 t 1.12。毛版 t 1.41。年化 +12.42% 对 SPY +10.62%、最大回撤 −45.1% 对 −50.8%，超额全在 2021 年前。",
   rescue="这是 r882 的预注册变体，毛版 <1.5，不救。"),
 "r883-tv-etf-rotation-momentum-volatility": dict(TV, st="配置轮动", fq="月频", asset="多资产ETF", blocked=True,
   title="TradingView ETF 风险调整动量轮动（Konscio）：SPY/QQQ/EFA/EEM 按 1/3/6/12 月收益均值除以 252 日波动取最高 1 只满仓，月调（探索性，交易数不足）",
   claim="风险调整后动量最强的股票指数 ETF 下个月继续领先；作者没给回测数字。",
   tags=["etf", "rotation", "momentum", "monthly", "exploratory"], family="etf-risk-adjusted-momentum-top1",
   relatives=["r16-split-lookback", "r17-haa", "r20-vaa-g12", "r16-gpm", "r618-lazy-man-country-momentum"], pre="PRE_REGISTER_batch6.md", script="backtest_batch6.py", versions=2,
   rule="SPY/QQQ/EFA/EEM 复权收盘（Johnbrick123/sp500-data）；脚本原版是巴黎上市的 S&P 500、Nasdaq-100、STOXX Europe 600、MSCI EM，这里用美国上市代理（欧洲没有 VGK 数据，用 EAFE 的 EFA 代替）。分数 = mean(R_21, R_63, R_126, R_252)/(252 日日收益年化波动)，每月末持最高 1 只、满仓，策略侧扣 RF；成本单边 5bps × 换手。持有月数：QQQ 110、SPY 75、EEM 35、EFA 20。",
   death="blocked：20 年只开仓 64 次，不到 100 次的下限，按规则判 blocked，下面是探索性数字。全窗口 t 0.23，alpha 年化 +0.51%、beta 1.10；留出段 alpha −1.79%/年、t −0.56；毛版 t 0.38。年化 +11.53% 对 SPY +10.62%、最大回撤 −57.9% 对 −50.8%：基本是 SPY/QQQ 二选一，超额来自 QQQ 的 beta。",
   rescue="交易数不足是 4 只取 1 的结构问题；预注册变体 r883b（200 日线过滤）同样 blocked。不救。"),
 "r883b-tv-etf-rotation-momentum-volatility-200dma": dict(TV, st="配置轮动", fq="月频", asset="多资产ETF", blocked=True,
   title="TradingView ETF 风险调整动量轮动 + 200 日均线过滤（r883 的预注册变体，脚本自带选项）：SPY 低于 200 日线时改持 SPY（探索性，交易数不足）",
   claim="同 r883，加脚本自带的区制过滤（原版改持 MSCI World，这里没有 URTH/ACWI，用 SPY）。",
   tags=["etf", "rotation", "momentum", "monthly", "exploratory"], family="etf-risk-adjusted-momentum-top1",
   relatives=["r883-tv-etf-rotation-momentum-volatility"], pre="PRE_REGISTER_batch6.md", script="backtest_batch6.py", versions=2,
   rule="同 r883；每月末 SPY 收盘低于其 200 日均线时改持 SPY。持有月数：SPY 118、QQQ 90、EFA 17、EEM 15。",
   death="blocked：20 年只开仓 63 次（<100），探索性数字：全窗口 t 0.08，alpha 年化 +0.12%、beta 1.02；留出段 alpha −1.78%/年、t −0.62；毛版 t 0.31。过滤只是把熊市里的仓位换成同样会跌的 SPY，熊市段 Sharpe −0.64 和 SPY 一样。",
   rescue="这是 r883 的预注册变体，不救。"),
}


def pct(x):
    return "%+.2f%%" % (x * 100)


def entry(i, meta):
    R = json.load(open(os.path.join(HERE, "results_%s.json" % i)))
    sg = R["segments"]; f = R["full"]; h = R["holdout"]; cum = R["cumulative"]; W = R["window"]
    seg = {k: {"n": sg[k]["n"], "sharpe": round(sg[k]["sharpe"], 3), "spy_sharpe": round(sg[k]["spy_sharpe"], 3),
               "gate": round(sg[k]["gate"], 3)} for k in ["screen", "holdout", "full"]}
    seg.update({"gate_version": "v2026-12-09", "vs_spy": True})
    for k in ["bear", "non_bear"]:
        seg[k] = {"n": sg[k]["n"], "sharpe": round(sg[k]["sharpe"], 3), "spy_sharpe": round(sg[k]["spy_sharpe"], 3)}
    trades = R["trades"]["rebalances_with_change"]
    ann = R["annualized"]
    blocked = meta.get("blocked", False)
    tier = "blocked" if blocked else R["tier"]
    res = {"sample": "%s->%s" % (W["start"][:7], W["end"][:7]), "sharpe": round(sg["full"]["sharpe"], 3),
           "baseline_sharpe": round(sg["full"]["spy_sharpe"], 3),
           "strategy": pct(cum["strategy_total"]), "baseline": pct(cum["spy_total"]),
           "excess_pp": round((cum["strategy_total"] - cum["spy_total"]) * 100, 2),
           "excess_ann_pp": round((ann["strategy"] - ann["spy"]) * 100, 2),
           "max_dd": pct(R["max_drawdown"]["strategy"]), "trades": trades, "segments": seg,
           "alpha_t": round(f["t_gate"], 2), "alpha_ols": round(f["t_ols"], 2), "alpha_nw": round(f["t_nw"], 2),
           "alpha_ann": round(f["alpha_annual"] * 100, 2), "beta": round(f["beta"], 3),
           "holdout_t": round(h["t_gate"], 2), "holdout_alpha_ann": round(h["alpha_annual"] * 100, 2),
           "holdout_sharpe": round(sg["holdout"]["sharpe"], 3), "dsr": None, "spa_p": None, "pbo": None,
           "ff_alpha_ann": None, "ff_alpha_t": None, "factor_tilt": None,
           "cost_stress_tier": R["cost_sensitivity"]["cost_verdict"],
           "turnover_per_year": round(R["turnover_per_year"], 2),
           "cost_drag_bps_per_year": round(R["cost_drag_bps_per_year"], 1),
           "gate_tier": tier, "label": R["label"], "exploratory": blocked,
           "cash_convention": ("CASH=max(0,1-long)；零成本多空做空回款不计息" if "long-short" in meta["tags"] else "满仓或择时：未投资部分按 RF")}
    g = R["gross_0bps"]; cs = R["cost_sensitivity"]["10bps"]
    fq = {"monthly": "月度", "weekly": "周度", "daily": "日度"}[R["frequency"]]
    ratio = "70/30" if R["frequency"] == "monthly" else "80/20"
    notes = "\n".join([
        "标签「%s」。%s" % (R["label"], HEAD),
        "家族 %s；亲戚 %s。本点子共试 %d 个版本（见抢救一行）。" % (meta["family"], json.dumps(meta["relatives"], ensure_ascii=False), meta["versions"]),
        meta["rule"],
        "窗口 %s→%s（%s评估，%d 期，%s，留出段从 %s 起）。门：全窗口 alpha 年化 %s、beta %.2f、相关 %.2f，t_ols %.2f、t_nw %.2f，取 t=%.2f（win 门槛 3.69）；留出段 alpha 年化 %s（t=%.2f）、Sharpe %.2f；10bps 下 t %.2f（tier %s）。" % (
            W["start"], W["end"], fq, W["n_periods"], ratio, W["split_date"], pct(f["alpha_annual"]), f["beta"], f["corr"], f["t_ols"], f["t_nw"], f["t_gate"],
            pct(h["alpha_annual"]), h["t_gate"], sg["holdout"]["sharpe"], cs["t_gate"], cs["tier"]),
        "分段 Sharpe（rf=0）：筛选段 %.2f 对 SPY %.2f；留出段 %.2f 对 %.2f；熊市段 %.2f 对 %.2f；非熊市段 %.2f 对 %.2f；全窗口 %.2f 对 %.2f。累计 %s（累计）对 SPY %s（累计），年化 %s 对 %s，最大回撤 %.1f%% 对 %.1f%%；交易 %d 次，换手 %.1f 倍/年，年化成本拖累约 %.0fbps。" % (
            sg["screen"]["sharpe"], sg["screen"]["spy_sharpe"], sg["holdout"]["sharpe"], sg["holdout"]["spy_sharpe"],
            sg["bear"]["sharpe"], sg["bear"]["spy_sharpe"], sg["non_bear"]["sharpe"], sg["non_bear"]["spy_sharpe"],
            sg["full"]["sharpe"], sg["full"]["spy_sharpe"], pct(cum["strategy_total"]), pct(cum["spy_total"]),
            pct(ann["strategy"]), pct(ann["spy"]), R["max_drawdown"]["strategy"] * 100, R["max_drawdown"]["spy"] * 100,
            trades, R["turnover_per_year"], R["cost_drag_bps_per_year"]),
        "0bps 毛版：t %.2f、alpha 年化 %s，留出段 alpha %s（t %.2f）。" % (g["t_gate"], pct(g["alpha_annual"]), pct(g["holdout_alpha_annual"]), g["holdout_t"]),
        ("结论：" if blocked else "死因：") + meta["death"], "抢救：" + meta["rescue"],
        "代码：%s（%s、%s、results_%s.json、returns_%s.csv；共用 lib.py、xs_engine.py、etf_engine.py、run_common.py）。数据：Yahoo、Ken French 官网、HuggingFace、FRED 云端仍连不上，未算 FF5+Mom 回归（只有 win 才需要）。" % (DIR, meta["pre"], meta["script"], i, i)])
    kill = ("交易数 %d 次 <100，按规则 blocked（探索性 t %.2f）" % (trades, f["t_gate"]) if blocked else
            "全窗口 t=%.2f，离候选线 2 差 %.2f（离 win 门槛 3.69 差 %.2f）；留出段 alpha 年化 %s、t=%.2f" % (
                f["t_gate"], 2 - f["t_gate"], 3.69 - f["t_gate"], pct(h["alpha_annual"]), h["t_gate"]))
    return {"id": i, "kind": "strategy", "aliases": [], "date_added": DAY, "updated_by": "claude", "date_updated": DAY,
            "priority": None, "tags": meta["tags"], "note_url": None, "deployment": None, "trade_role": R["label"],
            "title": meta["title"], "source": meta["source"], "source_name": meta["source_name"], "source_url": meta["source_url"],
            "status": "backlog" if blocked else "killed", "verdict": "blocked" if blocked else "fail",
            "claim": meta["claim"], "baseline": "SPY buy-hold",
            "ready_to_trade": "🔴 不建议：交易数不足（blocked）" if blocked else "🔴 不建议：已 killed",
            "key_flaw": None, "gate_version": "v2026-12-09", "family": meta["family"], "relatives": meta["relatives"],
            "trials": meta["versions"], "strategy_type": meta["st"], "frequency": meta["fq"], "asset": meta["asset"],
            "result": res, "kill_reason": kill, "notes": notes}


if __name__ == "__main__":
    path = sys.argv[1]
    cat = json.load(open(path))
    have = {x["id"] for x in cat["ideas"]}
    new = [entry(i, m) for i, m in E.items() if i not in have]
    for x in new:  # 单位校验（AGENT.md）：ff_alpha_ann 小数、alpha_ann 百分数
        assert x["result"]["ff_alpha_ann"] is None or abs(x["result"]["ff_alpha_ann"]) <= 1.5
    cat["ideas"].extend(new)
    cat["updated"] = DAY
    txt = json.dumps(cat, ensure_ascii=False, indent=1) + "\n"
    open(path, "w").write(txt)
    print("added", len(new), "total", len(cat["ideas"]))
