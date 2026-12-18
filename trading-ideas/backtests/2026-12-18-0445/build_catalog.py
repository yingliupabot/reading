"""2026-12-18（claude，0445 PT）把本轮 results_*.json 写成 catalog 条目（结构原样沿用 2026-12-17-0445/build_catalog.py）。
用法：python3 build_catalog.py ../../ideas/catalog.json   （只追加本轮 12 条，不动别的条目）"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
DAY = "2026-12-18"
DIR = "trading-ideas/backtests/2026-12-18-0445/"
HEAD = ("2026-12-18 新点子（claude 每日挖掘，无人值守；完整流程，规则跑前写进 PRE_REGISTER_*.md；现行门 v2026-12-09，"
        "gate.py evaluate(n_eff=450)，win 门槛 3.69；本轮 5 个新点子 12 个版本：0 win、0 暂定、0 候选，12 killed；"
        "muse 当天已用到 r675，本轮从 r676 起编号）。")
SP = "时点 S&P 500 成分（剔除 SPY）、Johnbrick123/sp500-data 日价（OHLCV + 复权收盘）；每月末等权建仓、持有期漂移；零成本多空（self_financing），空头借券 GC 0.5%/年；成本单边 5bps × 换手。"
SPL = "时点 S&P 500 成分、Johnbrick123/sp500-data 日价；每月末等权建仓、持有期漂移；只做多满仓（策略侧扣 RF）；成本单边 5bps × 换手。"
ADDSRC = dict(source="paper", source_name="Posselt & Kjær (2026), Anomaly-Driven Demand（SSRN 6342599）；Larry Swedroe 的 Alpha Architect 综述（2026-05-22）",
              source_url="https://alphaarchitect.com/factor-strategies/")
VOVSRC = dict(source="paper", source_name="Baltussen, van Bekkum & van der Grient (2018), Unknown Unknowns: Uncertainty About Risk and Stock Returns, JFQA 53(4)",
              source_url="https://personal.eur.nl/vanbekkum/2018JFQA_unknown_unknowns.pdf")
SKSRC = dict(source="paper", source_name="Boyer, Mitton & Vorkink (2010), Expected Idiosyncratic Skewness, Review of Financial Studies 23(1)（这里用已实现版）",
             source_url="https://doi.org/10.1093/rfs/hhp041")
NPSRC = dict(source="paper", source_name="Birru & Wang (2016), Nominal Price Illusion, Journal of Financial Economics 119(3)",
             source_url="https://doi.org/10.1016/j.jfineco.2016.01.027")
CSSRC = dict(source="paper", source_name="Corwin & Schultz (2012), A Simple Way to Estimate Bid-Ask Spreads from Daily High and Low Prices, Journal of Finance 67(2)",
             source_url="https://doi.org/10.1111/j.1540-6261.2012.01729.x")
XS = ["cross-sectional", "long-short", "monthly", "sp500"]
XL = ["cross-sectional", "long-only", "monthly", "sp500"]
E = {
 "r676-sp500-anomaly-driven-demand": dict(ADDSRC,
   title="异象驱动需求 ADD（Posselt & Kjær 2026）：S&P 500 自建 13 个特征的五分位腿净头寸月度变化最高 1/5 多、最低 1/5 空",
   claim="一只股票同时被很多异象策略纳入多头腿（或踢进空头腿）时会出现集中买（卖）压，ADD 高的股票随后跑赢；原文 209 个异象，多空 Sharpe 0.61，效应集中在月初几天。",
   tags=XS + ["anomaly-crowding"], family="anomaly-crowding-demand",
   relatives=["r641-sp500-factor-max", "r19-factor-momentum"], pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=3,
   rule=SP + "特征：原文用 Chen-Zimmermann 209 个异象，云端没有，改用 r641 同一套 13 个价格/成交量特征（MOM、STR、VOL60、BETA252、MAX、52 周高点、成交额、12-7 动量、60-13 反转、季节性、IVOL、偏度、Amihud）。每个特征分五分位，多头腿 +1、空头腿 −1，求和得净头寸 N；ADD = N_本月 − N_上月；ADD 最高 1/5 多、最低 1/5 空。全文没读到，按摘要实现；与原文最大差别是异象只有 13 个、只限大盘股。",
   death="死因：第一关，全窗口 t −0.95（离 2 差 2.95），alpha 年化 −1.71%、beta −0.05；留出段 alpha −3.06%/年、t −1.16，第二关也不过；10bps 下 t −2.18。毛版 t 0.53、alpha +0.98%/年，年换手 44 倍、成本拖累约 2.2%/年把它吃成负数。机制：13 个特征里多数在大盘股本身没溢价，进出这些腿制造的需求压力很小；ADD 实际上和短期反转、动量的翻转高度重叠，2009 年动量崩盘时亏 −24.6%。",
   rescue="预注册变体 r676b（只数新进入）t −0.33，killed；看了结果后按原文「效应集中在月初」的机制救一次 r676c（只持有每月前 6 个交易日）t −1.63，killed。13 个自建特征太少，这个家族在 S&P 500 上不再追加，等能拿到 OSAP 异象全集再说。"),
 "r676b-sp500-anomaly-driven-demand-entries": dict(ADDSRC,
   title="异象驱动需求 ADD 只数新进入版（r676 的预注册变体）：新进多头腿数 − 新进空头腿数",
   claim="同 r676；按摘要另一种读法，只数本月新进入的腿，不算退出。",
   tags=XS + ["anomaly-crowding"], family="anomaly-crowding-demand",
   relatives=["r676-sp500-anomaly-driven-demand"], pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=3,
   rule=SP + "同 r676 的 13 个特征；ADD = 本月在多头腿、上月不在的特征数 − 本月在空头腿、上月不在的特征数；最高 1/5 多、最低 1/5 空。",
   death="死因：第一关，全窗口 t −0.33，alpha 年化 −0.68%、beta −0.22；留出段 alpha −2.76%/年、t −0.82。毛版 t 0.84、alpha +1.73%/年，年换手 38 倍、成本拖累约 1.9%/年。2009 年 −33.3%、2025 年 −19.0%。",
   rescue="这是 r676 的预注册变体，不再救。"),
 "r676c-sp500-anomaly-driven-demand-first6d": dict(ADDSRC,
   title="异象驱动需求 ADD 月初 6 日版（r676 按机制的救援）：信号同 r676，只持有每月前 6 个交易日",
   claim="原文说 ADD 的需求压力集中在月初前六个交易日；只在这段持有，其余空仓。",
   tags=["cross-sectional", "long-short", "daily", "sp500", "anomaly-crowding"], family="anomaly-crowding-demand",
   relatives=["r676-sp500-anomaly-driven-demand", "r676b-sp500-anomaly-driven-demand-entries"], pre="PRE_REGISTER_rescue.md", script="backtest_batch1.py", versions=3, freq="D",
   rule=SP.replace("每月末等权建仓、持有期漂移", "每月末等权建仓、持有 6 个交易日后平仓、其余日子空仓") + "信号同 r676；建仓、平仓各记一次全额换手；借券费只在持仓日计提。看了 r676/r676b 结果后才加的救援，试验数 +1，如实记账。",
   death="死因：第一关，全窗口 t −1.63（离 2 差 3.63），alpha 年化 −1.75%；留出段 alpha −3.24%/年、t −1.57、Sharpe −0.69；10bps 下 t −3.81。毛版 t 0.67、alpha +0.80%/年，月初 6 天并没有比整月更强，换手反而升到 48 倍/年。",
   rescue="这是 r676 的第二次救援，不再救。"),
 "r677-sp500-range-vol-of-vol": dict(VOVSRC,
   title="波动率的波动 VoV（Baltussen et al. 2018 的已实现改编）：S&P 500 过去 21 日每日 ln(高/低) 的变异系数最低 1/5 多、最高 1/5 空",
   claim="波动率本身越不稳定（不确定性越大）的股票未来收益越低；原文用个股期权隐含波动率的变异系数。",
   tags=XS + ["volatility"], family="sp500-vol-of-vol",
   relatives=["r96-sp500-low-volatility-decile", "r172-idiovol3f"], pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=2,
   rule=SP + "没有期权数据，用日高低价区间当每日波动率代理：过去 21 个交易日 v = ln(高/低)，VoV = std(v)/mean(v)（有效日 ≥15）；最低 1/5 多、最高 1/5 空。",
   death="死因：第一关，全窗口 t −2.03（方向反了），alpha 年化 −2.97%、beta −0.04；留出段 alpha −1.04%/年、t −0.38；10bps 下 t −3.33。毛版 t −0.39，信号本身接近零，年换手 38 倍、成本拖累约 1.9%/年把它压到显著为负。机制：21 天的区间波动率噪声太大，变异系数基本是噪声；高低价区间不能替代期权隐含波动率里的「对风险的不确定」。",
   rescue="预注册变体 r677b（63 日窗口）t −1.28，killed；毛版两版方向都是负的，反号就是事后挑方向，不救。"),
 "r677b-sp500-range-vol-of-vol-63d": dict(VOVSRC,
   title="波动率的波动 VoV 63 日版（r677 的预注册变体）",
   claim="同 r677，窗口拉长到 63 个交易日降噪、降换手。",
   tags=XS + ["volatility"], family="sp500-vol-of-vol",
   relatives=["r677-sp500-range-vol-of-vol"], pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=2,
   rule=SP + "同 r677，窗口 63 个交易日（有效日 ≥45）。",
   death="死因：第一关，全窗口 t −1.28，alpha 年化 −2.12%；留出段 alpha +3.23%/年、t 1.07、Sharpe 0.55（第二关单独看能过）；10bps 下 t −1.91。毛版 t −0.35。熊市段 Sharpe −1.94（SPY −0.64），2009 年 −20.4%：低 VoV 多头在反弹里落后。",
   rescue="这是 r677 的预注册变体，不再救。"),
 "r678-sp500-idiosyncratic-skewness": dict(SKSRC,
   title="已实现特质偏度：S&P 500 过去 252 日市场模型残差偏度最低 1/5 多、最高 1/5 空，月调",
   claim="特质偏度高的「彩票股」被追捧、未来收益低。",
   tags=XS + ["lottery", "higher-moment"], family="sp500-xs-lottery",
   relatives=["r12-max-lottery", "r582-sp500-realized-skewness-weekly", "r643-sp500-coskewness"], pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=2,
   rule=SP + "过去 252 个交易日日收益对 SPY 日收益回归，残差偏度（有效日 ≥200）；最低 1/5 多、最高 1/5 空。和 r582（21 日总偏度、周调）不同：长窗口、去掉市场成分、月调。",
   death="死因：第一关，全窗口 t −0.68，alpha 年化 −0.88%、beta −0.02；留出段 alpha −1.27%/年、t −0.58。毛版 t 0.02，完全没有信号。机制：S&P 500 里真正的彩票股很少，一年期特质偏度主要被个别跳空事件（并购、财报）驱动，不代表投资者偏好。",
   rescue="预注册变体 r678b（只做多低偏度）t −0.69，killed；毛版为零，不救。"),
 "r678b-sp500-idiosyncratic-skewness-long": dict(SKSRC,
   title="已实现特质偏度只做多版（r678 的预注册变体）：残差偏度最低 1/5 等权满仓",
   claim="同 r678，只留多头腿。",
   tags=XL + ["lottery", "higher-moment"], family="sp500-xs-lottery",
   relatives=["r678-sp500-idiosyncratic-skewness"], pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py", versions=2,
   rule=SPL + "信号同 r678，只做多最低 1/5。",
   death="死因：第一关，全窗口 t −0.69，alpha 年化 −1.07%、beta 1.10；留出段 alpha −1.65%/年、t −0.50。就是一个略高 beta 的等权组合，2008 年 −38.4%。",
   rescue="这是 r678 的预注册变体，不再救。"),
 "r679-sp500-nominal-price": dict(NPSRC,
   title="名义股价幻觉（Birru & Wang 2016）：S&P 500 月末未复权股价最高 1/5 多、最低 1/5 空，月调",
   claim="投资者高估低价股的上涨空间（偏度），低价股被高估、之后跑输，高价股跑赢。",
   tags=XS + ["behavioral"], family="sp500-nominal-price",
   relatives=["r22-stock-split", "r16-split-lookback"], pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py", versions=3,
   rule=SP + "月末未复权收盘价（close 列）；最高 1/5 多、最低 1/5 空。原文全美股、控制规模；这里只限大盘股、等权。",
   death="死因：第一关，全窗口 t −2.11（方向和原文相反），alpha 年化 −5.74%、beta −0.33；留出段 alpha −10.38%/年、t −2.12。毛版 t −1.86。2009 年 −50.0%，最大回撤 −87.3%。机制：在 S&P 500 里低价股多是跌过的、高 beta 的公司，反弹时涨得最多；名义价格幻觉在机构主导的大盘股里看不到。",
   rescue="预注册变体 r679b（只做多高价）t −3.76，killed；看了结果后按反方向的独立文献（低价效应）加 r679c（只做多低价）t 0.31，killed：反向的超额基本来自 1.31 的 beta，不是 alpha。不再追加。"),
 "r679b-sp500-nominal-price-long": dict(NPSRC,
   title="名义股价只做多高价版（r679 的预注册变体）：未复权股价最高 1/5 等权满仓",
   claim="同 r679，只留高价多头腿。",
   tags=XL + ["behavioral"], family="sp500-nominal-price",
   relatives=["r679-sp500-nominal-price"], pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py", versions=3,
   rule=SPL + "月末未复权收盘价最高 1/5 等权做多。",
   death="死因：第一关，全窗口 t −3.76（显著为负），alpha 年化 −4.15%、beta 0.98；留出段 alpha −6.56%/年、t −2.43。高价股等权组合稳定跑输 SPY：2013 年后的大市值龙头不全在高价组，高价组里多是成熟、低增长公司。",
   rescue="这是 r679 的预注册变体，不再救。"),
 "r679c-sp500-low-nominal-price-long": dict(
   source="paper", source_name="Blume & Husic (1973), Price, Beta, and Exchange Listing, Journal of Finance 28(2)；Bhardwaj & Brooks (1992), The January Anomaly: Effects of Low Share Price, Transaction Costs, and Bid-Ask Bias, Journal of Finance 47(2)",
   source_url="https://doi.org/10.1111/j.1540-6261.1992.tb04400.x",
   title="低价效应只做多（r679 反号救援，事后选择）：S&P 500 月末未复权股价最低 1/5 等权满仓",
   claim="低价股收益更高（低价效应，与 Birru & Wang 的方向相反）。",
   tags=XL + ["behavioral"], family="sp500-nominal-price",
   relatives=["r679-sp500-nominal-price", "r679b-sp500-nominal-price-long"], pre="PRE_REGISTER_rescue.md", script="backtest_batch2.py / run_r679c.py", versions=3,
   rule=SPL + "月末未复权收盘价最低 1/5 等权做多。看了 r679/r679b 结果（方向和原文相反）后才加的反号版，反方向有独立文献（低价效应），但仍算事后选择，试验数 +1，如实记账。另跑了全成分等权诊断（不算试验）：t −0.75、alpha −0.96%/年。",
   death="死因：第一关，全窗口 t 0.31（离 2 差 1.69），alpha 年化 +0.83%、beta 1.31；留出段 alpha +3.19%/年、t 0.62。年化 +13.25% 对 SPY +10.62%，但超出部分基本是 1.31 的 beta 带来的：2008 年 −42.7%、2009 年 +101.2%。扣掉 beta 后没有 alpha。",
   rescue="这是 r679 的第二次救援，不再救。"),
 "r680-sp500-corwin-schultz-spread": dict(CSSRC,
   title="高低价估计价差（Corwin & Schultz 2012）：S&P 500 过去 21 日平均价差最高 1/5 多、最低 1/5 空，月调",
   claim="流动性差（价差大）的股票要求更高收益（流动性溢价）。",
   tags=XS + ["liquidity"], family="sp500-liquidity",
   relatives=["r12-amihud-illiq", "r159-zerotrade6m"], pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py", versions=2,
   rule=SP + "用未复权日高低价按 Corwin-Schultz 公式逐对相邻两日算价差（负值置 0，拆股那一对剔除），过去 21 个交易日取平均（有效对 ≥15）；最高 1/5 多、最低 1/5 空。",
   death="死因：第一关，全窗口 t −3.32（方向反了），alpha 年化 −7.99%、beta 0.62；留出段 alpha −2.74%/年、t −0.67；10bps 下 t −3.91。毛版 t −2.53。机制：大盘股的买卖价差很小，高低价估计出来的「价差」主要反映日内波动；排序变成高波动多、低波动空，被低波动异象反向打穿，2008 年 −31.2%、2011 年 −15.5%。",
   rescue="预注册变体 r680b（63 日）t −2.92，killed；反号就是低波动因子（r96 等已测），不救。"),
 "r680b-sp500-corwin-schultz-spread-63d": dict(CSSRC,
   title="高低价估计价差 63 日版（r680 的预注册变体）",
   claim="同 r680，窗口 63 个交易日。",
   tags=XS + ["liquidity"], family="sp500-liquidity",
   relatives=["r680-sp500-corwin-schultz-spread"], pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py", versions=2,
   rule=SP + "同 r680，窗口 63 个交易日（有效对 ≥45）。",
   death="死因：第一关，全窗口 t −2.92，alpha 年化 −8.14%、beta 0.75；留出段 alpha −4.19%/年、t −0.80。毛版 t −2.50。",
   rescue="这是 r680 的预注册变体，不再救。"),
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
