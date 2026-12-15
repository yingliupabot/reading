"""r5-cef-discount-quintile 旧门 win 复核（PRE_REGISTER_r5-cef-discount-quintile.md）。
规则照原始 scripts/backtest.py（本目录 orig_cef_backtest.py 是其原样拷贝，只改了数据路径）的 run()。
(a) 旧窗口：原始数据 + 原始成本口径，复现发布数字。
(b) 判定：信号月 2005-12…2026-08，新下载 Yahoo Adj Close，成本 = bps × Σ|Δw|（两边都算）。"""
import json, sys
import numpy as np, pandas as pd
from lib_recheck import *
import orig_cef_backtest as ob

def run2(price, disc, sig_start, sig_end, frac=0.2, min_ok=10, univ=None):
    """与 ob.run() 同逻辑（纯多头），多返回：每期期末日、每期 Σ|Δw|（=2×原 turn；首期 1.0）。"""
    sig_months = pd.period_range(sig_start, sig_end, freq="M")
    if univ is None:
        univ = disc.columns[disc.loc[:sig_months[0].end_time.normalize()].iloc[-1].notna()].tolist()
        px0 = price.loc[:sig_months[0].end_time.normalize()]
        univ = [t for t in univ if t in price.columns and px0[t].notna().sum() > 100]
    disc = disc[univ]; price = price[univ]
    rows = []; w_prev = r_prev = None
    for mp in sig_months:
        me = mp.end_time.normalize()
        drow = disc.loc[:me].iloc[-1].dropna()
        t1 = price.index[(price.index >= (mp + 1).start_time.normalize()) & (price.index <= (mp + 1).end_time.normalize())]
        if len(t1) == 0: continue
        td = t1[0]
        t2 = price.index[(price.index >= (mp + 2).start_time.normalize()) & (price.index <= (mp + 2).end_time.normalize())]
        td_next = t2[0] if len(t2) else price.index[-1]
        pa, pb = price.loc[td], price.loc[td_next]
        ok = [t for t in drow.index if pd.notna(pa[t]) and pd.notna(pb[t])]
        if len(ok) < min_ok: continue
        k = max(1, int(round(len(ok) * frac)))
        longs = drow[ok].nsmallest(k).index.tolist()
        w = pd.Series(1.0 / k, index=longs)
        r = pb[longs] / pa[longs] - 1
        gross = float((w * r).sum())
        if w_prev is None:
            dw = 1.0; legs = k
        else:
            drift = w_prev * (1 + r_prev); drift = drift / drift.abs().sum()
            allk = drift.index.union(w.index)
            d = (w.reindex(allk).fillna(0) - drift.reindex(allk).fillna(0)).abs()
            dw = float(d.sum()); legs = int((d > 1e-9).sum())
        rows.append((td, td_next, gross, dw, legs, len(ok), k))
        w_prev, r_prev = w, r
    df = pd.DataFrame(rows, columns=["td", "td_next", "gross", "dw", "legs", "n_ok", "k"])
    return df, univ

def ew_bh(price, univ, df):
    return np.array([float((price.loc[b, univ] / price.loc[a, univ] - 1).dropna().mean()) for a, b in zip(df.td, df.td_next)])

