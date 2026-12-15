"""把本轮 results_*.json 写成 catalog.json 条目（muse 同格式）。用法：python3 build_catalog_1112.py <catalog.json>"""
import json, glob, sys, os, re
import catalog_meta as CM

DIR = "trading-ideas/backtests/2026-12-15-1112/"
PREFIXES = ["只做多，未投资部分按 RF 计息，策略侧扣 RF；持仓在调仓之间随价格漂移；交易次数 = 腿级交易（调仓日权重变化 ≥1 个百分点）；",
            "BTC 按日历日交易（周末照常），收盘信号次日持有；收益按 SPY 交易日区间复利汇总后评估；现金按 RF 计息；"]


def pct(x):
    return "%+.2f%%" % (x * 100)


def rule_of(o):
    s = o.get("notes_impl") or o.get("impl_note") or ""
    for p in PREFIXES:
        s = s.replace(p, "")
    return s


def death(o, f, h, sg, cs):
    t = f["t_gate"]
    if o.get("blocked_by_trades"):
        return "交易数门：腿级交易 %d 笔 < 100，blocked（照样记录数字）；另外全窗口 t %.2f。" % (o.get("leg_trades", o.get("stock_entries")), t)
    if t < 2:
        return "第一关：全窗口 t %.2f，离候选线 2 差 %.2f。" % (t, 2 - t)
    bits = []
    if h["alpha_annual"] <= 0:
        bits.append("留出段 alpha %s/年不为正" % pct(h["alpha_annual"]))
    if h["t_gate"] < 1:
        bits.append("留出段 t %.2f < 1" % h["t_gate"])
    if sg["holdout"]["sharpe"] <= 0:
        bits.append("留出段 Sharpe %.2f ≤ 0" % sg["holdout"]["sharpe"])
    if bits:
        return "全窗口 t %.2f 过了候选线，死在留出段：%s。" % (t, "、".join(bits))
    return "10bps 压力档降到 %s（t %.2f）。" % (cs["10bps"]["tier"], cs["10bps"]["t_gate"])


