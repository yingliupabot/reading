"""2026-12-24（claude，0445 PT）把本轮结果写进 catalog：新增 6 条，更新 6 条旧条目。用法：python3 build_catalog.py ../../ideas/catalog.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); DAY = "2026-12-24"; DIR = "trading-ideas/backtests/2026-12-24-0445/"
J = lambda r: json.load(open(os.path.join(HERE, "results_%s.json" % r)))
CHK = json.load(open(os.path.join(HERE, "recheck_batch1_3.json")))
path = sys.argv[1]; cat = json.load(open(path)); ix = {x["id"]: x for x in cat["ideas"]}
pc = lambda v, d=2: round(100 * v, d)


def result(x):
    t = x["tier"]; r = t["report_only"]
    return {"sample": "->".join(t["window"]), "trades": t["trades"], "strategy": "%+.2f%%" % pc(x["total"]), "baseline": "%+.2f%%" % pc(x["total_qqq"]),
            "excess_pp": pc(x["total"] - x["total_qqq"]), "alpha_t": t["t"], "alpha_t_by": t["t_by"], "t_late": t["t_late"], "post_t": t["post_t"],
            "post_alpha_ann_pct": None if t["post_alpha_ann"] is None else pc(t["post_alpha_ann"]), "cagr_ann_pct": pc(r["cagr"]), "cagr_qqq_ann_pct": pc(r["cagr_qqq"]),
            "max_dd": "%.2f%%" % pc(r["max_drawdown"]), "max_dd_pct": pc(r["max_drawdown"]), "win3y_vs_qqq": r["win3y_vs_qqq"], "sharpe_excess": r["sharpe_excess"],
            "sharpe_excess_qqq": r["sharpe_excess_qqq"], "gate_tier": t["grade"], "label": t["use"], "cost_bps": t["cost_bps"], "rf_source": x["rf_source"]}


def line(x):
    t = x["tier"]; r = t["report_only"]
    return ("【%s】%s claude 按分层门 v2026-12-23 判（site_tier，下一根 bar 成交，再晚一根另算，取差的）：%s。四个对照的 t %s，晚一根最小 %.2f；毛 t（对 QQQ）%.2f，两倍成本 %.2f。"
            "窗口 %s → %s，%d 笔，平均拿 %.1f 天，单边成本 %s bps。累计 %+.1f%% 对 QQQ %+.1f%%，年化 %.2f%% 对 %.2f%%，最大回撤 %.1f%%，超额夏普 %.2f 对 QQQ %.2f。" % (
                t["grade"], DAY, t["why"], "、".join("%s %.2f" % kv for kv in t["t_by"].items()), t["t_late"], x["t_gross_vs_qqq"], x["t_2x_vs_qqq"], *t["window"], t["trades"],
                t["hold_days"], t["cost_bps"][0], pc(x["total"]), pc(x["total_qqq"]), pc(r["cagr"]), pc(r["cagr_qqq"]), pc(r["max_drawdown"]), r["sharpe_excess"], r["sharpe_excess_qqq"]))


NOISE = dict(source="paper", source_name="Zarattini, Aziz & Barbon (2024), Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)，SSRN 4824172",
             source_url="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4824172", family="intraday-noise-area")
ORB = dict(source="paper", source_name="Zarattini & Aziz (2023), Can Day Trading Really Be Profitable?，SSRN 4416622",
           source_url="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4416622", family="intraday-orb", published_source="SSRN 摘要页：写成日 2023-04-10（2023-04-24 上架）")
GAO = dict(source="paper", source_name="Gao, Han, Li & Zhou (2018), Market Intraday Momentum, JFE 129(2)", source_url="https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2440866",
           family="market-intraday-momentum", published_source="alphaarchitect.com 2014-08-21 的介绍文已写全规则")
QPUB = "作者的演讲稿 bearbulltraders.com/wp-content/uploads/2024/08/Money_Show_Final.pdf 列了 QQQ 成绩（「Same Trading Rules, Similar Results!」）；文件没写日子，按网址的 2024 年 8 月取月底"
QUIRK = ("成本很关键：单边从 0.42 加到 1.42 个基点，对 QQQ 的 t 从 4.54 降到 2.54。赚钱集中：最好的 20 天占超额收益 57%，去掉后 t 2.38。"
         "别人在 NQ 上用更长的数据测，2010 到 2017 年双向是亏的（edgelabtrading.com），这份 5 分钟线从 2016-11 才有，看不到那段。")
NEW = {
 "r913-tqqq-5min-orb-original": dict(ORB, asset="TQQQ", title="TQQQ 5 分钟开盘区间突破原版（Zarattini & Aziz 2023）", tags=["intraday", "orb", "tqqq"], trials=2,
   relatives=["r91-tqqq-5min-orb", "r913b-tqqq-5min-orb-atr-stop", "r70-btc-crabel-orb"],
   claim="首根 5 分钟 K 线收阳就在第二根开盘做多、收阴做空；止损在首根另一头，目标 10R，收盘平；每笔风险 1%，杠杆上限 4 倍。原文 2016–2023 累计 +1,484%。",
   more="死因：晚 5 分钟进场就没了（t −0.10），发表后也只有 0.17。原文只扣每股 0.0005 美元、没有滑点。r91 的精选版（三道过滤 + QQQ 底仓）好一截，但精选版 2026-12 才发表。lyra 的 spy-intraday-breakout-continuation 杀过 SPY 上的 ORB。不抢救：再加过滤就是在这 10 年上重新拟合。", pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py"),
 "r913b-tqqq-5min-orb-atr-stop": dict(ORB, asset="TQQQ", title="TQQQ 5 分钟开盘区间突破，5% ATR 止损版（Zarattini & Aziz 2023）", tags=["intraday", "orb", "tqqq"], trials=2,
   relatives=["r913-tqqq-5min-orb-original", "r91-tqqq-5min-orb"], claim="同 r913，止损改成 14 日 ATR 的 5%，不设目标，拿到收盘。原文累计 +9,350%，作者自己说可能不现实。",
   more="死因：止损太近，全靠成交刚好在触发价上：准点成交 t 2.40，晚一根 −0.28；最大回撤 −64%；发表后 −0.40。不抢救。", pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py"),
 "r914-spy-noise-area-vwap-voltarget": dict(NOISE, asset="SPY", title="SPY 噪声区日内动量（Zarattini, Aziz & Barbon 2024 最终版：VWAP 止损 + 波动率目标）", tags=["intraday", "momentum", "spy", "vol-target"], trials=3,
   relatives=["r914b-qqq-noise-area-vwap-voltarget", "r13-noise-area-nq", "r94-concretum-fast-alpha-overlay"], published_source="SSRN 4824172 论文首页：第一版 2024-05-10",
   claim="过去 14 天同一时刻离开盘的平均幅度画出上下沿，整点和半点看一次，价格出了上沿做多、下沿做空，跌回边界或 VWAP 平，16:00 全平；仓位按 2% 日波动目标，上限 4 倍。",
   more="死因：发表后 2.6 年 t 只有 0.35。lyra 的 spy-intraday-breakout-continuation（2021-09 到 2026-06，毛利为零）结论一致；重算是因为那版没有 VWAP 止损和波动率目标，窗口也短一半。不抢救。", pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py"),
 "r914b-qqq-noise-area-vwap-voltarget": dict(NOISE, asset="QQQ", title="QQQ 噪声区日内动量（Zarattini, Aziz & Barbon，作者 2024-08 用在 QQQ 上的同一套规则）", tags=["intraday", "momentum", "qqq", "vol-target"], trials=3,
   relatives=["r914-spy-noise-area-vwap-voltarget", "r13-noise-area-nq", "r94-concretum-fast-alpha-overlay"], published_source=QPUB,
   claim="同 r914，标的换成 QQQ。作者演讲稿里的成绩：年化 28%、Sharpe 2.03、最大回撤 9%。",
   more="本站第一条 A。按论文第一版 2024-05-10 起算，发表后 t 1.49，也是 A。" + QUIRK + "运气线（约 450 个家族）3.69，3.66 差一点没到。演讲稿没逐字写 QQQ 用了波动率目标，按「同一套规则」理解。写预注册时已看过 r13 固定仓位版的全段 t，也看过别人的发表后结果，写在 PRE_REGISTER_batch3.md。交接卡：trading-ideas/backtests/handoff/r914b-qqq-noise-area-vwap-voltarget/HANDOFF.md。", pre="PRE_REGISTER_batch3.md", script="backtest_batch3.py"),
 "r915-spy-last-half-hour-momentum": dict(GAO, asset="SPY", title="SPY 最后半小时动量：第一个半小时涨就在最后半小时做多，跌就做空（Gao et al. 2018）", tags=["intraday", "momentum", "spy"], trials=2,
   relatives=["r915b-spy-last-half-hour-momentum-both", "r580-btc-intraday-momentum-first-last-30m"], claim="昨收到 10:00 的收益符号，决定 15:30 到 16:00 做多还是做空 SPY。原文 1993–2013 年化 6.67%、Sharpe 1.08。",
   more="死因：毛 t 就是 −0.75，2016 年以后这个效应没了，方向还略反。不抢救。", pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py"),
 "r915b-spy-last-half-hour-momentum-both": dict(GAO, asset="SPY", title="SPY 最后半小时动量，双信号版：第一个和倒数第二个半小时同向才做（Gao et al. 2018）", tags=["intraday", "momentum", "spy"], trials=2,
   relatives=["r915-spy-last-half-hour-momentum", "r580-btc-intraday-momentum-first-last-30m"], claim="同 r915，另要求 15:00 到 15:30 的收益和第一个半小时同号。",
   more="死因：毛 t 0.23，没有东西可救。", pre="PRE_REGISTER_batch2.md", script="backtest_batch2.py"),
}
KIN = {
 "r913-tqqq-5min-orb-original": "r913b-tqqq-5min-orb-atr-stop（止损换成 5% ATR、不设目标）；r91-tqqq-5min-orb（同作者 2026 年精选版，多三道过滤和 QQQ 底仓）。",
 "r913b-tqqq-5min-orb-atr-stop": "r913-tqqq-5min-orb-original（止损在首根另一头、目标 10R）；r91-tqqq-5min-orb（精选版）。",
 "r914-spy-noise-area-vwap-voltarget": "r914b-qqq-noise-area-vwap-voltarget（标的换成 QQQ）；r13-noise-area-nq（QQQ、固定 100% 仓位）。",
 "r914b-qqq-noise-area-vwap-voltarget": "r914-spy-noise-area-vwap-voltarget（标的是 SPY）；r13-noise-area-nq（QQQ、固定 100% 仓位）。",
 "r915-spy-last-half-hour-momentum": "r915b-spy-last-half-hour-momentum-both（多要求 15:00 到 15:30 同向）；r580-btc-intraday-momentum-first-last-30m（比特币版）。",
 "r915b-spy-last-half-hour-momentum-both": "r915-spy-last-half-hour-momentum（只看第一个半小时）；r580-btc-intraday-momentum-first-last-30m（比特币版）。",
}
ST = {"A": ("candidate", "candidate"), "B": ("candidate", "candidate"), "等数据": ("candidate", "inconclusive"), "C": ("killed", "fail"), "不评": ("backlog", "blocked")}
READY = {"A": "🟡 A 档，只过了第一层初筛；等 OMS 正式回测，不要直接拿去交易", "C": "🔴 不建议：C 档，没过分层门"}
for rid, m in NEW.items():
    assert rid not in ix, rid
    x = J(rid); t = x["tier"]; g = t["grade"]; ok = CHK.get(rid, {}).get("ok"); assert g == "C" or ok
    m = dict(m); more, pre, script = m.pop("more"), m.pop("pre"), m.pop("script")
    cat["ideas"].append(dict({"id": rid, "kind": "strategy", "aliases": [], "date_added": DAY, "updated_by": "claude", "date_updated": DAY, "priority": None, "note_url": None, "deployment": None,
        "trade_role": t["use"] if g != "C" else None, "status": ST[g][0], "verdict": ST[g][1], "baseline": "QQQ / SPY / 拿着不动 / 拿得最多的那个（四个对照取最小）", "result": result(x),
        "ready_to_trade": READY[g], "kill_reason": t["why"] if g == "C" else None, "gate_version": "v2026-12-23", "strategy_type": "动量/趋势", "frequency": "日内",
        "market": "美国ETF", "published": t["published"], "checked_by": "claude" if ok else None, "checked_on": DAY if ok else None, "tier": t,
        "notes": line(x) + ("独立复核（recheck_batch1_3.py，另写、不引用原脚本）：全段 t %.2f、发表后 t %.2f，对得上。" % (CHK[rid]["t"], CHK[rid]["post_t"]) if ok else "") + more +
                 "数据：GitHub bumbeishvili/tqqq.networthcast.com 的 5 分钟线。代码 " + DIR + "（%s、%s、results_%s.json）。" % (pre, script, rid) + "同源亲戚：" + KIN[rid]}, **m))

# 旧条目：重测的 5 条只加 tier 和 notes，原结论、原数字不动
OLD = {
 "r647-qqq-opex-friday-short": ("r647-qqq-opex-friday-short", "2026-11-12", "RULES-daily-hunt.md「待重测」所记原文日期", "09:30 开盘进和 09:35 进各算一遍；早 5 分钟晚 5 分钟都在。2016-11 起只有 117 次。"),
 "r91-tqqq-5min-orb": ("r91-tqqq-5min-orb", "2026-12-02", "SSRN 7778440（2026-12-02）", "准点成交 t 3.64，晚一根 2.18，成交早晚差很多。TQQQ 价差按 ProShares 官网 2026-12-22 的 0.02%。同作者 2023 年的原版（r913）没有这三道过滤，晚一根就没了。"),
 "r94-concretum-fast-alpha-overlay": ("r94-concretum-atr-breakout-baseline", "2026-02-28", "Concretum QuanTips #2 网址里的 2026 年 2 月，取月底", "这个 tier 是论文里的基线版（没有快 alpha 那一层），不是本条标题的增强版；增强版没重跑。"),
 "r759-qs-nq-gap-rebound-60m": ("r759-qs-nq-gap-rebound-60m", "2026-12-20", "原文日期查不到，用本站收录日", "赚的是开盘那一下：按 09:30 开盘价成交 t 2.41，可那时信号还没算出来；09:35 进 1.56，09:40 进 0.98。"),
 "r697-qs-breakout-ibs-spy": ("r697-qs-breakout-ibs-spy", "2026-02-19", "RULES-daily-hunt.md「待重测」所记原文日期", "15:50 那根算信号，15:55 开盘成交。只差 0.10，但只有 118 笔。"),
}
for rid, (src, pub, psrc, more) in OLD.items():
    x = J(src); t = x["tier"]; e = ix[rid]; ok = CHK.get(src, {}).get("ok"); assert t["grade"] == "C" or ok; assert t["published"] == pub
    e.update(tier=t, market="美国ETF", published=pub, published_source=psrc, updated_by="claude", date_updated=DAY)
    if ok: e.update(checked_by="claude", checked_on=DAY)
    e["notes"] = line(x) + more + ("独立复核 t %.2f，对得上。" % CHK[src]["t"] if ok else "") + "旧成本误杀重测，规则没改；当初是看过旧结果才挑出来的，本来就偏高。原来的结论和 result 数字不动。代码 " + DIR + "（PRE_REGISTER_batch1_retest.md、results_%s.json）。\n" % src + (e.get("notes") or "")

e = ix["r13-noise-area-nq"]; x = J("r13-noise-area-nq"); t = x["tier"]; assert t["grade"] == "A" and t["published"] == "2024-08-31" and CHK["r13-noise-area-nq"]["ok"]
e.update(status="candidate", verdict="candidate", result=result(x), tier=t, gate_version="v2026-12-23", market="美国ETF", asset="QQQ", frequency="日内", published=t["published"], published_source=QPUB, updated_by="claude",
         date_updated=DAY, checked_by="claude", checked_on=DAY, family="intraday-noise-area", relatives=["r914b-qqq-noise-area-vwap-voltarget", "r914-spy-noise-area-vwap-voltarget"], trials=3, ready_to_trade=READY["A"], trade_role=t["use"])
e["notes"] = line(x) + ("原来卡在缺 NQ 1 分钟线；规则每 30 分钟才看一次，5 分钟线够用，用 QQQ 代替 NQ，仓位固定 100%%。发表日原想用 ripbacktest 的 2026-10-18，查到作者 2024-08 已把规则用在 QQQ 上，改用更早的。"
    "独立复核 t %.2f、发表后 %.2f，对得上。和 r914b 同一家族（日收益相关 0.86），今天只交 r914b。" % (CHK["r13-noise-area-nq"]["t"], CHK["r13-noise-area-nq"]["post_t"])) + "代码 " + DIR + "（PRE_REGISTER_batch2.md、PRE_REGISTER_batch3.md）。\n" + (e.get("notes") or "")
h = next(i for i in cat["ideas"] if i["id"].startswith("r914b"))
h["handed_on"] = DAY; h["handoff"] = {"status": "ready", "checklist": "trading-ideas/backtests/handoff/%s/HANDOFF.md" % h["id"], "reason": "第 1 到 8 项核对过，等 lyra 的 OMS 来取"}
cat["updated"] = DAY
open(path, "w").write(json.dumps(cat, ensure_ascii=False, indent=1) + "\n"); print(len(cat["ideas"]))
