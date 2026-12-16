"""2026-12-16（claude，0445 PT）把本轮 results_*.json 写成 catalog 条目（result 字段格式照 r507 / muse 条目）。
用法：python3 build_catalog.py ../../ideas/catalog.json   （只追加本轮 7 条，不动别的条目）"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
DAY = "2026-12-16"
DIR = "trading-ideas/backtests/2026-12-16-0445/"
HEAD = ("2026-12-16 新点子（claude 每日挖掘，无人值守；完整流程，规则跑前写进 PRE_REGISTER；现行门 v2026-12-09，"
        "gate.py evaluate(n_eff=450)，win 门槛 3.69；本轮 4 个新点子 7 个版本：0 win、0 暂定、0 候选，6 killed、1 blocked；"
        "muse 当天已用到 r617，本轮从 r618 起编号）。")

E = {
 "r618-lazy-man-country-momentum": dict(
   title="懒人国家动量（Estrada 2025）：SPY + 7 个发达国家 ETF 按 6 个月收益取前 4 等权，6/12 月末半年调仓",
   claim="发达国家指数过去 6 个月的赢家下半年继续跑赢，半年调一次就够（原文 1970–2024 年化 13.1% 对 MSCI World 10.3%，作者自称风险调整后差异不显著）。",
   source="paper", source_name="Javier Estrada (2025), The Lazy Man's Momentum Strategy, IESE 工作论文（SSRN 5644131；Quantpedia #1219）",
   source_url="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5644131",
   tags=["country-etf", "momentum", "long-only", "semiannual"], family="country-momentum",
   relatives=["r24-country-momentum", "r24-country-value-momentum", "r223-country-52wh-momentum", "r527-country-tsmom", "r535-country-residual-momentum-ls", "r536-country-frog-in-pan-ls", "r538-country-volmanaged-momentum-ls"],
   blocked=True, pre="PRE_REGISTER_r618.md", script="backtest_r618.py",
   rule="Universe：SPY、EWA、EWC、EWG、EWH、EWJ、EWS、EWU（面板里 2006 年前上市的发达市场国家 ETF + 美国；原文还有十几个小发达国家，面板没有，不补）。规则：每年 6 月、12 月最后一个交易日按过去 126 个交易日复权收益取前 4 名等权买入，半年内漂移不再平衡；只做多、满仓。",
   death="交易次数（ETF 新进入次数）82 < 100，按规则判 blocked；以下数字是探索性的。探索性结论：全窗口 t −2.26（alpha 年化 −4.39%、beta 1.01），就算交易数够也是负 alpha。机制：8 只里取 4 只，和 SPY 相关 0.88，等于一篮子发达市场，2007 年后整体跑输美国；半年动量选出的赢家下半年没有继续跑赢（见 r618b）。",
   rescue="按预注册照跑 r618b（赢家减输家），t −1.25，killed；国家动量家族在本面板 8 只 ETF 上不再追加。"),
 "r618b-lazy-man-country-momentum-wml": dict(
   title="懒人国家动量赢家减输家版（r618 的预注册救援）：前 4 多、后 4 空，半年调仓",
   claim="同 r618，去掉国家整体 beta，只看赢家对输家的价差。",
   source="paper", source_name="Javier Estrada (2025), The Lazy Man's Momentum Strategy, IESE 工作论文（SSRN 5644131）",
   source_url="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5644131",
   tags=["country-etf", "momentum", "long-short", "semiannual"], family="country-momentum",
   relatives=["r618-lazy-man-country-momentum", "r24-country-momentum", "r535-country-residual-momentum-ls"],
   pre="PRE_REGISTER_r618.md", script="backtest_r618.py",
   rule="同 r618 的 8 只 ETF 与调仓日；前 4 名各 +1/4、后 4 名各 −1/4，零成本多空，空头借券 GC 0.5%/年。",
   death="死因：第一关，全窗口 t −1.25（离 2 差 3.25），alpha 年化 −1.76%、beta 0.04；留出段 alpha −1.26%/年。机制：半年动量在 8 个发达市场之间没有延续性，赢家减输家 20 年年化 −1.7%。",
   rescue="这是 r618 的救援，不再救。"),
 "r619-sp500-stock-time-series-momentum": dict(
   title="个股时序动量（Lim, Wang & Yao 2018）：S&P 500 每只股票按自己过去 12 个月收益符号做多或做空，仓位 40%/事前波动",
   claim="单只股票自己过去一年涨了就继续涨、跌了就继续跌；原文 1927–2017 美股 TSMOM alpha 显著。",
   source="paper", source_name="Lim, Wang & Yao (2018), Time-series momentum in nearly 100 years of stock returns, JFE 129(2)",
   source_url="https://doi.org/10.1016/j.jfineco.2018.05.009",
   tags=["time-series-momentum", "single-stock", "long-short", "monthly", "sp500"], family="stock-tsmom",
   relatives=["r18-commodity-tsmom", "r527-country-tsmom", "r528-sector-tsmom", "r329-aqr-tsmom", "r98-sp500-intermediate-momentum", "r584-sp500-consistent-momentum"],
   pre="PRE_REGISTER_r619.md", script="backtest_r619.py",
   rule="Universe：时点 S&P 500 成分（剔除 SPY），过去 252 日价格缺失 ≤10 天。规则：每月末 w_i = sign(过去 252 日收益) × 0.40/σ_i / N，σ 为日收益平方 EWMA（质心 60 日）年化，不设单只上限，持有一个月漂移。收益口径 Σ w(r − RF)（多头扣 RF 融资、空头回款不计息），self_financing；空头借券 GC 0.5%/年。平均每期 500 只，平均总敞口 1.51、净敞口 0.69（区间 −0.63 到 1.97）。",
   death="死因：第一关，全窗口 t 1.07（离 2 差 0.93），alpha 年化 +3.23%、beta 0.13；留出段 alpha −0.93%/年（t −0.30）、Sharpe 0.13，第二关也不过。机制：净敞口跟着大盘方向走，V 形反弹（2009 −14%、2020 −16%）和来回市（2022 −12%、2023 −10%）都吃亏；2013 +55% 撑起了全窗口 alpha。大盘股里个股时序动量和截面动量一样弱。",
   rescue="r619b（预注册：不做波动缩放，1/N 符号仓位）t 0.77，killed；家族 stock-tsmom 在 S&P 500 上不再追加。"),
 "r619b-sp500-stock-tsmom-unscaled": dict(
   title="个股时序动量不缩放版（r619 的预注册救援）：仓位 = sign(12 个月收益)/N",
   claim="同 r619，去掉波动缩放，假设低波动股被加杠杆放大了噪声。",
   source="paper", source_name="Lim, Wang & Yao (2018), JFE 129(2)", source_url="https://doi.org/10.1016/j.jfineco.2018.05.009",
   tags=["time-series-momentum", "single-stock", "long-short", "monthly", "sp500"], family="stock-tsmom",
   relatives=["r619-sp500-stock-time-series-momentum"], pre="PRE_REGISTER_r619.md", script="backtest_r619.py",
   rule="同 r619，权重改为 sign(r12)/N。",
   death="死因：第一关，全窗口 t 0.77（离 2 差 1.23），alpha 年化 +2.07%、beta −0.12；留出段 alpha −0.46%/年。机制：去掉缩放后 2009 年亏 28.6%，问题不在缩放而在动量崩溃。",
   rescue="这是 r619 的救援，不再救。"),
 "r620-spy-anchor-52wh-allhigh-timing": dict(
   title="锚定择时 SPY（Li & Yu 2012）：离 52 周高点近（正）、离历史最高点近（负）的扩展窗口预测回归，均值方差仓位 0–1.5 倍",
   claim="指数接近 52 周高点时投资者反应不足、随后上涨；接近历史最高点时反应过度、随后偏弱。",
   source="paper", source_name="Li & Yu (2012), Psychological anchors, underreaction, overreaction, and asset prices, JFE 104(2)",
   source_url="https://doi.org/10.1016/j.jfineco.2011.04.001",
   tags=["market-timing", "spy", "anchoring", "monthly", "predictive-regression"], family="spy-anchor-timing",
   relatives=["r9-spy-52wh", "r9-spy-52wh-90", "r189-spy-industry-lead-timing"],
   pre="PRE_REGISTER_r620.md", script="backtest_r620.py",
   rule="SPY：月末 X52 = 收盘/252 日最高、Xmax = 收盘/1995 年起最高（不含分红的价格）；下月超额收益对 [1, X52, Xmax] 扩展窗口 OLS（1996 起，至少 120 个月）；仓位 = clip(预测/(3×60 月方差), 0, 1.5)，其余 RF 计息、超过 1 的部分按 RF 融资。交易数 = 仓位有变动的调仓次数。",
   death="死因：第一关，全窗口 t −0.15，alpha 年化 −0.26%、beta 0.74；留出段 alpha −0.41%/年。系数符号全程与原文一致（X52 正、Xmax 负），平均仓位 0.91、41% 的月份加杠杆、只有 5% 的月份空仓；回撤 −26.6% 对 SPY −50.8%，但只是降了 beta，没有 alpha。",
   rescue="毛版 t −0.12 ≤ 0，按预注册不救。", versions=1),
 "r621-sp500-momentum-gap-timed": dict(
   title="动量缺口择时（Huang 2022）：S&P 500 12-1 动量十分位多空，只在形成期收益 75−25 分位差低于历史 80 分位时持有",
   claim="形成期赢家输家拉得太开（动量缺口大）时随后动量收益接近 0，缺口小时动量最强；原文风险调整后 2.18%/月对 0.04%/月。",
   source="paper", source_name="Shiyang Huang (2022), The Momentum Gap and Return Predictability, RFS 35(7)；Alpha Architect 2022-10 综述",
   source_url="https://alphaarchitect.com/2022/10/momentum-gap/",
   tags=["momentum", "momentum-timing", "cross-sectional", "long-short", "monthly", "sp500"], family="sp500-momentum-timing",
   relatives=["r98-sp500-intermediate-momentum", "r123-sp500-pretom-momentum-window", "r351-sp500-quarter-end-month-momentum", "r25-dynamic-momentum", "r584-sp500-consistent-momentum", "r619-sp500-stock-time-series-momentum"],
   pre="PRE_REGISTER_r621.md", script="backtest_r621.py",
   rule="时点 S&P 500 成分；形成期收益 = t−12 到 t−2 月末；MG = 当月截面 75 分位 − 25 分位，阈值 = 1970 年起扩展窗口 80 分位；MG 低于阈值时下月持等权十分位多空（最高 1/10 多、最低 1/10 空），否则空仓；离场两腿各计换手 1；零成本多空，借券 GC 0.5%/年。窗口内 88% 的月份持仓、6 次转空仓。",
   death="死因：第一关，全窗口 t 0.65（离 2 差 1.35），alpha 年化 +3.25%、beta −0.53；留出段 alpha −1.19%/年。机制：开关没躲开 2009 年的动量崩溃（当年 −69.7%，缺口在崩溃前并不大），全窗口最大回撤 −81.8%。同口径不择时底座（诊断，不算试验）t 0.50，开关只加了 0.15。",
   rescue="r621b（预注册：MGidr 90−10 分位）t 0.72，killed；S&P 500 动量底座本身没有 alpha，择时开关救不回来，这个家族不再追加。"),
 "r621b-sp500-momentum-gap-idr-timed": dict(
   title="动量缺口择时 MGidr 版（r621 的预注册救援）：用形成期收益 90−10 分位差做开关",
   claim="同 r621，换成原文的 90−10 分位变体。",
   source="paper", source_name="Shiyang Huang (2022), RFS 35(7)", source_url="https://alphaarchitect.com/2022/10/momentum-gap/",
   tags=["momentum", "momentum-timing", "cross-sectional", "long-short", "monthly", "sp500"], family="sp500-momentum-timing",
   relatives=["r621-sp500-momentum-gap-timed"], pre="PRE_REGISTER_r621.md", script="backtest_r621.py",
   rule="同 r621，MG 换成 90 分位 − 10 分位。窗口内 89% 的月份持仓、4 次转空仓。",
   death="死因：第一关，全窗口 t 0.72（离 2 差 1.28），alpha 年化 +3.58%、beta −0.52；留出段 alpha −0.12%/年、t 低于 1。2009 年同样没躲开，最大回撤 −81.4%。",
   rescue="这是 r621 的救援，不再救。"),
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
        "家族 %s；亲戚 %s。本点子共试 %d 个版本（主版本 + 至多 1 次预注册救援）。" % (meta["family"], json.dumps(meta["relatives"], ensure_ascii=False), meta.get("versions", 2)),
        meta["rule"],
        "窗口 2006-12→2026-11（月度评估，240 个月，70/30，留出段从 2020-12 起）。门：全窗口 alpha 年化 %s、beta %.2f、相关 %.2f，t_ols %.2f、t_nw %.2f，取 t=%.2f；留出段 alpha 年化 %s（t=%.2f）、Sharpe %.2f；10bps 下 t %.2f（tier %s）。" % (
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
        "代码：%s（%s、%s、results_%s.json、returns_%s.csv；共用 lib.py、etf_engine.py、xs_engine.py、common_run.py）。" % (DIR, meta["pre"], meta["script"], i, i)])
    return {"aliases": [], "baseline": "SPY buy-hold", "date_added": DAY, "updated_by": "claude", "date_updated": DAY,
            "kind": "strategy", "note_url": None, "priority": None, "id": i, "title": meta["title"], "claim": meta["claim"],
            "source": meta["source"], "source_name": meta["source_name"], "source_url": meta["source_url"],
            "status": "backlog" if meta.get("blocked") else "killed", "verdict": "blocked" if meta.get("blocked") else "fail",
            "tags": meta["tags"], "result": res, "notes": notes, "ready_to_trade": None, "trade_role": None, "key_flaw": None,
            "gate_version": "v2026-12-09", "family": meta["family"], "relatives": meta["relatives"], "trials": 1, "deployment": None}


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