def entry(key, o, meta, rescue_of=None, rescue_title=None, prereg=None):
    f, h, sg, cs = o["full"], o["holdout"], o["segments"], o["cost_sensitivity"]
    w = o["window"]
    freq = o.get("frequency", "monthly")
    seg = {k: {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in sg[k].items()} for k in sg if isinstance(sg[k], dict)}
    seg["gate_version"] = o["gate_version"]; seg["vs_spy"] = True
    cum = o["cumulative"]; mdd = o["max_drawdown"]
    res = {
        "sample": "%s->%s" % (w["start"][:7] if freq != "daily" else w["start"], w["end"][:7] if freq != "daily" else w["end"]),
        "sharpe": round(sg["full"]["sharpe"], 3), "baseline_sharpe": round(sg["full"]["spy_sharpe"], 3),
        "strategy": "%+.2f%%" % (cum["strategy_total"] * 100), "baseline": "%+.2f%%" % (cum["spy_total"] * 100),
        "excess_pp": round((cum["strategy_total"] - cum["spy_total"]) * 100, 2),
        "max_dd": "%.2f%%" % (mdd["strategy"] * 100), "trades": o.get("leg_trades", o.get("stock_entries")), "segments": seg,
        "alpha_t": round(f["t_gate"], 2), "alpha_ols": round(f["t_ols"], 2), "alpha_nw": round(f["t_nw"], 2),
        "alpha_ann": round(f["alpha_annual"] * 100, 2), "beta": round(f["beta"], 3),
        "holdout_t": round(h["t_gate"], 2), "holdout_sharpe": round(sg["holdout"]["sharpe"], 3),
        "holdout_alpha_ann": round(h["alpha_annual"] * 100, 2),
        "dsr": None, "spa_p": None, "pbo": None, "ff_alpha_ann": None, "ff_alpha_t": None, "factor_tilt": None,
        "cost_stress_tier": cs["10bps"]["tier"], "turnover_per_year": round(o["turnover_per_year"], 2),
        "cost_drag_bps_per_year": round(o["cost_drag_bps_per_year"], 1), "gate_tier": o["tier"], "label": o.get("label"),
    }
    title, src, sname, surl, fam, rel, tags, pr = meta
    if rescue_of:
        title = rescue_title; pr = prereg
    code_files = "%s、%s、results_%s.json、returns_%s.csv" % (pr, "backtest_*.py（见 README 对照表）", o["strategy"], o["strategy"])
    notes = []
    if int(re.match(r"r(\d+)", key).group(1)) >= 580:
        notes.append("2026-12-15 加挖轮第 6/7 批（claude；Ying 要求继续挖到至少一条候选，coordinator 转达换没测过的方向；规则跑前写进 %s；现行门 v2026-12-09，gate.py evaluate(n_eff=450)，win 门槛 3.69；本轮 7 批共 89 个版本，全部 killed）。" % pr)
    else:
        notes.append("2026-12-15 加挖轮（claude，Ying 当天 11:11 PT 要求继续挖、挖到至少一条候选才停；完整流程，规则跑前写进 %s；现行门 v2026-12-09，gate.py evaluate(n_eff=450)，win 门槛 3.69；本轮 5 批 68 个版本 + 9 个抢救版，全部 killed）。" % pr)
    if rescue_of:
        notes.append("抢救版：%s 的唯一一次抢救，看过母版留出段之后定的，留出段对它不是真正的样本外。" % rescue_of)
    notes.append("家族 %s；亲戚 %s。" % (fam, json.dumps(rel, ensure_ascii=False)))
    notes.append("规则：%s" % rule_of(o))
    notes.append("窗口 %s→%s（%s，%d 期，%s，留出段从 %s 起）。门：全窗口 alpha 年化 %s、beta %.2f、相关 %.2f，t_ols %.2f、t_nw %.2f，取 t=%.2f；留出段 alpha 年化 %s（t=%.2f）、Sharpe %.2f；10bps 下 t %.2f（tier %s）；20bps 下 t %.2f。" % (
        w["start"], w["end"], "日度" if freq == "daily" else "月度", w["n_periods"], "80/20" if freq == "daily" else "70/30",
        w["split_date"], pct(f["alpha_annual"]), f["beta"], f["corr"], f["t_ols"], f["t_nw"], f["t_gate"],
        pct(h["alpha_annual"]), h["t_gate"], sg["holdout"]["sharpe"], cs["10bps"]["t_gate"], cs["10bps"]["tier"], cs["20bps"]["t_gate"]))
    b = sg.get("bear", {}); nb = sg.get("non_bear", {})
    notes.append("分段 Sharpe（rf=0）：筛选段 %.2f 对 SPY %.2f；留出段 %.2f 对 %.2f；熊市段 %s 对 %s；全窗口 %.2f 对 %.2f。累计 %s 对 SPY %s，最大回撤 %.1f%% 对 %.1f%%；交易 %d 笔，换手 %.1f 倍/年，年化成本拖累约 %.0fbps%s。" % (
        sg["screen"]["sharpe"], sg["screen"]["spy_sharpe"], sg["holdout"]["sharpe"], sg["holdout"]["spy_sharpe"],
        ("%.2f" % b["sharpe"]) if b.get("sharpe") is not None else "—", ("%.2f" % b["spy_sharpe"]) if b.get("spy_sharpe") is not None else "—",
        sg["full"]["sharpe"], sg["full"]["spy_sharpe"], res["strategy"], res["baseline"], mdd["strategy"] * 100, mdd["spy"] * 100,
        o.get("leg_trades", o.get("stock_entries")), o["turnover_per_year"], o["cost_drag_bps_per_year"], ("；平均投入 %.2f" % o["avg_invested"]) if o.get("avg_invested") is not None else ""))
    g = o.get("gross_0bps")
    if g:
        notes.append("0bps 毛版：t %.2f、alpha 年化 %s，留出段 alpha %s（t %.2f）。" % (g["t_gate"], pct(g["alpha_annual"]), pct(g["holdout_alpha_annual"]), g["holdout_t"]))
    notes.append("死因：" + death(o, f, h, sg, cs))
    notes.append("__RESCUE__")
    notes.append("代码：%s（%s；共用 lib.py、batch_engine.py / batch2_engine.py；价格 Johnbrick123/sp500-data，RF 见 rf_source%s）。" % (
        DIR, code_files, "；BTC 价格 GitHub ff137/bitstamp-btcusd-minute-data" if "btc" in o["strategy"] else ""))
    e = {
        "aliases": [], "baseline": "SPY buy-hold", "date_added": "2026-12-15", "updated_by": "claude", "date_updated": "2026-12-15",
        "kind": "strategy", "note_url": None, "priority": None, "id": o["strategy"], "title": title,
        "claim": rule_of(o), "source": src, "source_name": sname, "source_url": surl,
        "status": "killed", "verdict": "fail", "tags": tags + (["rescue"] if rescue_of else []), "result": res,
        "notes": "\n".join(notes), "ready_to_trade": None, "trade_role": None, "key_flaw": None,
        "gate_version": "v2026-12-09", "family": fam, "relatives": rel + ([rescue_of] if rescue_of else []),
        "trials": 2 if rescue_of else 1, "deployment": None,
    }
    return e


