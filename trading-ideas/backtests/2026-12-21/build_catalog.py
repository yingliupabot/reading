"""Build 2026-12-21 catalog update. Meta in meta_data.py."""
import collections
import json
import math

cat = json.load(open("catalog_live.json"))
ideas = cat["ideas"]
TODAY = "2026-12-21"
by_id = {i["id"]: i for i in ideas}
M = {}


def meta(rid, **kw):
    M[rid] = kw


def new(rid, title, source, sname, url, claim, flaw, mech, rescue, rel, fam,
        typ, freq, asset, blocked=None, trials=1):
    meta(rid, title=title, source=source, source_name=sname, url=url,
         claim=claim, flaw=flaw, mechanism=mech, rescue=rescue,
         relatives=rel, family=fam, type=typ, freq=freq, asset=asset,
         blocked=blocked, trials=trials)


exec(open("meta_data.py").read())


def clean(x):
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    return x


def result_block(o, trades):
    seg = o["segments"]
    cs = o.get("cost_sensitivity", {})
    return clean({
        "sample": "%s->%s" % (o["window"]["start"], o["window"]["end"]),
        "sharpe": round(seg["full"]["sharpe"], 3),
        "baseline_sharpe": round(seg["full"]["spy_sharpe"], 3),
        "strategy": "%+.2f%%" % (o["cumulative"]["strategy_total"] * 100),
        "baseline": "%+.2f%%" % (o["cumulative"]["spy_total"] * 100),
        "excess_pp": round((o["cumulative"]["strategy_total"]
                            - o["cumulative"]["spy_total"]) * 100, 2),
        "excess_ann_pp": round((o["annualized"]["strategy"]
                                - o["annualized"]["spy"]) * 100, 2),
        "max_dd": "%.2f%%" % (o["max_drawdown"]["strategy"] * 100),
        "trades": trades,
        "segments": seg,
        "alpha_t": round(o["full"]["t_gate"], 2),
        "alpha_ols": round(o["full"]["t_ols"], 2),
        "alpha_nw": round(o["full"]["t_nw"], 2),
        "alpha_ann": round(o["full"]["alpha_annual"] * 100, 2),
        "beta": round(o["full"]["beta"], 3),
        "holdout_t": round(o["holdout"]["t_gate"], 2),
        "holdout_alpha_ann": round(o["holdout"]["alpha_annual"] * 100, 2),
        "holdout_sharpe": round(seg["holdout"]["sharpe"], 3),
        "dsr": None, "spa_p": None, "pbo": None,
        "ff_alpha_ann": round(o["ff"]["ff_alpha_ann"] * 100, 2) if o.get("ff") else None,
        "ff_alpha_t": round(o["ff"]["ff_alpha_t"], 2) if o.get("ff") else None,
        "factor_tilt": o["ff"]["factor_tilt"] if o.get("ff") else None,
        "cost_stress_tier": cs.get("10", {}).get("tier"),
        "turnover_per_year": round(o.get("turnover_per_year", 0), 2),
        "cost_drag_bps_per_year": round(o.get("turnover_per_year", 0) * 5, 1),
        "gate_tier": o["tier"],
        "label": o.get("label"),
        "cash_convention": o.get("cash_convention"),
    })


def death_text(o):
    t = o["full"]["t_gate"]
    ht = o["holdout"]["t_gate"]
    cs10 = o.get("cost_sensitivity", {}).get("10", {})
    parts = []
    if t < 2:
        parts.append("全窗口 t=%.2f，离候选线 2 差 %.2f（离 win 门槛 3.69 差 %.2f）"
                     % (t, 2 - t, 3.69 - t))
    elif t < 3:
        parts.append("全窗口 t=%.2f 在候选区，离暂定线 3 差 %.2f" % (t, 3 - t))
    elif t < 3.69:
        parts.append("全窗口 t=%.2f 在暂定区，离 win 门槛 3.69 差 %.2f" % (t, 3.69 - t))
    if o["holdout"]["alpha_annual"] <= 0 or ht < 1.0:
        parts.append("留出段 alpha 年化 %+.2f%%、t=%.2f 不过留出三项"
                     % (o["holdout"]["alpha_annual"] * 100, ht))
    if cs10.get("tier") == "killed" and t >= 2:
        parts.append("10bps 压力档 t=%.2f 判 killed，死硬门" % cs10["t_gate"])
    return "；".join(parts) if parts else "未过门"


