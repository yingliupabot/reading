"""2026-12-12（claude，1245 PT）r294–r298 及预注册救援 b 版。规则见同目录 PRE_REGISTER_r29x.md。
用法：python3 backtest_r294_r298.py r294 [r294b ...]；不带参数跑全部主版本。"""
import os, sys
import numpy as np, pandas as pd
import lib, etf_engine as E

NAMES = {
    "r294": "r294-utilities-beta-rotation", "r294b": "r294b-utilities-beta-rotation-ief",
    "r295": "r295-dow-theory-confirmation-spy", "r295b": "r295b-dow-theory-confirmation-weekly",
    "r296": "r296-dynamic-speed-momentum-etf", "r296b": "r296b-dynamic-speed-momentum-etf-long",
    "r297": "r297-regime-optimal-exposure-spy", "r297b": "r297b-regime-optimal-exposure-2state",
    "r298": "r298-tsmom-boundaries-spy",
    "r301": "r301-asset-class-ma-distance-rotation", "r301b": "r301b-asset-class-ma-distance-rotation-ew",
}
EQ = ["SPY", "IWM", "EFA", "EEM", "EWJ", "EWU", "EWG", "EWC", "EWA", "EWH", "EWY", "EWZ"]
BD = ["TLT", "IEF", "SHY", "TIP", "LQD"]
CM = ["GLD", "SLV"]


def rows(index, cols):
    return pd.DataFrame(np.nan, index=index, columns=cols)


def in_window_dates(idx):
    """定仓日：从 START 之前最后一个可用日开始，保证 START 当天已有仓位。"""
    first = idx[idx < pd.Timestamp(E.START)][-1]
    return idx[(idx >= first) & (idx <= pd.Timestamp(E.END))]


def r294(VAR):
    risk_off = "IEF" if VAR.endswith("b") else "XLU"
    C = E.load(["XLU", "SPY", "IEF"])
    r20 = C / C.shift(20) - 1
    we = C.index[np.asarray(lib.week_end_mask(C.index))]
    we = in_window_dates(we)
    T = rows(we, C.columns)
    for d in we:
        lead = r20.loc[d, "XLU"] > r20.loc[d, "SPY"]
        row = pd.Series(0.0, index=C.columns)
        row[risk_off if lead else "SPY"] = 1.0
        T.loc[d] = row
    rf_d, _ = lib.rf_daily_series(C.index)
    P = E.simulate(T, C, rf_d, long_short=False)
    share = float((T.loc[E.START:E.END][risk_off] > 0).mean())
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    "周末比较 XLU 与 SPY 过去 20 日总回报，XLU 领先持 %s，否则持 SPY" % risk_off,
                    extra={"share_weeks_risk_off": share}, freq="D")


def r295(VAR):
    C = E.load(["DIA", "IYT", "SPY", "SHY"])
    ma = C.rolling(200).mean()
    ok = (C["DIA"] > ma["DIA"]) & (C["IYT"] > ma["IYT"]) & ma["IYT"].notna()
    days = C.index
    if VAR.endswith("b"):
        days = days[np.asarray(lib.week_end_mask(days))]
    days = in_window_dates(days)
    T = rows(days, C.columns)
    for d in days:
        row = pd.Series(0.0, index=C.columns)
        row["SPY" if ok.loc[d] else "SHY"] = 1.0
        T.loc[d] = row
    rf_d, _ = lib.rf_daily_series(C.index)
    P = E.simulate(T, C, rf_d, long_short=False)
    share = float((T.loc[E.START:E.END]["SPY"] > 0).mean())
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    "DIA 与 IYT 都在 200 日均线之上持 SPY，否则 SHY；%s检查" % ("每周末" if VAR.endswith("b") else "每日"),
                    extra={"share_days_in_spy": share}, freq="D")