def main(cat_path):
    files = {os.path.basename(p)[8:-5]: json.load(open(p)) for p in glob.glob("results_*.json")}
    by_key = {}
    for name, o in files.items():
        k = name.split("-")[0]
        by_key[k] = o
    out = {}
    for k, meta in CM.M.items():
        if k in by_key:
            out[k] = entry(k, by_key[k], meta)
    for k, (parent, title, pr) in CM.R.items():
        pid = by_key[parent]["strategy"]
        out[k] = entry(k, by_key[k], CM.M[parent], rescue_of=pid, rescue_title=title, prereg=pr)
    # 抢救说明
    for k, e in out.items():
        rk = k + "b"
        if rk in out:
            r = out[rk]["result"]
            txt = "抢救：%s（%s）全窗口 t %.2f、留出段 alpha %+.2f%%/年（t %.2f），仍 killed；家族不再追加。" % (out[rk]["id"], CM.R[rk][1], r["alpha_t"], r["holdout_alpha_ann"], r["holdout_t"])
        elif k.endswith("b"):
            txt = "抢救已用完（每条一次），不再改。"
        elif e["result"]["alpha_t"] < 2.5:
            txt = "抢救：不救——本轮规则只救全窗口 t ≥ 2.5 且死在留出段或 10bps 的条目。"
        else:
            txt = "抢救：不救（死因不在留出段或 10bps）。"
        if k in getattr(CM, "EXTRA", {}) and CM.EXTRA[k].startswith("抢救"):
            txt = CM.EXTRA[k]
        elif k in getattr(CM, "EXTRA", {}):
            txt = txt + "\n" + CM.EXTRA[k]
        e["notes"] = e["notes"].replace("__RESCUE__", txt)
    cat = json.load(open(cat_path))
    ideas = cat["ideas"]
    # 同一来源链接的亲戚：notes 里点名并写清差别（check-dupes 要求）
    allv = ideas + list(out.values())
    for k, e in out.items():
        u = (e["source_url"] or "").strip().lower().rstrip("/")
        if not u:
            continue
        sib = [x for x in allv if x["id"] != e["id"] and (x.get("source_url") or "").strip().lower().rstrip("/") == u]
        if sib:
            e["notes"] = e["notes"].replace("\n代码：", "\n同一来源的亲戚：%s。本条差在：%s。\n代码：" % (
                "；".join("%s（%s）" % (x["id"], x["title"]) for x in sib), e["title"]), 1)
    have = {x["id"] for x in ideas}
    new = [out[k] for k in list(CM.M) + list(CM.R) if k in out]
    skip = [e["id"] for e in new if e["id"] in have]
    new = [e for e in new if e["id"] not in have]          # 已入库的（前五批）跳过，只加新的
    print("已在目录里、跳过：%d 条" % len(skip))
    ideas.extend(new)
    cat["updated"] = "2026-12-15"
    json.dump(cat, open(cat_path, "w"), ensure_ascii=False, indent=1)
    open(cat_path, "a").write("\n")
    print("added", len(new))


if __name__ == "__main__":
    main(sys.argv[1])