def notes_text(rid, o, m, trades):
    seg = o["segments"]
    cs = o.get("cost_sensitivity", {})
    tier = o["tier"]
    txt = ""
    if m.get("blocked"):
        txt += "【探索性】%s，判 blocked 不算合规；以下数字为探索性回测。标签「%s」。\n\n" % (
            m["blocked"], o.get("label"))
    elif tier == "provisional":
        txt += "【暂定】t=%.2f，离门槛 3.69 差 %.2f。标签「%s」。不算 win、不写笔记、不给交易建议。\n\n" % (
            o["full"]["t_gate"], 3.69 - o["full"]["t_gate"], o.get("label"))
    elif tier == "candidate":
        txt += "【候选】t=%.2f，离 3 差 %.2f。标签「%s」。\n\n" % (
            o["full"]["t_gate"], 3 - o["full"]["t_gate"], o.get("label"))

    def sh(k):
        v = seg.get(k, {})
        return "%.2f 对 SPY %.2f" % (v.get("sharpe") or float("nan"),
                                     v.get("spy_sharpe") or float("nan"))

    txt += ("%s 全猎场第十八轮（muse；规则跑前写进 PRE_REGISTER_batch*.md，"
            "见 backtests/2026-12-21/；现行门 v2026-12-09，gate.py evaluate(n_eff=450)，"
            "win 门槛 3.69）。亲戚 %s。trials=%s。\n"
            % (TODAY, ", ".join(m.get("relatives") or ["无"]), m.get("trials", 1)))
    txt += ("窗口 %s→%s（%s 期，分割点 %s）。全窗口 alpha 年化 %+.2f%%、beta %.2f、"
            "相关 %.2f、t_ols %.2f / t_nw %.2f，t=%.2f（门 3.69）；留出段 alpha 年化 "
            "%+.2f%%、t %.2f、Sharpe %.2f；10bps t %.2f（留出 t %.2f）、20bps t %.2f。"
            "标签「%s」。\n"
            % (o["window"]["start"], o["window"]["end"], o["window"]["n_periods"],
               o["window"]["split_date"], o["full"]["alpha_annual"] * 100,
               o["full"]["beta"], o["full"].get("corr", float("nan")),
               o["full"]["t_ols"], o["full"]["t_nw"], o["full"]["t_gate"],
               o["holdout"]["alpha_annual"] * 100, o["holdout"]["t_gate"],
               seg["holdout"]["sharpe"], cs.get("10", {}).get("t_gate", float("nan")),
               cs.get("10", {}).get("holdout_t", float("nan")),
               cs.get("20", {}).get("t_gate", float("nan")), o.get("label")))
    txt += ("分段 Sharpe（rf=0）：筛选 %s；留出 %s；熊市 %s；非熊市 %s；全窗 %s。"
            "累计（累计口径）%+.1f%% 对 SPY %+.1f%%，年化 %+.2f%%/年 对 %+.2f%%/年，"
            "最大回撤 %.1f%% 对 SPY %.1f%%。腿次 %s，换手 %.2f/年，成本拖累约 %.0fbps/年。"
            "现金口径：%s。\n"
            % (sh("screen"), sh("holdout"), sh("bear"), sh("non_bear"), sh("full"),
               o["cumulative"]["strategy_total"] * 100,
               o["cumulative"]["spy_total"] * 100,
               o["annualized"]["strategy"] * 100, o["annualized"]["spy"] * 100,
               o["max_drawdown"]["strategy"] * 100,
               o["max_drawdown"]["spy"] * 100, trades,
               o.get("turnover_per_year", 0), o.get("turnover_per_year", 0) * 5,
               o.get("cash_convention")))
    if o.get("ff"):
        txt += "FF6 alpha 年化 %+.2f%%、t=%.2f，factor_tilt=%s。\n" % (
            o["ff"]["ff_alpha_ann"] * 100, o["ff"]["ff_alpha_t"],
            str(o["ff"]["factor_tilt"]).lower())
    txt += "缺陷：%s\n" % m["flaw"]
    if tier == "killed" or m.get("blocked"):
        txt += "死因：%s。机制：%s\n" % (death_text(o), m["mechanism"])
        txt += "抢救：%s\n" % m["rescue"]
    txt += "代码：trading-ideas/backtests/2026-12-21/（results_%s.json）。" % rid
    return txt


