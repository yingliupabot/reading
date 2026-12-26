"""2026-12-26（claude，0445 PT）把本轮结果写进 catalog：库里 9 条从「能测」变成有成绩，r211 改「缺东西」，新增 3 条。用法：python3 build_catalog.py ../../ideas/catalog.json 起始编号"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); DAY = "2026-12-26"; DIR = "trading-ideas/backtests/2026-12-26-0445/"
J = lambda r: json.load(open(os.path.join(HERE, "results_%s.json" % r))); path, base = sys.argv[1], int(sys.argv[2])
cat = json.load(open(path)); ix = {x["id"]: x for x in cat["ideas"]}; pc = lambda v, d=2: round(100 * v, d)
B4 = "QQQ / SPY / 拿着不动 / 拿得最多的那个（四个对照取最小）"; GV = "v2026-12-25"
READY = {"初筛及格": "🟡 初筛及格；等 OMS 正式回测，不要直接拿去交易", "初筛不及格": "🔴 不建议：初筛不及格"}


def result(x):
    t = x["tier"]; r = t["report_only"]
    return {"sample": "->".join(t["window"]), "trades": t["trades"], "sharpe": round(x["sharpe_rf0"], 3), "baseline_sharpe": round(x["sharpe_rf0_spy"], 3),
            "strategy": "%+.2f%%" % pc(x["cum_strategy"]), "baseline": "%+.2f%%" % pc(x["cum_qqq"]), "excess_pp": pc(x["cum_strategy"] - x["cum_qqq"]),
            "alpha_t": t["t"], "alpha_t_by": t["t_by"], "t_late": t["t_late"], "post_t": t["post_t"], "post_alpha_ann_pct": None if t["post_alpha_ann"] is None else pc(t["post_alpha_ann"]),
            "cagr_ann_pct": pc(r["cagr"]), "cagr_qqq_ann_pct": pc(r["cagr_qqq"]), "max_dd": "%.2f%%" % pc(r["max_drawdown"]), "max_dd_pct": pc(r["max_drawdown"]),
            "bear_sharpe": round(x["bear_sharpe"], 3), "bear_sharpe_spy": round(x["bear_sharpe_spy"], 3), "win3y_vs_qqq": r["win3y_vs_qqq"], "sharpe_excess": r["sharpe_excess"],
            "sharpe_excess_qqq": r["sharpe_excess_qqq"], "gate_tier": t["grade"], "label": t["use"], "cost_bps": t["cost_bps"], "rf_source": x["rf_source"]}


def line(x):
    t = x["tier"]; r = t["report_only"]
    if "instruments" in x:
        how, cost = "site_tier，次日收盘成交", "单边成本每个合约 max(5, 真实收费) 个基点，换月另扣；只按真实收费 t %.2f，不扣成本 %.2f，2016 年以后 %.2f" % (x["t_real_cost_only"], x["t_gross"], x["t_since_2016"])
    else:
        how = "site_tier，下一根 bar 成交，再晚一根另算，取差的" if t["hold_days"] < 1 else "judge，次日开盘、次日收盘各成交一次，取差的"
        cost = "单边成本%s %.2f 个基点，%s那份 t %.2f，不扣成本 %.2f" % ("平均" if t["short_line"] and "universe" in x else "", t["cost_bps"], "晚一根" if t["hold_days"] < 1 else "次日收盘成交", t["t_late"], x["t_gross_qqq_spy"])
    return ("【%s】%s claude 按分层门 %s 判（%s）：%s。四个对照的 t %s。%s。窗口 %s → %s，%d 笔，平均拿 %.1f 天。累计 %+.1f%% 对 QQQ %+.1f%%、SPY %+.1f%%，年化 %.2f%% 对 QQQ %.2f%%，"
            "最大回撤 %.1f%%，超额夏普 %.2f 对 QQQ %.2f；熊市段夏普 %.2f 对 SPY %.2f。" % (t["grade"], DAY, GV, how, t["why"], "、".join("%s %.2f" % kv for kv in t["t_by"].items()), cost, *t["window"], t["trades"],
             t["hold_days"], pc(x["cum_strategy"]), pc(x["cum_qqq"]), pc(x["cum_spy"]), pc(r["cagr"]), pc(r["cagr_qqq"]), pc(r["max_drawdown"]), r["sharpe_excess"], r["sharpe_excess_qqq"], x["bear_sharpe"], x["bear_sharpe_spy"]))


SP = "股票池是当时的标普 500 成分股（Johnbrick123/sp500-data，含退市的）。"
FD = "数据：robcarver17/pysystemtrade 公开仓库的期货日线，停在 2024-03-28。"
OLD = {   # id: (字段, 死因或说明, 预注册, 脚本)
 "r937-mlm-index-futures-trend": (dict(market="期货", frequency="月频", asset="美国期货 19 种", strategy_type="动量/趋势", trials=1, source_url="https://www.sec.gov/Archives/edgar/data/1075058/0000902561-03-000223.txt",
   published_source="指数 1988 年创立；这一版去掉了 6 个外汇期货，发表日算今天", relatives=["r912-sp-dti-futures-trend", "r433-carver-ewmac-basket", "r947-carver-trend-carry-us-futures"]),
   "规则：25 个期货等权，月末前一天收盘在 12 个月均线上面就做多，否则做空，拿一个月（Mount Lucas 2003 年 SEC 文件；标题写的 200 日线不准）。6 个外汇期货不在范围里，去掉，剩 19 个，算自己改的，要到 3。死因：2016 年以后几乎不赚，t 0.19；25 个的原版对 QQQ、SPY 是 1.79、1.78，也不到 2。不抢救：趋势信号这几年在商品上就是弱。" + FD, "PRE_REGISTER_batch1.md", "backtest_batch1.py"),
 "r936-sphd-two-stage-dividend-lowvol": (dict(market="美股", frequency="月频", asset="S&P 500截面", strategy_type="静态配置", trials=1, source_url="https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp500-low-volatility-high-dividend-index.pdf"),
   SP + "规则照方法文件：股息率最高 75 只（每行业最多 10 只）里取波动最低 50 只，股息率加权，每只最多 3%、每行业最多 25%，半年调一次。死因：对 QQQ、SPY、成分股等权都没有超额；最大回撤 −55%，和 SPY 一样深，2020 年还亏了 2.6%。发表后 t 0.19。行业用公开仓库的历史写法，没收录的 199 只按和行业 ETF 的相关猜。不抢救。", "PRE_REGISTER_batch1.md", "backtest_batch1.py"),
 "r930-qc-momentum-rotation-v2": (dict(market="美股", frequency="月频", asset="S&P 500截面", strategy_type="动量/趋势", trials=1),
   SP + "规则照分享页代码：成交额前 100、在 100 日均线上面的，按 90 日和 20 日涨幅平均除以波动，取前 15 只等权，月调。死因：作者只从 2020 年开始测，拉到 2006 年就输给 QQQ，最大回撤 −58.5%。不抢救。", "PRE_REGISTER_batch2.md", "backtest_batch2.py"),
 "r929-robot-lowbeta-volume-shock": (dict(market="美股", frequency="日频", asset="S&P 500截面", strategy_type="事件驱动", trials=1),
   SP + "规则：9 只行业 ETF 放量 3 个标准差以上且收跌，买该行业 beta 最低的五分之一，拿 40 天，每个行业占 1/9。原文没写跌幅门槛、怎么分钱，按这里定。死因：买进去以后没有比大盘涨得多，平均只有 28% 的钱在场，2008 年照样亏 14.9%。发表后 t 0.67，也不到 1。不抢救。", "PRE_REGISTER_batch2.md", "backtest_batch2.py"),
 "r872-chan-xs-reversal-50": (dict(market="美股", strategy_type="均值回归", trials=1, published_source="Chan《Algorithmic Trading》2013 年 5 月出版", family="xs-short-term-reversal"),
   SP + "死因：成本。不扣成本 t 只有 2.12，一年换手约 860 倍；个股价差照规矩按 20 个基点算，本金亏光。价差只算 1 美分，t 也只有 @1c@。不抢救。", "PRE_REGISTER_batch2.md", "backtest_batch2.py"),
 "r840-pretom-dispensability-ls": (dict(market="美股", frequency="月频", strategy_type="日历效应", trials=1, published_source="SSRN 6909918，2026-06-10", family="month-end-flow"),
   SP + "规则：月末按离 52 周高点的远近分十档，下个月倒数第 9 到第 4 个交易日多最近的、空最远的，等权（原文市值加权，本机没有历史股本）。死因：不扣成本 t 就只有 0.54，标普 500 大盘股里这个规律很弱；2009 年反弹时空头腿大亏，最大回撤 −63.2%。不抢救：毛的就没有。", "PRE_REGISTER_batch2.md", "backtest_batch2.py"),
 "r692-semivariance-asymmetry-xs": (dict(market="美股", trials=1, published_source="JFQA 55(3)，2020 年 5 月；更早的工作论文没查到准日子"),
   SP + "死因：不扣成本就是负的（−1.13），日线版的方向在大盘股里是反的。不抢救：反过来做是看了结果才改，不算数。", "PRE_REGISTER_batch2.md", "backtest_batch2.py"),
 "r93-unicorn-edge-drift-regime": (dict(market="美股", trials=1, published_source="arXiv 2511.12490 第一版，2025-11-16"),
   SP + "真实报价算 1/价格。没做原文的波动率缩放和止损开关（前者不改变 t，后者只会停手）。死因：换成当时的名单，论文里 13 的夏普就没了，%s。不抢救。", "PRE_REGISTER_batch2.md", "backtest_batch2.py"),
}
def put(e, x, more, pre, script, rid):
    t = x["tier"]; g = t["grade"]; ok = g != "初筛不及格"
    e.update(status="candidate" if ok else "killed", verdict="candidate" if ok else "fail", baseline=B4, result=result(x), tier=t, gate_version=GV, published=t["published"], ready_to_trade=READY[g],
             kill_reason=None if ok else t["why"], trade_role=t["use"] if ok else None, updated_by="claude", date_updated=DAY, checked_by="claude" if ok else None, checked_on=DAY if ok else None)
    e.pop("wait", None); old = e.get("notes") or ""
    e["notes"] = line(x) + more + "代码 " + DIR + "（%s、%s、results_%s.json）。" % (pre, script, rid) + ("\n" + old if old else "")


for rid, (f, more, pre, script) in OLD.items():
    e = ix[rid]; assert (e.get("wait") or {}).get("group") == "能测" and not e.get("tier"), rid
    x = J(rid); assert x["tier"]["grade"] == "初筛不及格", rid
    if "%s" in more:
        more = more.replace("%s", "不扣成本 t %.2f" % x["t_gross_qqq_spy"])
    more = more.replace("@1c@", "%.2f" % x.get("t_one_cent_spread_qqq_spy", 0))
    e.update(f); put(e, x, more, pre, script, rid)
# 今天交的
rid = "r122-nas100-5min-trend"; e = ix[rid]; x = J(rid); c = json.load(open(os.path.join(HERE, "recheck_r122.json"))); d = json.load(open(os.path.join(HERE, "diag_r122.json"))); assert c["match"] and x["tier"]["grade"] == "初筛及格"
e.update(market="美国ETF", asset="QQQ", trials=1, published_source="GitHub 仓库 README 写 2026 年 12 月，本站 2026-12-09 收录时记的是 2026-12-07", relatives=["r91-tqqq-5min-orb", "r13-noise-area-nq", "r914b-qqq-noise-area-vwap-voltarget", "r94-concretum-fast-alpha-overlay"])
put(e, x, "独立复核（recheck_r122.py，另写、不引用原脚本）：全段 t %.2f、晚一根 %.2f，对得上。用 QQQ 盘中 5 分钟线代替纳指 100 差价合约，没有夜盘，照 r13 的先例不算自己改；每单风险 1%%、最多 4 倍是本站定的。**很怕成本**：单边 0.6、0.85、1.42 个基点，t 是 %.2f、%.2f、%.2f；两倍成本 %.2f。赚钱集中：去掉最好的 20 天，对 QQQ 的 t 只剩 %.2f。"
    "大跌时亏：SPY 比高点低 20%% 以上的 %d 天合计 %.1f%%。对 QQQ 分段：2016-12 到 2019 年 1.89，2020 到 2023 年（作者挑参数用的）0.80，2024 到 2025 年 0.84，2026 年 1.54。和 r914b 日收益相关 0.59，不算同一家族；r914b 和 r13 在 OMS 从 2007 年测没过，这条多半也难。运气线（约 450 个家族）3.69，没到。交接卡：trading-ideas/backtests/handoff/r122-nas100-5min-trend/HANDOFF.md。"
    % (c["t"], c["t_late"], d["t_by_cost_bps"]["0.6"], d["t_by_cost_bps"]["0.85"], c["t_cost_plus_1bp"], c["t_2x"], c["t_without_best_20_days"], d["bear_days"], d["bear_cum_pct"]), "PRE_REGISTER_batch2.md", "backtest_batch2.py", rid)
e["handed_on"] = DAY; e["handoff"] = {"status": "ready", "checklist": "trading-ideas/backtests/handoff/%s/HANDOFF.md" % rid, "reason": "第 1 到 8 项核对过，等 lyra 的 OMS 来取"}
e = ix["r211-commodity-factor-momentum"]; assert e["wait"]["group"] == "能测"
e["wait"] = {"group": "缺东西", "why": "缺数据：原文 9 个因子里，流动性要成交量、对冲压力要 CFTC 持仓、持仓量要未平仓合约，公开的期货日线里都没有"}
e.update(asset="商品期货", updated_by="claude", date_updated=DAY)
e["notes"] = "2026-12-26 claude：读了论文规则才发现缺数据，没回测，「能测」改成「缺东西」。9 个因子：基差、basis-momentum、偏度、美元 beta、通胀 beta、流动性、对冲压力、持仓量、大盘；只用做得出来的几个拼，就不是原文了。\n" + e["notes"]
NEW = [
 ("gqresearch-commodity-skew-carry", "r961-gqresearch-commodity-skew-carry", dict(market="期货", frequency="月频", source="blog", asset="美国商品期货 22 种", title="商品偏度 + carry 合成分数（GQResearch 2026）：前 4 多、后 4 空", tags=["commodity", "futures", "skewness", "carry"],
   strategy_type="截面因子", family="commodity-skewness", trials=1, source_name="GQResearch (2026), Selling Lottery Tickets in Commodity Futures", source_url="https://gqresearch.substack.com/p/selling-lottery-tickets-in-commodity", published_source="文章日期 2026-09-19",
   relatives=["r945-commodity-skewness", "r948-commodity-basis-momentum-plus-skewness", "r19-commodity-carry"], claim="22 种商品按一年偏度和年化换期收益的百分位各一半打分，做多最高 4 个、做空最低 4 个，等权月调。作者说比只用偏度好。"),
   "死因：carry 那一半拖后腿，不扣成本也只有 1.91；2016 年以后 0.36。单用偏度的 r945 是 1.97，加了 carry 反而更差。不抢救：换成别的一半就是 r948。" + FD),
 ("sun-sp500-volatility-decile", "r962-sun-sp500-volatility-decile", dict(market="美股", frequency="月频", source="paper", asset="S&P 500截面", title="标普 500 高波动减低波动十分位（Sun 2026）", tags=["cross-section", "volatility"], strategy_type="截面因子", family="volatility-xs", trials=1,
   source_name="Sun (2026), Cross-Sectional Long-Short Strategies on the S&P 500: Signals, Weighting, and Costs", source_url="https://www.researchgate.net/publication/414602039_Cross-Sectional_Long-Short_Strategies_on_the_SP_500_Signals_Weighting_and_Costs", published_source="期刊页日期 2026-09-22",
   relatives=["r930-qc-momentum-rotation-v2", "r959-msci-usa-minvol-usmv"], claim="过去 12 个月月收益波动最高的 10% 做多、最低的 10% 做空，月调。作者用今天的 503 只，扣成本年化 23.3%。"),
   SP + "死因：作者用的是今天的名单，活下来的高波动股都是大赢家；换成当时的名单，年化从 23.3% 变成 2.0%，t 是负的。不抢救。"),
 ("commodity-seasonal-dummy-top1", "r963-commodity-seasonal-dummy-top1", dict(market="期货", frequency="月频", source="paper", asset="美国商品期货 15 种", title="商品月份季节性，虚拟变量回归选 1 个做多（Kosch & Forsberg 2026）", tags=["commodity", "futures", "seasonality"], strategy_type="日历效应", family="commodity-seasonality", trials=1,
   source_name="Kosch & Forsberg (2026), Seasonal Trading in Commodity Futures: Evidence from Regression and Singular Spectrum Signals", source_url="https://arxiv.org/abs/2609.12227", published_source="arXiv 编号 2609，2026 年 9 月，取月底",
   relatives=["r63-sp500-return-seasonality", "r227-country-sector-seasonality", "r176-global-seasonality-ensemble"], claim="用过去 120 个月回归出下个月季节性最强、p ≤ 0.10 的 1 个商品，满仓做多一个月，没有就拿现金。"),
   "死因：不扣成本 t 就只有 0.26，一次只押 1 个商品，波动 22%。原文自己也说和等权没有显著差别。不抢救。" + FD)]
for k, (slug, rf, m, more) in enumerate(NEW):
    rid = "r%d-%s" % (base + k, slug); assert rid not in ix, rid; x = J(rf); assert x["tier"]["grade"] == "初筛不及格"
    e = dict({"id": rid, "kind": "strategy", "aliases": [], "date_added": DAY, "priority": None, "note_url": None, "deployment": None, "notes": ""}, **m); put(e, x, more, "PRE_REGISTER_batch3.md", "backtest_batch3.py", rf); cat["ideas"].append(e)
cat["updated"] = DAY
open(path, "w").write(json.dumps(cat, ensure_ascii=False, indent=1) + "\n"); print(len(cat["ideas"]), "能测还剩", sum((x.get("wait") or {}).get("group") == "能测" for x in cat["ideas"]))