def main():
    disc = ob.load_discount_panel()
    res = {}
    # ---------- (a) 旧窗口复现：原脚本 + 原数据 ----------
    p_old = ob.load_prices()
    r0 = ob.run(p_old, disc, frac=0.2)
    s_net = ob.stats(r0["eq_net"]); bh = ob.baseline_ew_bh(p_old, r0["universe"], r0["eq_net"].index, r0["end_date"]); s_bh = ob.stats(bh["eq"])
    res["old_window_original_script_original_data"] = {"strategy": s_net, "baseline": s_bh, "n_rebalance": r0["n_rebalance"], "n_legs": r0["n_legs"],
        "n_universe": len(r0["universe"]), "published": {"cumret": 5.4863, "sharpe": 0.9884, "maxdd": -0.2673, "baseline_cumret": 1.9255, "n_rebalance": 176}}
    print("OLD repro:", s_net, "| baseline", s_bh, "| rebal", r0["n_rebalance"], "legs", r0["n_legs"], "univ", len(r0["universe"]))
    # ---------- (b) 新数据 ----------
    px = load_px("px_cef.csv"); etf = load_px()
    spy_d = etf["SPY"].dropna()
    # (b0) 旧窗口，新下载价格，原 universe 规则，两种成本口径
    d0, u0 = run2(px, disc, "2011-12", "2026-07")
    for name, c in (("orig_cost_half_turnover_5bps", d0.gross - 0.5 * d0.dw * 5e-4), ("gate_cost_5bps", d0.gross - d0.dw * 5e-4)):
        eq = (1 + c).cumprod()
        res.setdefault("old_window_fresh_prices", {})[name] = {"cumret": float(eq.iloc[-1] - 1), "sharpe_all_periods": float(gate.sharpe(c.values, 12)),
            "sharpe_orig_convention_drop_first": float(c.iloc[1:].mean() / c.iloc[1:].std() * np.sqrt(12)), "maxdd": float((eq / eq.cummax() - 1).min()), "n": len(c), "n_universe": len(u0)}
    spy0 = (spy_d.reindex(d0.td_next).values / spy_d.reindex(d0.td).values - 1)
    res["old_window_fresh_prices"]["spy_same_grid"] = {"cumret": float(np.prod(1 + spy0) - 1), "sharpe": float(gate.sharpe(spy0, 12))}
    res["old_window_fresh_prices"]["baseline_ew_bh_cumret_rebalanced_monthly"] = float(np.prod(1 + ew_bh(px, u0, d0)) - 1)
    print("OLD fresh:", res["old_window_fresh_prices"])
    # (b1) 判定：2005-12 … 2026-08
    df, univ = run2(px, disc, "2005-12", "2026-08")
    n = len(df); split = int(n * 0.7)
    print("EXT n", n, "univ", len(univ), "first", df.td.iloc[0].date(), "last end", df.td_next.iloc[-1].date(), "split", split, df.td.iloc[split].date(),
          "n_ok min/med", df.n_ok.min(), df.n_ok.median(), "skipped months", 249 - n)
    by_cost = {b: (df.gross - df.dw * b / 1e4).values for b in (5, 10, 20, 30, 50)}
    spy = spy_d.reindex(df.td_next).values / spy_d.reindex(df.td).values - 1
    ends = [d.date() for d in df.td_next]
    rfd, src = rf_daily_dict()
    first_days = (df.td_next.iloc[0] - df.td.iloc[0]).days
    rf, filled = gate.rf_for_periods(ends, rfd, first_period_days=first_days)
    # FF 月度因子：按持有期主体所在的月份（执行日所在月）对齐
    fac, ffill = ff_monthly([pd.Period(d, "M").end_time.date() for d in df.td])
    fac = dict(fac); fac["RF"] = rf
    grid = pd.DatetimeIndex([df.td.iloc[0]] + list(df.td_next))
    lvl = spy_d.reindex(grid); bear = ((lvl / lvl.cummax() - 1) <= -0.20).values[1:]
    yrs = n / 12
    meta = {"id": "r5-cef-discount-quintile", "n_universe": len(univ), "signal_months": "2005-12..2026-08", "first_trade": str(df.td.iloc[0].date()),
            "last_period_end": str(df.td_next.iloc[-1].date()), "n_ok_min": int(df.n_ok.min()), "n_ok_median": float(df.n_ok.median()),
            "k_median": float(df.k.median()), "avg_one_way_turnover_per_month": float(0.5 * df.dw.iloc[1:].mean()),
            "ff_alignment": "FF monthly factors of the calendar month containing the trade date (holding period ≈ that month, shifted 1 trading day); RF compounded exactly over the holding period",
            "survivorship": "universe = funds listed on CEFConnect as of 2026-09; delisted/merged funds missing",
            "discount_data": "CEFConnect weekly, downloaded 2026-09 (cannot refresh: endpoint blocked on 2026-12-14)",
            "prices": "Yahoo Adj Close via yfinance 2026-12-14; missing tickers IAE, IHD",
            "ew_bh_same_universe_cum_gross": float(np.prod(1 + ew_bh(px, univ, df)) - 1)}
    out = run_gate(by_cost, spy, rf, ends, 12, split, bear, fac, filled, src, float(df.dw.sum() / yrs), int(df.legs.sum()), meta,
                   "results_r5-cef-discount-quintile.json")
    json.dump(res, open("results_r5-cef-discount-quintile_oldwindow.json", "w"), indent=1, ensure_ascii=False, default=str)
    o = df.copy(); o["net5"] = by_cost[5]; o["spy"] = spy; o["rf"] = rf; o["spy_bear_segment"] = bear; o.to_csv("_work/series_cef.csv", index=False)
    # 旧窗口上直接走门（只报告）：
    rf0, f0 = gate.rf_for_periods([d.date() for d in d0.td_next], rfd, first_period_days=(d0.td_next.iloc[0] - d0.td.iloc[0]).days)
    oo = gate.evaluate((d0.gross - d0.dw * 5e-4).values, spy0, rf0, int(len(d0) * 0.7), periods_per_year=12, n_eff=N_EFF, sensitivity=False)
    print("OLD window through gate (report only): tier", oo["tier"], "t", oo["full"]["t_gate"], "alpha", oo["full"]["alpha_annual"], "beta", oo["full"]["beta"], "holdout t", oo["holdout"]["t_gate"])
    res["old_window_through_current_gate_report_only"] = {"tier": oo["tier"], "t_gate": oo["full"]["t_gate"], "t_ols": oo["full"]["t_ols"], "t_nw": oo["full"]["t_nw"],
        "alpha_annual": oo["full"]["alpha_annual"], "beta": oo["full"]["beta"], "holdout_t": oo["holdout"]["t_gate"], "holdout_alpha_annual": oo["holdout"]["alpha_annual"]}
    json.dump(res, open("results_r5-cef-discount-quintile_oldwindow.json", "w"), indent=1, ensure_ascii=False, default=str)

if __name__ == "__main__":
    main()