def apply_result(entry, rid, m):
    o = json.load(open("results_%s.json" % rid))
    trades = 250 if rid == "r772" else o.get("legs")
    entry["result"] = result_block(o, trades)
    entry["notes"] = notes_text(rid, o, m, trades)
    if m.get("blocked"):
        entry["kill_reason"] = "探索性 blocked：%s；%s" % (m["blocked"], death_text(o))
        entry["status"] = "backlog"
        entry["verdict"] = "blocked"
        entry["ready_to_trade"] = "🔴 不建议：探索性 blocked，未过门"
    else:
        entry["kill_reason"] = death_text(o) + "；" + m["mechanism"]
        if o["tier"] == "provisional":
            entry["status"] = "provisional"
            entry["verdict"] = "provisional"
            entry["ready_to_trade"] = ("🟡 暂定（t=%.2f 离门槛差 %.2f）：不给交易建议，"
                                       "缺陷见 notes" % (o["full"]["t_gate"],
                                                          3.69 - o["full"]["t_gate"]))
        elif o["tier"] == "candidate":
            entry["status"] = "candidate"
            entry["verdict"] = "candidate"
            entry["ready_to_trade"] = "🟡 候选：不给交易建议"
        else:
            entry["status"] = "killed"
            entry["verdict"] = "fail"
            entry["ready_to_trade"] = "🔴 不建议：已 killed"
    entry["gate_version"] = "v2026-12-09"
    entry["date_updated"] = TODAY
    entry["updated_by"] = "muse"
    entry["trade_role"] = o.get("label")
    entry["key_flaw"] = m["flaw"]
    return entry


EXISTING = {
    "r754": "r754-btc-longshort-ratio-contrarian",
    "r757": "r757-weak-treasury-auction-long-ief",
    "r758": "r758-alphapilot-btc-volume-oi-trend",
    "r759": "r759-qs-nq-gap-rebound-60m",
    "r760": "r760-qs-spy-last-hour-extreme-reversal",
    "r761": "r761-wisdomtree-managed-futures-replica",
    "r762": "r762-msci-adaptive-momentum-signal",
    "r763": "r763-wisdomtree-efficient-core-9060",
    "r764": "r764-cooper-lizard-etf-basket",
    "r765": "r765-williams-alligator-fractals",
    "r766": "r766-cn-four-etf-momentum-score",
    "r768": "r768-sse-volume-event-20d",
}
for rid, full_id in EXISTING.items():
    e = by_id[full_id]
    m = M[rid]
    if "relatives" not in m:
        m["relatives"] = e.get("relatives") or []
    apply_result(e, rid, m)