def r296(VAR):
    long_only = VAR.endswith("b")
    tick = EQ + BD + CM
    C = E.load(tick)
    rf_d, _ = lib.rf_daily_series(C.index)
    me = E.month_ends(C.index)
    Cm = C.loc[me]
    rfm = pd.Series(((1 + rf_d).groupby(C.index.to_period("M")).prod() - 1).values,
                    index=C.index.to_series().groupby(C.index.to_period("M")).last().values)
    xr = Cm.pct_change(fill_method=None).sub(rfm.reindex(Cm.index), axis=0)   # 月超额收益（行 = 该月末）
    slow = xr.rolling(12, min_periods=12).mean()
    fast = xr.rolling(2, min_periods=2).mean()
    state = pd.DataFrame(index=xr.index, columns=tick, dtype=object)
    s_pos = slow >= 0; f_pos = fast >= 0
    valid = slow.notna() & fast.notna()
    state[valid & s_pos & f_pos] = "bull"; state[valid & s_pos & ~f_pos] = "corr"
    state[valid & ~s_pos & ~f_pos] = "bear"; state[valid & ~s_pos & f_pos] = "reb"
    nxt = xr.shift(-1)          # 该状态之后一个月的超额收益
    rdates = E.rebalance_dates(C.index)
    est_points = [d for i, d in enumerate(rdates) if i % 30 == 0]
    a = {}
    cur = {t: (0.5, 0.5) for t in tick}
    a_log = {}
    T = rows(rdates, tick)
    for d in rdates:
        if d in est_points:
            for t in tick:
                hist_s = state[t].loc[:d].iloc[:-1]       # 只用 d 之前已知“之后一个月”收益的状态月
                hist_r = nxt[t].loc[:d].iloc[:-1]
                out = []
                for ph, sgn in (("corr", -1), ("reb", +1)):
                    r = hist_r[hist_s == ph].dropna()
                    if len(r) < 12:
                        out.append(0.5)
                    else:
                        z = r.mean() / (2 * np.sqrt((r ** 2).mean()))
                        out.append(float(np.clip(0.5 + sgn * z, 0, 1)))
                cur[t] = tuple(out)
            a_log[str(d.date())] = {t: [round(x, 3) for x in cur[t]] for t in tick}
        pos = {}
        for t in tick:
            st = state.loc[d, t]
            if not isinstance(st, str):
                continue
            aco, are = cur[t]
            p = {"bull": 1.0, "bear": -1.0, "corr": 1 - 2 * aco, "reb": 2 * are - 1}[st]
            if long_only:
                p = max(p, 0.0)
            pos[t] = p
        row = pd.Series(0.0, index=tick)
        classes = [[t for t in g if t in pos] for g in (EQ, BD, CM)]
        classes = [g for g in classes if g]
        for g in classes:
            for t in g:
                row[t] = pos[t] / len(g) / len(classes)
        T.loc[d] = row
    P = E.simulate(T, C, rf_d, long_short=not long_only)
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, not long_only,
                    "GHM 动态速度：慢 12 月/快 2 月均值超额收益；修正/反弹仓位按历史估计的 a（每 30 个月重估）；类内等权、三类等权%s" %
                    ("；只做多" if long_only else ""),
                    extra={"a_estimates": a_log}, freq="M")


def r297(VAR):
    two = VAR.endswith("b")
    C = E.load(["SPY"])
    rf_d, _ = lib.rf_daily_series(C.index)
    px = C["SPY"]
    ma = px.rolling(200).mean()
    slow = px > ma
    fast = px / px.shift(21) - 1 > 0
    if two:
        reg = pd.Series(np.where(slow, "bull", "bear"), index=px.index)
    else:
        reg = pd.Series(np.select([slow & fast, slow & ~fast, ~slow & ~fast], ["bull", "corr", "bear"], "reb"), index=px.index)
    reg[ma.isna()] = None
    ex_next = (px.pct_change(fill_method=None) - rf_d).shift(-1)    # 第 t 天区制之后一日的超额收益
    days = in_window_dates(C.index)
    mes = set(E.month_ends(C.index))
    T = rows(days, ["SPY"])
    w = {}
    log = {}
    for d in days:
        if d in mes or not w:
            hist = pd.DataFrame({"reg": reg.loc[:d].iloc[:-1], "r": ex_next.loc[:d].iloc[:-1]}).dropna()
            q = {}
            for k, g in hist.groupby("reg"):
                q[k] = g.r.mean() / g.r.var() if len(g) > 20 else 0.0
            qmax = max(q.values())
            w = {k: float(np.clip(v / qmax, 0, 1)) if qmax > 0 else 0.0 for k, v in q.items()}
            log[str(d.date())] = {k: round(v, 3) for k, v in w.items()}
        T.loc[d, "SPY"] = w.get(reg.loc[d], 0.0)
    P = E.simulate(T, C, rf_d, long_short=False)
    # 交易次数按预注册口径（SPY 从 0 到正仓位的开仓次数）；仓位变化日数另记在 rebalances_with_change
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    "Zakamulin 区制最优仓位：%s；各区制仓位 = clip((均值/方差)/最大值, 0, 1)，扩张窗口每月末重估" %
                    ("二态（200 日均线）" if two else "四态（200 日均线 × 21 日收益）"),
                    extra={"regime_weights_by_month": log}, freq="D")


