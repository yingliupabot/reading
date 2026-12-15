"""CEF discount-quintile backtest.

Mechanism: buy the quintile of closed-end funds trading at the deepest
discount to NAV (discount mean-reversion), monthly rebalance, long-only.

Point-in-time discipline:
  - Signal: CEFConnect published discount on the LAST trading day of month m
    (NAV for day m is computed after the close, published that evening).
  - Execution: trade at the CLOSE of the FIRST trading day of month m+1
    (1-day implementation lag -> no lookahead).
  - Returns: yfinance Adj Close (total return incl. distributions).

Universe: funds with CEFConnect discount history starting <= 2011-06-30 and
yfinance price history from <= 2011-06-30. Fixed universe (survivorship bias
disclosed: only currently-listed funds exist in CEFConnect).

Baseline: equal-weight buy-and-hold of the SAME universe (per spec).
Costs: 5 bps one-way on turnover (turnover via drifted weights).

Outputs: results.csv, equity.png, drawdown/turnover diagnostics, console table.
"""
import os, json, sys
import numpy as np
import pandas as pd

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work", "cef_orig", "data")
DD = os.path.join(DATA, "discount_weekly")
PX = os.path.join(DATA, "prices_daily.parquet")
COST_BPS = 0.0005
START_SIGNAL = "2011-12"   # first signal month-end
END_SIGNAL = "2026-07"     # last signal month-end (hold through 2026-08)

# ---------------- data ----------------
def load_discount_panel():
    """month-end discount per ticker -> DataFrame indexed by month-end date."""
    recs = []
    for fn in sorted(os.listdir(DD)):
        if not fn.endswith(".parquet"):
            continue
        t = fn[:-len(".parquet")]
        df = pd.read_parquet(os.path.join(DD, fn))
        df["date"] = pd.to_datetime(df["date"])
        df = df.dropna(subset=["discount"])
        if len(df) == 0:
            continue
        # sanity: API discount vs recomputed
        chk = df.dropna(subset=["nav", "price"])
        if len(chk) > 100:
            recalc = (chk["price"] - chk["nav"]) / chk["nav"] * 100
            med = (chk["discount"] - recalc).abs().median()
            if med > 1.0:
                print(f"WARN {t}: median |api_disc - recomputed| = {med:.2f}pp", flush=True)
        me = df.set_index("date").resample("M").last()
        me = me.rename(columns={"discount": t})[[t]]
        recs.append(me)
    panel = pd.concat(recs, axis=1).sort_index()
    return panel

def load_prices():
    df = pd.read_parquet(PX)
    df["date"] = pd.to_datetime(df["date"])
    return df.pivot(index="date", columns="ticker", values="adjclose").sort_index()

# ---------------- backtest ----------------
def month_range(start, end):
    return pd.period_range(start, end, freq="M")