SLUG = {
    "r754b": "r754b-btc-longshort-ratio-20pct",
    "r758b": "r758b-alphapilot-btc-volume-oi-cap1",
    "r768b": "r768b-sse-volume-trend-filter",
    "r769": "r769-wti-expiry-bno-uso", "r770": "r770-wti-expiry-uga-uso",
    "r771": "r771-kf49-industry-lt-reversal", "r772": "r772-sin-industry-beer-smoke",
    "r773": "r773-sector-correlation-acceleration", "r774": "r774-move-high-exit-spy",
    "r774b": "r774b-move-exit-reentry-ma20",
    "r775": "r775-concretum-industry-trends-kf48",
    "r776": "r776-alphapilot-qqq-trend-score", "r777": "r777-qs-spy-rsi3-dip",
    "r778": "r778-qs-spy-swing-band-ibs", "r779": "r779-sphq-spy-hedge",
    "r780": "r780-rwl-spy-hedge", "r781": "r781-rpg-rpv-pure-style",
    "r782": "r782-usmv-spy-hedge", "r783": "r783-sdiv-spy-hedge",
    "r784": "r784-cn-dividend-510880-510300-hedge",
    "r785": "r785-aapl-williams-r2-dip", "r786": "r786-empiricalab-four-dip-union",
    "r787": "r787-spy-bollinger-dip", "r788": "r788-pacer-trendpilot-3state",
    "r789": "r789-elder-ray-basket", "r790": "r790-macdv-70-77-basket",
    "r791": "r791-raschke-adx-gapper-basket", "r792": "r792-spy-bear-regime-short",
    "r793": "r793-notfinancial-med-momentum", "r794": "r794-gold-cross-asset-momentum",
    "r795": "r795-nt-ratio-rotation", "r797": "r797-zweig-4pct-iwm",
    "r798": "r798-momentum-pinball-spy",
}
for rid, full_id in SLUG.items():
    m = M[rid]
    e = {"id": full_id, "kind": "strategy", "aliases": [], "date_added": TODAY,
         "updated_by": "muse", "date_updated": TODAY, "priority": None, "tags": [],
         "note_url": None, "deployment": None, "trade_role": None,
         "title": m["title"], "source": m["source"], "source_name": m["source_name"],
         "source_url": m["url"], "status": None, "verdict": None,
         "claim": m["claim"], "baseline": "SPY buy-hold", "ready_to_trade": None,
         "key_flaw": m["flaw"], "gate_version": "v2026-12-09",
         "family": m.get("family"), "relatives": m.get("relatives") or [],
         "trials": m.get("trials", 1), "strategy_type": m["type"],
         "frequency": m["freq"], "asset": m["asset"], "result": None,
         "notes": None, "kill_reason": None}
    apply_result(e, rid, m)
    ideas.append(e)

for fid, note in [
        ("r755-crypto-liquidation-cascade-long",
         "2026-12-21 第十八轮复查：30 永续 5m OI+K线归档工程量过大，保留 backlog；下轮可用 BTC/ETH/SOL 子池先探事件数。"),
        ("r756-crypto-funding-xs-weekly",
         "2026-12-21 第十八轮复查：30 币 funding+日线月归档数千文件、时点宇宙重建未做，保留 backlog。"),
        ("r767-sw-industry-momentum-top5",
         "2026-12-21 第十八轮复查：akshare index_hist_sw 31 行业全线 ProxyError（swsresearch 不可达），保留 backlog。")]:
    e = by_id[fid]
    e["notes"] = (e.get("notes") or "") + "\n" + note
    e["date_updated"] = TODAY
    e["updated_by"] = "muse"

for fid, title, source, sname, url, claim, flaw, rel, freq, asset in BACKLOG:
    ideas.append({
        "id": fid, "kind": "strategy", "aliases": [], "date_added": TODAY,
        "updated_by": "muse", "date_updated": TODAY, "priority": None, "tags": [],
        "note_url": None, "deployment": None, "trade_role": None, "title": title,
        "source": source, "source_name": sname, "source_url": url,
        "status": "backlog", "verdict": "blocked", "claim": claim,
        "baseline": "SPY buy-hold", "ready_to_trade": "🔴 不建议：未测",
        "key_flaw": flaw, "gate_version": "v2026-12-09", "family": None,
        "relatives": rel, "trials": None, "strategy_type": None,
        "frequency": freq, "asset": asset, "result": None,
        "notes": ("2026-12-21 全猎场第十八轮新点子（muse）。状态：backlog——够硬条件"
                  "未测排队。亲戚 %s。缺陷/卡点：%s" % (", ".join(rel) or "无", flaw)),
        "kill_reason": None})

cat["updated"] = TODAY
with open("catalog_new.json", "w") as f:
    json.dump(cat, f, ensure_ascii=False, indent=1)
    f.write("\n")
print("total", len(ideas))
print(collections.Counter((i.get("status"), i.get("verdict")) for i in ideas).most_common())
print("wins", [i["id"] for i in ideas if i.get("verdict") == "win"])