def r298(VAR):
    C = E.load(["SPY"])
    rf_d, _ = lib.rf_daily_series(C.index)
    sh = pd.read_csv(os.path.join(lib.WORK, "shiller.csv"), parse_dates=["Date"])
    sh = sh.set_index(sh.Date.dt.to_period("M"))
    dtb3 = pd.read_csv(os.path.join(lib.WORK, "rf", "DTB3.csv")); dtb3.columns = ["date", "v"]
    dtb3["date"] = pd.to_datetime(dtb3.date); dtb3["v"] = pd.to_numeric(dtb3.v, errors="coerce")
    tb = dtb3.dropna().groupby(dtb3.dropna().date.dt.to_period("M")).v.mean()
    cape = sh["PE10"].astype(float)
    term = (sh["Long Interest Rate"].astype(float) - tb).dropna()

    def pct(s, p):
        h = s.loc[:p].dropna().iloc[-240:]
        return float((h <= h.iloc[-1]).mean()) if len(h) >= 120 else np.nan

    rdates = E.rebalance_dates(C.index)
    px = C["SPY"]
    T = rows(rdates, ["SPY"])
    log = {}
    nb = 0
    for d in rdates:
        p_prev = d.to_period("M") - 1
        pc, pt = pct(cape, p_prev), pct(term, p_prev)
        boundary = (pc >= 0.9 or pc <= 0.1) or (pt >= 0.9 or pt <= 0.1)
        m12 = px.loc[d] / px.loc[:d - pd.DateOffset(months=12)].iloc[-1] - 1
        if not boundary:
            hold = m12 > 0
        else:
            hold = (0 < m12 <= 0.15) or (m12 < -0.15)
        nb += int(boundary)
        T.loc[d, "SPY"] = 1.0 if hold else 0.0
        log[str(d.date())] = {"cape_pct": round(pc, 3), "term_pct": round(pt, 3), "m12": round(float(m12), 4), "boundary": bool(boundary), "hold": bool(hold)}
    P = E.simulate(T, C, rf_d, long_short=False)
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    "12 月动量 + CAPE/期限利差 240 月分位边界（≥0.9 或 ≤0.1）反转规则；估值用上月值",
                    extra={"boundary_months": nb, "monthly_log_tail": dict(list(log.items())[-6:])}, freq="M")


def r301(VAR):
    """第三批（PRE_REGISTER_r301.md，冻结在 r294–r300 结果之后、规则照搬来源）。"""
    ew = VAR.endswith("b")
    U = ["SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ", "GLD", "SLV", "TLT", "IEF", "TIP", "LQD"]
    C = E.load(U + ["SHY"])
    sig = C[U] / C[U].rolling(200).mean() - 1
    we = np.where(np.asarray(lib.week_end_mask(C.index)))[0]
    tdays = [C.index[i + 1] for i in we if i + 1 < len(C.index)]          # 周末定信号、下一交易日收盘成交
    sigd = {C.index[i + 1]: C.index[i] for i in we if i + 1 < len(C.index)}
    tdays = in_window_dates(pd.DatetimeIndex(tdays))
    T = rows(tdays, C.columns)
    ks = []
    for d in tdays:
        s = sig.loc[sigd[d]].dropna()
        s = s[s > 0].sort_values(ascending=False).iloc[:7]
        k = len(s); ks.append(k)
        row = pd.Series(0.0, index=C.columns)
        if k:
            row[s.index] = (1.0 / 7) if ew else (k / 7.0) * s / s.sum()
        row["SHY"] = 1.0 - row[U].sum()
        T.loc[d] = row
    rf_d, _ = lib.rf_daily_series(C.index)
    P = E.simulate(T, C, rf_d, long_short=False)
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    "12 只资产类 ETF 按收盘/200 日均线−1 排序，取正的前 7，%s，空位 SHY；周末定信号、下一交易日收盘成交" %
                    ("各 1/7 等权" if ew else "按信号占比加权（总权重 k/7）"),
                    extra={"avg_k_held": float(np.mean(ks))}, freq="D")


FN = {"r301": r301, "r294": r294, "r295": r295, "r296": r296, "r297": r297, "r298": r298}

if __name__ == "__main__":
    vs = sys.argv[1:] or ["r294", "r295", "r296", "r297", "r298"]
    for v in vs:
        out = FN[v.rstrip("b")](v)
        f, h = out["full"], out["holdout"]
        print("%-6s tier=%s t=%.2f alpha=%.2f%% | holdout a=%.2f%% t=%.2f sh=%.2f | entries=%s | cost=%s" % (
            v, out["tier"], f["t_gate"], 100 * f["alpha_annual"], 100 * h["alpha_annual"], h["t_gate"],
            out["segments"]["holdout"]["sharpe"], out.get("etf_entries"), out["cost_sensitivity"]["cost_verdict"]))