def run(price, disc, frac=0.2, long_short=False, sig_start=START_SIGNAL, sig_end=END_SIGNAL,
        min_ok=10):
    """frac = top fraction to buy (0.2 quintile). Returns dict of series + stats."""
    sig_months = month_range(sig_start, sig_end)
    # universe: discount available at first signal month-end
    univ = disc.columns[disc.loc[:sig_months[0].end_time.normalize()].iloc[-1].notna()].tolist()
    # also require price history from the start
    px0 = price.loc[:sig_months[0].end_time.normalize()]
    univ = [t for t in univ if t in price.columns and px0[t].notna().sum() > 100]
    print(f"universe: {len(univ)} funds", flush=True)
    disc = disc[univ]; price = price[univ]

    trade_dates, rets, turns, holds, nlegs = [], [], [], [], []
    end_dates = []
    w_prev, r_prev = None, None
    prev_names = []
    for mp in sig_months:
        me = mp.end_time.normalize()
        drow = disc.loc[:me].iloc[-1]
        drow = drow.dropna()
        # trade at first trading day of next month
        nxt = mp + 1
        tdates = price.loc[(price.index >= nxt.start_time.normalize()) &
                           (price.index <= nxt.end_time.normalize())].index
        # need price on trade date for every candidate -> investable set
        if len(tdates) == 0:
            continue
        td = tdates[0]
        # next trade date (for holding-period return end)
        mp2 = mp + 2
        tdates2 = price.loc[(price.index >= mp2.start_time.normalize()) &
                            (price.index <= mp2.end_time.normalize())].index
        td_next = tdates2[0] if len(tdates2) else price.index[-1]
        # investable: discount known + price on both trade dates
        ok = [t for t in drow.index
              if t in price.columns and td in price.index and td_next in price.index
              and pd.notna(price.loc[td, t]) and pd.notna(price.loc[td_next, t])]
        if len(ok) < min_ok:
            continue
        drow = drow[ok]
        k = max(1, int(round(len(ok) * frac)))
        longs = drow.nsmallest(k).index.tolist()   # deepest discount
        wl = {t: 1.0 / k for t in longs}
        if long_short:
            shorts = drow.nlargest(k).index.tolist()  # shallowest / premium
            # dollar-neutral: +1 long / -1 short
            w = {t: 0.5 / k for t in longs}
            for t in shorts:
                w[t] = w.get(t, 0) - 0.5 / k
        else:
            w = wl
        # holding returns over [td, td_next]
        r = price.loc[td_next, list(w)] / price.loc[td, list(w)] - 1
        r = r.fillna(0)
        gross = float(sum(w[t] * r[t] for t in w))
        # turnover vs drifted previous weights (drifted over the JUST-ENDED holding
        # period [td_prev, td], i.e. using r_prev)
        if w_prev is None:
            turn = 1.0 if not long_short else 2.0
            legs = len(w)
        else:
            drift = {}
            for t, wt in w_prev.items():
                rt = float(r_prev[t]) if (r_prev is not None and t in r_prev.index) else 0.0
                drift[t] = wt * (1 + rt)
            tot = sum(abs(v) for v in drift.values()) or 1.0
            target_gross = sum(abs(v) for v in w.values())  # 1.0 long-only, 1.0 LS (0.5+0.5)
            drift = {t: v / tot * target_gross for t, v in drift.items()}
            allk = set(drift) | set(w)
            turn = 0.5 * sum(abs(w.get(t, 0) - drift.get(t, 0)) for t in allk)
            legs = sum(1 for t in allk if abs(w.get(t, 0) - drift.get(t, 0)) > 1e-9)
        net = gross - turn * COST_BPS
        trade_dates.append(td); end_dates.append(td_next)
        rets.append((gross, net)); turns.append(turn)
        holds.append(sorted(longs)); nlegs.append(legs)
        w_prev, r_prev = w, r
    idx = pd.DatetimeIndex(trade_dates)
    gross_s = pd.Series([g for g, n in rets], index=idx)
    net_s = pd.Series([n for g, n in rets], index=idx)
    eq_gross = (1 + gross_s).cumprod()
    eq_net = (1 + net_s).cumprod()
    # end_date = close of the final holding period (for baseline alignment)
    if len(trade_dates) == 0:
        raise RuntimeError("run(): zero rebalances — check universe/min_ok/data overlap")
    return {"gross": gross_s, "net": net_s, "eq_gross": eq_gross, "eq_net": eq_net,
            "turnover": pd.Series(turns, index=idx), "holds": holds,
            "n_rebalance": len(idx), "n_legs": int(sum(nlegs)),
            "universe": univ, "end_date": end_dates[-1] if end_dates else idx[-1]}

def baseline_ew_bh(price, univ, trade_dates, end_date=None):
    """Equal-weight buy-and-hold of universe, evaluated on the SAME trade-date
    grid as the strategy (buy at first trade date, hold to strategy end). No costs."""
    td = list(trade_dates)
    rets = []
    for a, b in zip(td[:-1], td[1:]):
        pa = price.loc[a, univ]; pb = price.loc[b, univ]
        valid = pa.notna() & pb.notna()
        rets.append(float((pb[valid] / pa[valid] - 1).mean()))
    # final leg: last trade date -> strategy end date (same as strategy)
    end = end_date if end_date is not None else price.index[price.index >= td[-1]][-1]
    pa = price.loc[td[-1], univ]; pb = price.loc[end, univ]
    valid = pa.notna() & pb.notna()
    rets.append(float((pb[valid] / pa[valid] - 1).mean()))
    idx = pd.DatetimeIndex(list(td[1:]) + [end])
    s = pd.Series(rets, index=idx)
    eq = (1 + s).cumprod()
    return {"monthly": s, "eq": eq, "cumret": float(eq.iloc[-1] - 1),
            "n": int(valid.sum())}

