"""2026-12-17（claude，0445 PT）把本轮 results_*.json 写成 catalog 条目（result 字段格式照 2026-12-16 版 / muse 条目）。
用法：python3 build_catalog.py ../../ideas/catalog.json   （只追加本轮 15 条，不动别的条目）"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
DAY = "2026-12-17"
DIR = "trading-ideas/backtests/2026-12-17-0445/"
HEAD = ("2026-12-17 新点子（claude 每日挖掘，无人值守；完整流程，规则跑前写进 PRE_REGISTER_batch*.md；现行门 v2026-12-09，"
        "gate.py evaluate(n_eff=450)，win 门槛 3.69；本轮 8 个新点子 15 个版本：0 win、0 暂定、0 候选，15 killed；"
        "muse 当天已用到 r638，本轮从 r639 起编号）。")

SP = "时点 S&P 500 成分（剔除 SPY）、Johnbrick123/sp500-data 复权日价；每月末等权建仓、持有期漂移；零成本多空（self_financing），空头借券 GC 0.5%/年；成本单边 5bps × 换手。"
E = {
 "r639-sp500-price-path-convexity": dict(
   title="价格路径凸性（JFQA 2025）：S&P 500 当月日收盘路径越凹越好，凸性最低 1/5 多、最高 1/5 空，月调",
   claim="当月价格先跌后涨（凸）的股票下月跑输、先涨后跌（凹）的跑赢；原文 1963–2022 全美股 0.84%/月（t 6.29），大盘股 0.76%/月（t 5.29）。",
   source="paper", source_name="Price Path Convexity（JFQA 已接收稿，2025）",
   source_url="https://jfqa.org/wp-content/uploads/2025/05/25822_Price-path-convexity.pdf",
   tags=["cross-sectional", "reversal", "long-short", "monthly", "sp500"], family="sp500-short-horizon-reversal",
   relatives=["r180-sp500-asymmetric-residual-reversal", "r184-sp500-peer-relative-reversal", "r299-sp500-short-term-momentum", "r84-sp500-moving-average-distance"],
   pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=2,
   rule=SP + "信号 CON = (当月首日收盘与末日收盘的中点 − 当月日收盘均值) / 中点；做多 CON 最低 1/5、做空最高 1/5。与原文差别：等权（无市值数据）、只限 S&P 500。",
   death="死因：第一关，全窗口 t 0.97（离 2 差 1.03），alpha 年化 +3.19%、beta −0.04；留出段 alpha +2.61%/年但 t 0.45、Sharpe 0.16，第二关也不过；10bps 下 t 0.40。毛版 t 1.69：年换手 37 倍、成本拖累约 1.9%/年吃掉一半 alpha。机制：大盘股里短期反转类信号本来就弱（同家族 r180/r184/r299 都死），凸性在 2019–2020 年连亏（−15.5%、−23.1%）。",
   rescue="r639b（预注册：只用最后 10 个交易日，原文变体）t −0.85，killed；成本是硬伤，月度短期信号在 S&P 500 不再追加。"),
 "r639b-sp500-price-path-convexity-10d": dict(
   title="价格路径凸性 10 日版（r639 的预注册救援）：只用月末最后 10 个交易日算凸性",
   claim="同 r639，用原文的 10 日窗口变体（这里仍月度持有）。",
   source="paper", source_name="Price Path Convexity（JFQA 已接收稿，2025）",
   source_url="https://jfqa.org/wp-content/uploads/2025/05/25822_Price-path-convexity.pdf",
   tags=["cross-sectional", "reversal", "long-short", "monthly", "sp500"], family="sp500-short-horizon-reversal",
   relatives=["r639-sp500-price-path-convexity"], pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=2,
   rule=SP + "信号同 r639，但只用月末最后 10 个交易日的收盘；五分位多低空高。",
   death="死因：第一关，全窗口 t −0.85，alpha 年化 −2.01%；留出段 alpha −4.29%/年。毛版 t 只有 0.14，10 日窗口没有信号。",
   rescue="这是 r639 的救援，不再救。"),
 "r640-sp500-smad-10d-ma-distance": dict(
   title="短期均线距离 SMAD（FAJ 2025）：S&P 500 月末价相对 10 日均价最低 1/5 多、最高 1/5 空，月调",
   claim="月末价格高出 10 日均线越多（显著上冲），投资者过度反应，下月收益越低。",
   source="paper", source_name="Short-Term Moving Average Distance and the Cross-Section of Stock Returns, Financial Analysts Journal 81(4), 2025",
   source_url="https://rpc.cfainstitute.org/research/financial-analysts-journal/2025/short-term-moving-average-distance",
   tags=["cross-sectional", "reversal", "long-short", "monthly", "sp500"], family="sp500-short-horizon-reversal",
   relatives=["r84-sp500-moving-average-distance", "r639-sp500-price-path-convexity", "r299-sp500-short-term-momentum"],
   pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=2,
   rule=SP + "SMAD = 月末收盘 / 最后 10 个交易日收盘均值 − 1；做多最低 1/5、做空最高 1/5。全文付费墙，只按摘要实现（比率口径、五分位是我们的选择）。和 r84（21/200 日均线比、正向）不同。",
   death="死因：第一关，全窗口 t 0.43（离 2 差 1.57），alpha 年化 +1.29%、beta 0.19；留出段 alpha −2.40%/年。毛版 t 1.24，年换手 38 倍、成本拖累约 1.9%/年。机制：和短期反转高度重叠，大盘股里扣成本后没有剩余。",
   rescue="r640b（预注册：十分位）t 0.17，killed；不再追加。"),
 "r640b-sp500-smad-decile": dict(
   title="短期均线距离 SMAD 十分位版（r640 的预注册救援）",
   claim="同 r640，只取最极端的 1/10。",
   source="paper", source_name="Short-Term Moving Average Distance and the Cross-Section of Stock Returns, FAJ 81(4), 2025",
   source_url="https://rpc.cfainstitute.org/research/financial-analysts-journal/2025/short-term-moving-average-distance",
   tags=["cross-sectional", "reversal", "long-short", "monthly", "sp500"], family="sp500-short-horizon-reversal",
   relatives=["r640-sp500-smad-10d-ma-distance"], pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=2,
   rule=SP + "信号同 r640，做多最低 1/10、做空最高 1/10。",
   death="死因：第一关，全窗口 t 0.17，alpha 年化 +0.65%；留出段 alpha −4.03%/年；最大回撤 −52.8%。极端组噪声更大，没有更强。",
   rescue="这是 r640 的救援，不再救。"),
 "r641-sp500-factor-max": dict(
   title="因子 MAX（Wang & Zeng 2025）：S&P 500 自建 13 个价格/成交量因子，上月最大日收益最高 3 个做多、最低 3 个做空",
   claim="上月出现过最大单日涨幅的因子下月继续跑赢；原文 172 个因子 0.32%/月（t 5.9），控制因子动量后仍在。",
   source="paper", source_name="Liyao Wang & Ming Zeng (2025), Factor MAX and Predictable Factor Returns；Larry Swedroe 的 Alpha Architect 综述",
   source_url="https://alphaarchitect.com/factor-max/",
   tags=["factor-timing", "factor-momentum", "long-short", "monthly", "sp500"], family="factor-timing-factor-momentum",
   relatives=["r19-factor-momentum", "r607-kf-factor-timing-tstat", "r12-max-lottery", "r541-sector-max-ls"],
   pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py", versions=2,
   rule="因子：Ken French / OSAP 官方序列云端连不上，改在时点 S&P 500 成分上自建 13 个五分位等权多空因子（MOM 12-1、STR、VOL60、BETA252、MAX、52 周高点、成交额、12-7 动量、60-13 长期反转、同月季节性、IVOL、偏度、Amihud）。每月末按各因子当月最大日毛收益排序，最高 3 个各 +1/3、最低 3 个各 −1/3，持有下月。换手 = Σ|w|×因子自身换手 + Σ|Δw|×2（偏保守）；借券 GC 0.5%/年。与原文最大差别：因子只有 13 个、只限大盘股。",
   death="死因：第一关，全窗口 t −0.30，alpha 年化 −0.97%、beta −0.76；留出段 alpha +2.18%/年但 t 0.38、Sharpe −0.20。毛版 t 1.07 也过不了门（换手估算偏保守，年换手 77 倍，但成本不是唯一死因）。机制：13 个大盘股因子里多数自身是负收益（beta、波动、52 周高点、季节性年化 −2%~−4%），因子层面的 MAX 排序挑不出持续赢家；空低 MAX 因子带来 −0.76 的 beta，2009 年大亏，最大回撤 −91.7%。",
   rescue="r641b（预注册：只做多高 MAX 因子）t 0.35，killed；13 因子等权诊断 t 0.55。自建因子池太小、太弱，这个家族在 S&P 500 自建因子上不再追加。"),
 "r641b-sp500-factor-max-long-only": dict(
   title="因子 MAX 只做多版（r641 的预注册救援）：只持上月最大日收益最高的 3 个因子",
   claim="同 r641，去掉做空低 MAX 因子那条腿。",
   source="paper", source_name="Liyao Wang & Ming Zeng (2025), Factor MAX and Predictable Factor Returns",
   source_url="https://alphaarchitect.com/factor-max/",
   tags=["factor-timing", "factor-momentum", "long-short", "monthly", "sp500"], family="factor-timing-factor-momentum",
   relatives=["r641-sp500-factor-max"], pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py", versions=2,
   rule="同 r641 的 13 个自建因子，只持 FMAX 最高 3 个各 +1/3（每个因子本身仍是零成本多空）。",
   death="死因：第一关，全窗口 t 0.35，alpha 年化 +1.09%、beta −0.72；留出段 alpha +2.99%/年、t 0.61。高 MAX 因子多是低波动/低 beta 一类的空大盘暴露，beta 很负，2009 年和 2020 年后反弹里大亏，最大回撤 −86.1%。",
   rescue="这是 r641 的救援，不再救。"),
 "r642-sector-relative-breadth-rotation": dict(
   title="行业相对广度轮动（phuazz Strategy A）：9 只 SPDR 行业按成分股站上 200 日均线比例减平均排序，前 4 且高于平均的按相对广度加权，周度",
   claim="成分股普遍走强（广度高）的行业接下来继续跑赢；作者 2018 年起模拟，混合组合 Sharpe 1.12。",
   source="blog", source_name="phuazz, Breadth-thrust ETF research（Strategy A，美国行业 sleeve）",
   source_url="https://phuazz.github.io/breadth-thrust-etf/",
   tags=["sector-etf", "breadth", "rotation", "long-only", "weekly"], family="sector-etf-rotation",
   relatives=["r301-asset-class-ma-distance-rotation", "r301b-asset-class-ma-distance-rotation-ew", "r99-spy-breadth-200d-regime"],
   pre="PRE_REGISTER_batch3.md", script="backtest_batch3.py", versions=2, freq="D",
   rule="同一来源页面的 Strategy B 是 r301/r301b（资产类均线距离轮动），本条是 Strategy A。Universe：XLB XLE XLF XLI XLK XLP XLU XLV XLY（原文 14 只，2018 后新增的 XLRE/XLC 和宽基不用）。数据无成分表：每月末把 S&P 500 成分股归到过去 252 日超额收益相关性最高的那只 SPDR。每周最后一个交易日算各行业广度（站上 200 日均线的比例），相对广度 = 广度 − 平均，取前 4 且 > 0 的按相对广度加权，下一交易日收盘成交；只做多满仓，成本单边 5bps。",
   death="死因：第一关，全窗口 t 0.21（离 2 差 1.79），alpha 年化 +0.47%、beta 0.76；留出段 alpha −4.08%/年、t −0.86。毛版 t 0.63，年换手 18.7 倍。机制：广度高的行业多半已涨过，周度追涨在行业层面没有延续；熊市段 Sharpe −0.60 比 SPY −0.44 还差。",
   rescue="r642b（预注册：月度调仓）t 0.58，killed；行业轮动家族不再追加。"),
 "r642b-sector-relative-breadth-rotation-monthly": dict(
   title="行业相对广度轮动月度版（r642 的预注册救援）",
   claim="同 r642，月末算、下月首日成交，降换手。",
   source="blog", source_name="phuazz, Breadth-thrust ETF research（Strategy A）",
   source_url="https://phuazz.github.io/breadth-thrust-etf/",
   tags=["sector-etf", "breadth", "rotation", "long-only", "monthly"], family="sector-etf-rotation",
   relatives=["r642-sector-relative-breadth-rotation"], pre="PRE_REGISTER_batch3.md", script="backtest_batch3.py", versions=2,
   rule="同 r642，改为月末算信号、下月第一个交易日收盘成交，月度评估。",
   death="死因：第一关，全窗口 t 0.58（离 2 差 1.42），alpha 年化 +1.22%、beta 0.78；留出段 alpha −0.15%/年。降换手后成本拖累降到 0.37%/年，但毛版 t 也只有 0.76，信号本身弱。",
   rescue="这是 r642 的救援，不再救。"),
 "r643-sp500-coskewness": dict(
   title="协偏度（Harvey & Siddique 2000）：S&P 500 过去 60 个月对市场平方项暴露最低 1/5 多、最高 1/5 空，月调",
   claim="对市场平方项暴露为负（大跌时跟着跌得更狠）的股票，投资者要求更高收益。",
   source="paper", source_name="Harvey & Siddique (2000), Conditional Skewness in Asset Pricing Tests, Journal of Finance 55(3)",
   source_url="https://doi.org/10.1111/0022-1082.00247",
   tags=["cross-sectional", "higher-moment", "long-short", "monthly", "sp500"], family="sp500-higher-moment",
   relatives=["r101-sp500-downside-beta", "r582-sp500-realized-skewness-weekly", "r226-cross-asset-etf-skewness"],
   pre="PRE_REGISTER_batch3.md", script="backtest_batch3.py", versions=3,
   rule=SP + "信号：过去 60 个月（缺 ≤6 个月）月超额收益对 SPY 超额 r_m 和 (r_m − 均值)² 回归，取平方项系数；做多最低 1/5、做空最高 1/5。",
   death="死因：10bps 压力测试硬门。5bps 下全窗口 t 2.04（候选档，离 3 差 0.96），alpha 年化 +4.44%、beta 0.02；留出段 alpha +4.32%/年、t 1.26、Sharpe 0.62，第二关过；但 10bps 下全窗口 t 1.90 < 2，按规则判 killed。年换手 6.1 倍、成本拖累 0.30%/年。毛版 t 2.41。机制：alpha 高度集中在危机年（2008 +43.2%、2020 +27.5%），平常年份正负交替，像是做多崩盘对冲而不是稳定溢价；熊市段 Sharpe −0.19（SPY −0.64）。",
   rescue="预注册救援 r643b（只做多）t 0.36，killed；看了结果后按死因（成本）加救援 r643c（季度调仓降换手）t 1.82，killed，季度持有让信号衰减得比省下的成本还多。本条是本轮最接近的一条，家族 sp500-higher-moment 另试 r644/r644b/r645/r646 都 killed，不再追加。"),
 "r643b-sp500-coskewness-long": dict(
   title="协偏度只做多版（r643 的预注册救援）：协偏度最低 1/5 等权满仓",
   claim="同 r643，只留多头腿。",
   source="paper", source_name="Harvey & Siddique (2000), JF 55(3)", source_url="https://doi.org/10.1111/0022-1082.00247",
   tags=["cross-sectional", "higher-moment", "long-only", "monthly", "sp500"], family="sp500-higher-moment",
   relatives=["r643-sp500-coskewness"], pre="PRE_REGISTER_batch3.md", script="backtest_batch3.py", versions=3,
   rule="同 r643 的信号，只做多最低 1/5，满仓（策略侧扣 RF）。",
   death="死因：第一关，全窗口 t 0.36，alpha 年化 +0.69%、beta 1.18；留出段 alpha +1.83%/年、t 0.49。多头腿是高 beta 股票，跌市放大亏损（最大回撤 −55.7%），alpha 全在空头腿那边。",
   rescue="这是 r643 的预注册救援，不再救。"),
 "r643c-sp500-coskewness-quarterly": dict(
   title="协偏度季度调仓版（r643 按死因的救援）：信号不变，只在 3/6/9/12 月末调仓",
   claim="同 r643；r643 死在 10bps 压力测试，季度调仓降换手。",
   source="paper", source_name="Harvey & Siddique (2000), JF 55(3)", source_url="https://doi.org/10.1111/0022-1082.00247",
   tags=["cross-sectional", "higher-moment", "long-short", "quarterly", "sp500"], family="sp500-higher-moment",
   relatives=["r643-sp500-coskewness", "r643b-sp500-coskewness-long"], pre="PRE_REGISTER_batch4.md", script="backtest_batch4.py", versions=3,
   rule=SP + "信号同 r643，只在季度末调仓、季度内漂移，月度评估。看了 r643 结果后才加的救援，试验数 +1，如实记账。",
   death="死因：第一关，全窗口 t 1.82（离 2 差 0.18），alpha 年化 +3.94%、beta 0.01；留出段 alpha +7.17%/年、t 2.07、Sharpe 1.00（第二关过）；10bps 下 t 1.72。年换手从 6.1 降到 4.0，但毛版 t 也从 2.41 降到 2.15，持有期拉长让信号衰减。",
   rescue="这是 r643 的第二次救援，不再救。"),
 "r644-sp500-lower-tail-dependence": dict(
   title="下尾相依 LTD（Chabi-Yo, Ruenzi & Weigert 2018）：S&P 500 过去 252 日与市场下尾相依最高 1/5 多、最低 1/5 空，月调",
   claim="大盘暴跌时跟着暴跌的（崩盘敏感）股票平时收益更高；原文与 beta、下行 beta、协偏度都不同。",
   source="paper", source_name="Chabi-Yo, Ruenzi & Weigert (2018), Crash Sensitivity and the Cross Section of Expected Stock Returns, JFQA 53(3)",
   source_url="https://econpapers.repec.org/RePEc:cup:jfinqa:v:53:y:2018:i:03:p:1059-1100_00",
   tags=["cross-sectional", "higher-moment", "tail-risk", "long-short", "monthly", "sp500"], family="sp500-higher-moment",
   relatives=["r643-sp500-coskewness", "r101-sp500-downside-beta"], pre="PRE_REGISTER_batch4.md", script="backtest_batch4.py", versions=2,
   rule=SP + "LTD 用非参数经验版（原文用 copula）：过去 252 日（有效 ≥200），P(个股 ≤ 自身 10% 分位 | SPY ≤ 10% 分位)；做多最高 1/5、做空最低 1/5。",
   death="死因：第一关，全窗口 t −0.29，alpha 年化 −0.70%、beta 0.37；留出段 alpha −2.12%/年。毛版 t 0.15。机制：经验 LTD 在大盘股里基本就是 beta，排序后只剩 0.37 的净 beta，没有额外溢价。",
   rescue="r644b（预注册：504 日窗口）t −0.61，killed；不再追加。"),
 "r644b-sp500-lower-tail-dependence-24m": dict(
   title="下尾相依 LTD 504 日窗口版（r644 的预注册救援）",
   claim="同 r644，窗口拉长到两年，降噪降换手。",
   source="paper", source_name="Chabi-Yo, Ruenzi & Weigert (2018), JFQA 53(3)",
   source_url="https://econpapers.repec.org/RePEc:cup:jfinqa:v:53:y:2018:i:03:p:1059-1100_00",
   tags=["cross-sectional", "higher-moment", "tail-risk", "long-short", "monthly", "sp500"], family="sp500-higher-moment",
   relatives=["r644-sp500-lower-tail-dependence"], pre="PRE_REGISTER_batch4.md", script="backtest_batch4.py", versions=2,
   rule=SP + "同 r644，窗口 504 日（有效 ≥400）。",
   death="死因：第一关，全窗口 t −0.61，alpha 年化 −1.36%；留出段 alpha −0.98%/年。毛版 t −0.22。",
   rescue="这是 r644 的救援，不再救。"),
 "r645-sp500-cokurtosis": dict(
   title="协峰度（Dittmar 2002）：S&P 500 过去 60 个月对市场立方项暴露最高 1/5 多、最低 1/5 空，月调",
   claim="对市场收益立方项暴露高（极端行情里放大）的股票要求更高收益。",
   source="paper", source_name="Dittmar (2002), Nonlinear Pricing Kernels, Kurtosis Preference, and Evidence from the Cross Section of Equity Returns, Journal of Finance 57(1)",
   source_url="https://doi.org/10.1111/1540-6261.00424",
   tags=["cross-sectional", "higher-moment", "long-short", "monthly", "sp500"], family="sp500-higher-moment",
   relatives=["r643-sp500-coskewness", "r644-sp500-lower-tail-dependence"], pre="PRE_REGISTER_batch5.md", script="backtest_batch5.py", versions=1,
   rule=SP + "信号：过去 60 个月月超额收益对 SPY 超额、离均值平方、离均值立方回归，取立方项系数；做多最高 1/5、做空最低 1/5。选这个家族是因为 r643 离门最近（看了前批结果后选题，如实记账）。",
   death="死因：第一关，全窗口 t −0.54，alpha 年化 −1.31%、beta 0.17；留出段 alpha −0.04%/年。毛版 t −0.21。",
   rescue="不设救援：同家族的只做多（r643b）和降换手（r643c）都没改善，再加变体只是加试验数。"),
 "r646-sp500-kelly-jiang-tail-beta": dict(
   title="尾部风险 beta（Kelly & Jiang 2014）：S&P 500 成分合并日收益算 Hill 尾部指数，对其暴露最高 1/5 多、最低 1/5 空，月调",
   claim="对市场整体尾部风险（λ）上升暴露大的股票要求更高收益；原文高低组年化差约 4–5%。",
   source="paper", source_name="Kelly & Jiang (2014), Tail Risk and Asset Prices, Review of Financial Studies 27(10)",
   source_url="https://doi.org/10.1093/rfs/hhu039",
   tags=["cross-sectional", "higher-moment", "tail-risk", "long-short", "monthly", "sp500"], family="sp500-higher-moment",
   relatives=["r643-sp500-coskewness", "r644-sp500-lower-tail-dependence"], pre="PRE_REGISTER_batch5.md", script="backtest_batch5.py", versions=1,
   rule=SP + "λ_t：当月全部成分股日收益合并，取 5% 分位 u，λ = 均值{ln(R/u) : R < u}（1990 起）；个股尾部 beta = 过去 120 个月（至少 36）月超额收益对 λ(t−1) 回归斜率；做多最高 1/5、做空最低 1/5。原文 λ 用全美股。",
   death="死因：第一关，全窗口 t 0.24，alpha 年化 +0.50%、beta 0.10；留出段 alpha +4.23%/年、t 1.30、Sharpe 0.20。毛版 t 0.60。机制：只用 500 只大盘股，月度 λ 噪声大，个股对它的 beta 估不准。",
   rescue="不设救援，理由同 r645。"),
}

def pct(x):
    return "%+.2f%%" % (x * 100)


def entry(i, meta):
    R = json.load(open(os.path.join(HERE, "results_%s.json" % i)))
    sg = R["segments"]; f = R["full"]; h = R["holdout"]; cum = R["cumulative"]
    seg = {k: {"n": sg[k]["n"], "sharpe": round(sg[k]["sharpe"], 3), "spy_sharpe": round(sg[k]["spy_sharpe"], 3),
               "gate": round(sg[k]["gate"], 3)} for k in ["screen", "holdout", "full"]}
    seg.update({"gate_version": "v2026-12-09", "vs_spy": True})
    for k in ["bear", "non_bear"]:
        seg[k] = {"n": sg[k]["n"], "sharpe": round(sg[k]["sharpe"], 3), "spy_sharpe": round(sg[k]["spy_sharpe"], 3),
                  "gate": round(sg[k]["gate"], 3)}
    trades = R["trades"]["rebalances_with_change"]
    res = {"sample": "2006-12->2026-11", "sharpe": round(sg["full"]["sharpe"], 3),
           "baseline_sharpe": round(sg["full"]["spy_sharpe"], 3),
           "strategy": pct(cum["strategy_total"]), "baseline": pct(cum["spy_total"]),
           "excess_pp": round((cum["strategy_total"] - cum["spy_total"]) * 100, 2),
           "max_dd": pct(R["max_drawdown"]["strategy"]), "trades": trades, "segments": seg,
           "alpha_t": round(f["t_gate"], 2), "holdout_t": round(h["t_gate"], 2),
           "holdout_sharpe": round(sg["holdout"]["sharpe"], 3), "dsr": None, "spa_p": None, "pbo": None,
           "ff_alpha_ann": None, "ff_alpha_t": None, "factor_tilt": None,
           "cost_stress_tier": R["cost_sensitivity"]["cost_verdict"],
           "turnover_per_year": round(R["turnover_per_year"], 1),
           "cost_drag_bps_per_year": round(R["cost_drag_bps_per_year"], 1)}
    if meta.get("blocked"):
        res["gate_tier"] = "blocked"
    g = R["gross_0bps"]; cs = R["cost_sensitivity"]["10bps"]
    ann = R["annualized"]
    notes = "\n".join([
        HEAD,
        "家族 %s；亲戚 %s。本点子共试 %d 个版本（见抢救一行）。" % (meta["family"], json.dumps(meta["relatives"], ensure_ascii=False), meta.get("versions", 2)),
        meta["rule"],
        ("窗口 2006-12→2026-11（日频评估，5029 日，80/20，留出段从 2022-11-25 起）。门：" if meta.get("freq") == "D" else "窗口 2006-12→2026-11（月度评估，240 个月，70/30，留出段从 2020-12 起）。门：") + "全窗口 alpha 年化 %s、beta %.2f、相关 %.2f，t_ols %.2f、t_nw %.2f，取 t=%.2f；留出段 alpha 年化 %s（t=%.2f）、Sharpe %.2f；10bps 下 t %.2f（tier %s）。" % (
            pct(f["alpha_annual"]), f["beta"], f["corr"], f["t_ols"], f["t_nw"], f["t_gate"], pct(h["alpha_annual"]), h["t_gate"],
            sg["holdout"]["sharpe"], cs["t_gate"], cs["tier"]),
        "分段 Sharpe（rf=0）：筛选段 %.2f 对 SPY %.2f；留出段 %.2f 对 %.2f；熊市段 %.2f 对 %.2f；非熊市段 %.2f 对 %.2f；全窗口 %.2f 对 %.2f。累计 %s（累计）对 SPY %s（累计），年化 %s 对 %s，最大回撤 %.1f%% 对 %.1f%%；交易 %d 次，换手 %.1f 倍/年，年化成本拖累约 %.0fbps。" % (
            sg["screen"]["sharpe"], sg["screen"]["spy_sharpe"], sg["holdout"]["sharpe"], sg["holdout"]["spy_sharpe"],
            sg["bear"]["sharpe"], sg["bear"]["spy_sharpe"], sg["non_bear"]["sharpe"], sg["non_bear"]["spy_sharpe"],
            sg["full"]["sharpe"], sg["full"]["spy_sharpe"], pct(cum["strategy_total"]), pct(cum["spy_total"]),
            pct(ann["strategy"]), pct(ann["spy"]), R["max_drawdown"]["strategy"] * 100, R["max_drawdown"]["spy"] * 100,
            trades, R["turnover_per_year"], R["cost_drag_bps_per_year"]),
        "0bps 毛版：t %.2f、alpha 年化 %s，留出段 alpha %s（t %.2f）。" % (g["t_gate"], pct(g["alpha_annual"]), pct(g["holdout_alpha_annual"]), g["holdout_t"]),
        meta["death"], "抢救：" + meta["rescue"],
        "代码：%s（%s、%s、results_%s.json、returns_%s.csv；共用 lib.py、etf_engine.py、xs_engine.py、common_run.py）。数据：Yahoo、Ken French 官网、HuggingFace 云端仍连不上，未算 FF5+Mom 回归。" % (DIR, meta["pre"], meta["script"], i, i)])
    return {"aliases": [], "baseline": "SPY buy-hold", "date_added": DAY, "updated_by": "claude", "date_updated": DAY,
            "kind": "strategy", "note_url": None, "priority": None, "id": i, "title": meta["title"], "claim": meta["claim"],
            "source": meta["source"], "source_name": meta["source_name"], "source_url": meta["source_url"],
            "status": "backlog" if meta.get("blocked") else "killed", "verdict": "blocked" if meta.get("blocked") else "fail",
            "tags": meta["tags"], "result": res, "notes": notes, "ready_to_trade": None, "trade_role": None, "key_flaw": None,
            "gate_version": "v2026-12-09", "family": meta["family"], "relatives": meta["relatives"], "trials": meta.get("versions", 2), "deployment": None}


if __name__ == "__main__":
    path = sys.argv[1]
    cat = json.load(open(path))
    have = {x["id"] for x in cat["ideas"]}
    new = [entry(i, m) for i, m in E.items() if i not in have]
    cat["ideas"].extend(new)
    cat["updated"] = DAY
    json.dump(cat, open(path, "w"), ensure_ascii=False, indent=1)
    open(path, "a").write("\n") if not open(path).read().endswith("\n") else None
    print("added", len(new), "total", len(cat["ideas"]))
