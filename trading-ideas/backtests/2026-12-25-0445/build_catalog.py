"""2026-12-25（claude，0445 PT）把本轮结果写进 catalog：新增 r942 到 r948，解封更新 r19-commodity-carry。用法：python3 build_catalog.py ../../ideas/catalog.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); DAY = "2026-12-25"; DIR = "trading-ideas/backtests/2026-12-25-0445/"
J = lambda r: json.load(open(os.path.join(HERE, "results_%s.json" % r))); C = lambda f: json.load(open(os.path.join(HERE, f)))
c1, c2 = C("recheck_r943.json"), C("recheck_r948.json")
path = sys.argv[1]; cat = json.load(open(path)); ix = {x["id"]: x for x in cat["ideas"]}; pc = lambda v, d=2: round(100 * v, d)
B4 = "QQQ / SPY / 拿着不动 / 拿得最多的那个（四个对照取最小）"


def result(x):
    t = x["tier"]; r = t["report_only"]
    return {"sample": "->".join(t["window"]), "trades": t["trades"], "sharpe": round(x["sharpe_rf0"], 3), "baseline_sharpe": round(x["sharpe_rf0_spy"], 3),
            "strategy": "%+.2f%%" % pc(x["cum_strategy"]), "baseline": "%+.2f%%" % pc(x["cum_qqq"]), "excess_pp": pc(x["cum_strategy"] - x["cum_qqq"]),
            "alpha_t": t["t"], "alpha_t_by": t["t_by"], "t_late": t["t_late"], "post_t": t["post_t"], "post_alpha_ann_pct": None if t["post_alpha_ann"] is None else pc(t["post_alpha_ann"]),
            "cagr_ann_pct": pc(r["cagr"]), "cagr_qqq_ann_pct": pc(r["cagr_qqq"]), "max_dd": "%.2f%%" % pc(r["max_drawdown"]), "max_dd_pct": pc(r["max_drawdown"]),
            "bear_sharpe": round(x["bear_sharpe"], 3), "bear_sharpe_spy": round(x["bear_sharpe_spy"], 3), "win3y_vs_qqq": r["win3y_vs_qqq"], "sharpe_excess": r["sharpe_excess"],
            "sharpe_excess_qqq": r["sharpe_excess_qqq"], "gate_tier": t["grade"], "label": t["use"], "cost_bps": t["cost_bps"], "rf_source": x["rf_source"]}


def line(x):
    t = x["tier"]; r = t["report_only"]; fut = "instruments" in x
    how = "site_tier，次日收盘成交" if fut else "judge，次日开盘、次日收盘各成交一次，取差的"
    cost = ("单边成本每个合约 max(5, 真实收费) 个基点，换月另扣；只按真实收费 t %.2f，不扣成本 %.2f，2016 年以后 %.2f" % (x["t_real_cost_only"], x["t_gross"], x["t_since_2016"])) if fut else "单边成本 %.2f 个基点，收盘成交那份 t %.2f" % (t["cost_bps"][0], t["t_late"])
    return ("【%s】%s claude 按分层门 v2026-12-23 判（%s）：%s。四个对照的 t %s。%s。窗口 %s → %s，%d 笔，平均拿 %.1f 天。累计 %+.1f%% 对 QQQ %+.1f%%、SPY %+.1f%%，年化 %.2f%% 对 QQQ %.2f%%，"
            "最大回撤 %.1f%%，超额夏普 %.2f 对 QQQ %.2f；熊市段夏普 %.2f 对 SPY %.2f。" % (t["grade"], DAY, how, t["why"], "、".join("%s %.2f" % kv for kv in t["t_by"].items()), cost, *t["window"], t["trades"],
             t["hold_days"], pc(x["cum_strategy"]), pc(x["cum_qqq"]), pc(x["cum_spy"]), pc(r["cagr"]), pc(r["cagr_qqq"]), pc(r["max_drawdown"]), r["sharpe_excess"], r["sharpe_excess_qqq"], x["bear_sharpe"], x["bear_sharpe_spy"]))


HS = dict(source="paper", source_name="Hartley & Schwarz (2019), Predictable End-of-Month Treasury Returns，SSRN 3440417", source_url="https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2019/12/17-19.Schwarz.pdf",
          family="treasury-month-end", market="美国ETF", frequency="月频", strategy_type="日历效应", trials=2, published_source="CXO Advisory 2019-09-16 的摘要写论文是 2019 年 8 月（SSRN 3440417），没写日子，取月底")
FUT = dict(market="期货", frequency="月频", source="paper")
KH = ["r448-quant100-069-tlt-month-end-window", "r501-quant100-069b-tlt-month-end-extended", "r3-bond-monthend-extension", "r125-month-boundary-stock-bond-overlay", "r924-photontest-classic-etf"]
KHN = "亲戚：r942-hartley-schwarz-tlt-last3 和 r943-hartley-schwarz-ief-last3 同一篇论文、同一规则，只差标的（TLT 对 IEF）；r448-quant100-069-tlt-month-end-window（TLT 最后 5 天，旧门 t 2.98，按 5 个基点扣成本，killed）、r501-quant100-069b-tlt-month-end-extended（再加下月头 3 天）、r3-bond-monthend-extension（IEF 最后 1 到 2 天）、r125（股债三段）、r924（复合策略里有 20% 的 IEF 月末 5 天）。重做的理由：来源是 2019 年的论文，有 7 年发表后数据；成本按真实收费。动手前看过 r448 的结果。"
DN = "数据：robcarver17/pysystemtrade 公开仓库的期货日线，停在 2024-03-28，最近两年多看不到，要交 OMS 得换新数据。"
NEW = {
 "r942-hartley-schwarz-tlt-last3": dict(HS, asset="TLT", title="美债月末最后 3 天 TLT（Hartley & Schwarz 2019）", tags=["calendar", "treasury", "month-end"], relatives=["r943-hartley-schwarz-ief-last3"] + KH,
   claim="每月倒数第 4 个交易日收盘买 TLT，最后一个交易日收盘卖，其余拿现金。论文说 30 年期最后几天同样有超额。",
   more="死因：全段够，发表后 7.3 年 t 0.88，离 1 差 0.12；长债 2020 年以后波动太大，同样的规律看不清。不抢救：同一规则的 IEF 版（r943）已经过了。独立复核 t 2.38、0.88，对得上。" + KHN, pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py"),
 "r943-hartley-schwarz-ief-last3": dict(HS, asset="IEF", title="美债月末最后 3 天 IEF（Hartley & Schwarz 2019）", tags=["calendar", "treasury", "month-end"], relatives=["r942-hartley-schwarz-tlt-last3"] + KH,
   claim="每月倒数第 4 个交易日收盘买 IEF，最后一个交易日收盘卖，其余拿现金。论文：10 年期最后 3 天夏普 0.88（1990 到 2018，未扣成本）。",
   more="独立复核（recheck_r943.py）t %.2f、发表后 %.2f，对得上。赚得少：扣掉利息和成本，平均每月约 13 个基点。怕成本：单边 3 个基点 t 剩 2.08，4 个 1.60。近年变弱：对 QQQ 和 SPY 的 t，2020 年以后 1.40，2022 年以后 1.02。同一规则在 5、10、20 年美债期货上，2006 年以前也是最后 3 天明显高过其余日子。TLT 版没过，这条有挑选的成分；运气线 3.69，没到。交接卡：trading-ideas/backtests/handoff/r943-hartley-schwarz-ief-last3/HANDOFF.md。" % (c1["IEF"]["t"], c1["IEF"]["post_t"]) + KHN, pre="PRE_REGISTER_batch1.md", script="backtest_batch1.py"),
 "r944-boons-prado-basis-momentum": dict(FUT, asset="美国商品期货 21 种", title="商品 basis-momentum（Boons & Prado 2019）：近档减远档的 12 个月动量，前 4 多、后 4 空", tags=["commodity", "futures", "term-structure"], strategy_type="截面因子", family="commodity-term-structure", trials=1,
   source_name="Boons & Prado (2019), Basis-Momentum, Journal of Finance 74(1)", source_url="https://conference.nber.org/conf_papers/f89296/f89296.pdf", published_source="致谢里最早是 2015 年奥斯陆的会，没有准日子，取 2015-12-31",
   relatives=["r120-basis-momentum-asymmetry", "r948-commodity-basis-momentum-plus-skewness", "r19-commodity-carry"], claim="21 种商品按「近月 12 个月收益 − 次近月 12 个月收益」排序，做多最高 4 个、做空最低 4 个，等权月调。原文 1960 到 2014 夏普 0.92。",
   more="死因：只差 0.04，发表后反而有 1.93。卡在对燕麦（平均仓位最大）那个对照，和 5 个基点的成本。复核 t 1.88，差 0.08，来自缺价怎么补，都不到 2。仓库里近、远两档比原文偏远。抢救：和偏度各一半，见 r948。亲戚：r120-basis-momentum-asymmetry（只做正腿，还在 backlog）。" + DN, pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py"),
 "r945-commodity-skewness": dict(FUT, asset="美国商品期货 24 种", title="商品期货偏度（Fernandez-Perez, Frijns, Fuertes & Miffre 2018）：偏度最低 1/5 多、最高 1/5 空", tags=["commodity", "futures", "skewness"], strategy_type="截面因子", family="commodity-skewness", trials=1,
   source_name="Fernandez-Perez, Frijns, Fuertes & Miffre (2018), The skewness of commodity futures returns, JBF 86", source_url="https://openaccess.city.ac.uk/id/eprint/17843/", published_source="SSRN 2671165，准日子没查到，按编号约 2015 年秋，取 2015-12-31",
   relatives=["r226-cross-asset-etf-skewness", "r226b-cross-asset-etf-skewness-long", "r674-carver-skew-etf", "r948-commodity-basis-momentum-plus-skewness"], claim="商品按过去 12 个月日收益偏度排序，做多最低 1/5、做空最高 1/5，等权月调。原文 1987 到 2014 夏普 0.78。",
   more="死因：只差 0.03。只按真实收费是 2.002，不扣成本 2.46。抢救：和 basis-momentum 各一半，见 r948。亲戚：r226（同一信号搬到跨资产 ETF，t −0.06）。" + DN, pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py"),
 "r946-commodity-carry-momentum-double-sort": dict(FUT, asset="美国商品期货 26 种", title="商品 carry × 动量双排序 TS1-Mom1-1（Fuertes, Miffre & Rallis 2010）", tags=["commodity", "futures", "carry", "momentum"], strategy_type="截面因子", family="commodity-term-structure", trials=1,
   source_name="Fuertes, Miffre & Rallis (2010), Tactical allocation in commodity futures markets, JBF 34(10)", source_url="https://openaccess.city.ac.uk/id/eprint/6416/", published_source="JBF 34 卷 10 期，2010 年 10 月",
   relatives=["r19-commodity-carry", "r944-boons-prado-basis-momentum"], claim="按换期收益分三组，高组里做多上月赢家、低组里做空上月输家，月调。原文 1979 到 2007 年化约 23.6%，是 6 种组合里最好的。",
   more="死因：不扣成本 t 只有 1.12，一年换手约 32 倍，扣完就没了；发表后 t 0.08。不抢救：信号本身在 2006 年以后就弱。亲戚：r19-commodity-carry（同一篇论文，只用换期收益）。" + DN, pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py"),
 "r947-carver-trend-carry-us-futures": dict(FUT, frequency="日频", source="book", asset="美国期货 29 种", title="Carver 趋势 + carry（Systematic Trading 2015），换成 29 个美国期货", tags=["futures", "trend", "carry"], strategy_type="动量/趋势", family="futures-trend-carry", trials=1,
   source_name="Carver (2015), Systematic Trading；参数取 pysystemtrade 的 futures_chapter15", source_url="https://github.com/robcarver17/pysystemtrade", published_source="标的是我们换的，发表日算今天；原书 2015 年秋",
   relatives=["r433-carver-ewmac-basket", "r490-quant100-086-carver-breakout-ma9", "r674-carver-skew-etf"], claim="三档均线交叉加 carry 各半，按波动率定仓，年波动目标 20%，5 组各 20%。",
   more="死因：自己换过标的的要到 3，差 0.95；2016 年以后 t 只有 0.70，书出来以后就弱了。不抢救：调参数救不回来。原书例子含欧洲和外汇合约，不在范围里，所以换了标的。亲戚：r433（同一套均线搬到 8 只 ETF，t 0.09）。" + DN, pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py"),
 "r948-commodity-basis-momentum-plus-skewness": dict(FUT, source="self", asset="美国商品期货 24 种", title="商品 basis-momentum 和偏度各一半（r944、r945 的抢救版）", tags=["commodity", "futures", "term-structure", "skewness"], strategy_type="截面因子", family="commodity-term-structure", trials=3,
   source_name="自己拼的：r944（Boons & Prado）+ r945（Fernandez-Perez 等）", source_url=None, published_source="今天拼的，发表日算今天",
   relatives=["r944-boons-prado-basis-momentum", "r945-commodity-skewness", "r120-basis-momentum-asymmetry"], claim="r944 和 r945 的权重各乘一半，其余不变，月调。",
   more="独立复核（recheck_r948.py）t %.2f，差 0.08，也过 3，但很贴线。看过 r944、r945 都只差一点之后才拼的，偏高。一年满了要用 2024-03 以后的新数据重跑，参数不许改。没交卡：数据停在 2024-03，交接清单第 2 项过不了。燕麦、稻米、橙汁、牛奶成交很薄，大资金做不了。" % c2["r948"]["t"] + DN, pre="PRE_REGISTER_rescue.md", script="backtest_rescue.py"),
}
ST = {"A": ("candidate", "candidate"), "B": ("candidate", "candidate"), "等数据": ("candidate", "inconclusive"), "C": ("killed", "fail")}
READY = {"B": "🟡 B 档，只过了第一层初筛；等 OMS 正式回测，不要直接拿去交易", "等数据": "🔴 不建议：等数据，规则冻结，到期用新数据原样重跑", "C": "🔴 不建议：C 档，没过分层门"}
CHK = {"r942-hartley-schwarz-tlt-last3": c1["TLT"]["t"], "r943-hartley-schwarz-ief-last3": c1["IEF"]["t"], "r948-commodity-basis-momentum-plus-skewness": c2["r948"]["t"], "r944-boons-prado-basis-momentum": c2["r944"]["t"], "r945-commodity-skewness": c2["r945"]["t"]}
for rid, m in NEW.items():
    assert rid not in ix, rid
    x = J(rid); t = x["tier"]; g = t["grade"]; ok = rid in CHK and abs(CHK[rid] - t["t"]) <= 0.1; assert g == "C" or ok, rid
    m = dict(m); more, pre, script = m.pop("more"), m.pop("pre"), m.pop("script")
    cat["ideas"].append(dict({"id": rid, "kind": "strategy", "aliases": [], "date_added": DAY, "updated_by": "claude", "date_updated": DAY, "priority": None, "note_url": None, "deployment": None,
        "trade_role": t["use"] if g != "C" else None, "status": ST[g][0], "verdict": ST[g][1], "baseline": B4, "result": result(x), "ready_to_trade": READY[g], "kill_reason": t["why"] if g == "C" else None,
        "gate_version": "v2026-12-23", "published": t["published"], "checked_by": "claude" if ok else None, "checked_on": DAY if ok else None, "tier": t,
        "notes": line(x) + more + "代码 " + DIR + "（%s、%s、results_%s.json）。" % (pre, script, rid)}, **m))
h = cat["ideas"][[i["id"] for i in cat["ideas"]].index("r943-hartley-schwarz-ief-last3")]
h["handed_on"] = DAY; h["handoff"] = {"status": "ready", "checklist": "trading-ideas/backtests/handoff/%s/HANDOFF.md" % h["id"], "reason": "第 1 到 8 项核对过，等 lyra 的 OMS 来取"}
e = ix["r19-commodity-carry"]; x = J("r19-commodity-carry"); t = x["tier"]; assert t["grade"] == "C" and e["status"] == "backlog"
e.update(status="killed", verdict="fail", result=result(x), tier=t, gate_version="v2026-12-23", market="期货", frequency="月频", asset="美国商品期货 26 种", published=t["published"], published_source="JBF 34 卷 10 期，2010 年 10 月",
         family="commodity-term-structure", kill_reason=t["why"], ready_to_trade=READY["C"], baseline=B4, updated_by="claude", date_updated=DAY)
e["notes"] = line(x) + "解封：找到有两档价格的公开期货日线。按 Fuertes, Miffre & Rallis 2010 的 TS1：做多换期收益最高 1/5、做空最低 1/5，月调。死因：不扣成本 t 就是 −0.39，2006 年以后这个信号没了，最大回撤 −83%。不抢救。同一篇论文的双排序版见 r946-commodity-carry-momentum-double-sort。" + DN + "代码 " + DIR + "（PRE_REGISTER_batch2.md、backtest_batch2.py、results_r19-commodity-carry.json）。\n" + (e.get("notes") or "")
cat["updated"] = DAY
open(path, "w").write(json.dumps(cat, ensure_ascii=False, indent=1) + "\n"); print(len(cat["ideas"]))