def stats(eq):
    eq = eq.iloc[:, 0] if isinstance(eq, pd.DataFrame) else eq
    rets = eq.pct_change().dropna()
    cum = float(eq.iloc[-1] - 1)
    n = len(rets)
    cagr = float(eq.iloc[-1] ** (12 / n) - 1) if n else np.nan
    sharpe = float(rets.mean() / rets.std() * np.sqrt(12)) if rets.std() else np.nan
    dd = float((eq / eq.cummax() - 1).min())
    return {"cumret": cum, "cagr": cagr, "sharpe": sharpe, "maxdd": dd, "n_months": n}

def main():
    print("loading discount panel...", flush=True)
    disc = load_discount_panel()
    print("discount panel:", disc.shape, disc.index[0].date(), "->", disc.index[-1].date(), flush=True)
    print("loading prices...", flush=True)
    price = load_prices()
    print("price panel:", price.shape, flush=True)

    out = {}
    res = run(price, disc, frac=0.2, long_short=False)
    out["strategy_longonly"] = res
    s_net, s_gross = stats(res["eq_net"]), stats(res["eq_gross"])
    bh = baseline_ew_bh(price, res["universe"], res["eq_net"].index, res["end_date"])
    s_bh = stats(bh["eq"])
    # SPY reference
    import yfinance as yf
    spy = yf.download("SPY", start="2011-01-01", end="2026-10-01", auto_adjust=False,
                      progress=False)["Adj Close"]
    if isinstance(spy, pd.DataFrame):
        spy = spy.iloc[:, 0]
    spy = spy.dropna()
    spy_m = spy.resample("M").last()
    spy_s = spy_m.pct_change().dropna()
    spy_s = spy_s.loc[bh["monthly"].index[0]:]
    spy_eq = (1 + spy_s).cumprod()
    s_spy = stats(spy_eq)

    cost_drag = s_gross["cumret"] - s_net["cumret"]
    excess = s_net["cumret"] - s_bh["cumret"]
    win = (s_net["cumret"] > s_bh["cumret"] and s_net["sharpe"] > s_bh["sharpe"]
           and excess >= 0.10)

    rows = [
        ("strategy (net, 5bps)", s_net, res["n_rebalance"], res["n_legs"]),
        ("strategy (gross)", s_gross, res["n_rebalance"], res["n_legs"]),
        ("baseline EW CEF BH", s_bh, 1, len(res["universe"])),
        ("SPY (ref)", s_spy, None, None),
    ]
    print("\n==== MAIN (quintile long-only) ====")
    print(f"sample: {res['eq_net'].index[0].date()} -> 2026-08-31 | universe {len(res['universe'])}")
    for name, s, nr, nl in rows:
        print(f"{name:24s} cum {s['cumret']*100:8.2f}%  CAGR {s['cagr']*100:6.2f}%  "
              f"Sharpe {s['sharpe']:5.2f}  maxDD {s['maxdd']*100:7.2f}%  "
              f"rebal {nr}  legs {nl}")
    print(f"\ncost drag: {cost_drag*100:.2f}pp | excess vs baseline (net): {excess*100:.2f}pp")
    print("WIN" if win else "NOT WIN", f"(need cumret&Sharpe>baseline and excess>=10pp)")

    # save
    resdir = os.path.join(DATA, "..")
    df_eq = pd.DataFrame({"strat_net": res["eq_net"], "strat_gross": res["eq_gross"]})
    df_eq.to_csv(os.path.join(resdir, "equity_monthly.csv"))
    bh["eq"].to_csv(os.path.join(resdir, "baseline_monthly.csv"))
    res["turnover"].to_csv(os.path.join(resdir, "turnover_monthly.csv"), header=["turnover"])
    meta = {"universe": res["universe"], "n_universe": len(res["universe"]),
            "strategy": {k: round(v, 4) for k, v in s_net.items()},
            "strategy_gross": {k: round(v, 4) for k, v in s_gross.items()},
            "baseline": {k: round(v, 4) for k, v in s_bh.items()},
            "spy": {k: round(v, 4) for k, v in s_spy.items()},
            "cost_drag_pp": round(cost_drag * 100, 2), "excess_pp": round(excess * 100, 2),
            "n_rebalance": res["n_rebalance"], "n_legs": res["n_legs"],
            "avg_turnover": round(float(res["turnover"].mean()), 4),
            "win": bool(win)}
    json.dump(meta, open(os.path.join(resdir, "meta.json"), "w"), indent=2)
    print("\nsaved equity_monthly.csv, baseline_monthly.csv, meta.json")

if __name__ == "__main__":
    main()
