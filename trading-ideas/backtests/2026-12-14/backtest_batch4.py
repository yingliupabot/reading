"""Batch4 2026-12-14: B/D strong candidates r358-r368 monthly ETF rotations.
PRE_REGISTER_batch4.md. Weights decided month-end, held next month."""
import os, urllib.request
import numpy as np, pandas as pd
from common_bt import *
from monthly_panel import panel

def run_monthly(num, weights, rets, spy_m, meta_extra=None):
    """weights: DataFrame month-end decision weights (cols tickers + CASH),
    held next month. rets: monthly returns panel. Returns gate out."""
    w = weights.dropna(how="all")
    months = [m + 1 for m in w.index if (m + 1) in rets.index and (m + 1) in spy_m.index and (m + 1) >= pd.Period("2006-01", "M")]
    w = w.loc[[m - 1 for m in months]]
    R = rets.reindex(months)
    rf_m = None
    outs, legs, turnover = {}, 0, 0.0
    # RF monthly from factors cache via gate run: approximate cash with rf series
    loaded = factors.load_factors("M", cache_dir=WORK)
    dates = [p.end_time.date() for p in months]
    fac, _ = factors.factors_for_periods(dates, loaded)
    rf_m = pd.Series(fac["RF"], index=months)
    dw_all = w.diff().abs()
    dw_all.iloc[0] = w.iloc[0].abs()
    trade_cols = [c for c in w.columns if c != "CASH"]
    legs = int((dw_all[trade_cols] > 0.01).sum().sum())
    turnover = float(dw_all[trade_cols].sum().sum() / (len(months) / 12))
    gross = pd.Series(0.0, index=months)
    for c in w.columns:
        if c == "CASH":
            gross = gross + w[c].values * rf_m.values
        else:
            gross = gross + w[c].values * R[c].fillna(0).values
    cost_unit = dw_all[trade_cols].sum(axis=1).values
    for bps in (5, 10, 20):
        outs[bps] = pd.Series(gross.values - cost_unit * bps / 10000.0, index=months)
    spy = spy_m.reindex(months)
    panel_spy = load_panel(["SPY"])["SPY"]
    bear = bear_mask_monthly(panel_spy, [p.end_time for p in months])
    out = run_gate(outs[5], spy, freq="M", self_financing=False,
                   turnover_per_year=turnover,
                   strat_by_cost={10: outs[10], 20: outs[20]},
                   has_short=False, bear=bear)
    out = add_bear(out, outs[5], spy, bear)
    print(f"r{num} months={len(months)} {months[0]}->{months[-1]} legs={legs} turn/yr={turnover:.2f}")
    summarize(out)
    meta = {"id": f"r{num}", "n_months": int(len(months)), "trades_legs": legs}
    if meta_extra: meta.update(meta_extra)
    write_results(f"results_r{num}.json", out, meta)
    return out

def topk_weights(score, k, cash_col=False):
    w = pd.DataFrame(0.0, index=score.index, columns=list(score.columns) + (["CASH"] if cash_col else []))
    for m in score.index:
        s = score.loc[m].dropna()
        if len(s) < k: continue
        top = s.nlargest(k).index
        w.loc[m, top] = 1.0 / k
    return w[w.sum(axis=1) > 0]

def main():
    tickers = ["SPY","IWB","IJR","EFA","VWO","VNQ","DBC","IAU","TLT","SHV","VTV","VUG","IJS","IJT",
               "IEF","LQD","AGG","XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY","VEU","BIL",
               "QQQ","EEM","GLD","UUP","MDY","IEV","XLV","TIP","SHY"]
    tickers = sorted(set(tickers))
    p = panel(tickers)
    rets = p.pct_change()
    spy_m = rets["SPY"]
    print("panel", p.shape, p.index[0], p.index[-1])
    for t in tickers:
        s = p[t].dropna(); print(" ", t, s.index[0], s.index[-1], len(s))

    def cumret(cols, n):
        return (p[cols] / p[cols].shift(n) - 1)
    def score13612(cols):
        return sum(cumret(cols, n) for n in (1, 3, 6, 12)) / 4

    # r358 Mama Bear: 9 assets, 5m return top3
    cols = ["IWB","IJR","EFA","VWO","VNQ","DBC","IAU","TLT","SHV"]
    run_monthly(358, topk_weights(cumret(cols, 5), 3), rets, spy_m)
    # r359 Papa Bear: 13 assets, 1/3/6/12 avg top3
    cols = ["VTV","VUG","IJS","IJT","EFA","VWO","VNQ","DBC","IAU","TLT","IEF","LQD","AGG"]
    run_monthly(359, topk_weights(score13612(cols), 3), rets, spy_m)
    # r360 Faber sector RS: 9 SPDR top3 by 1/3/6/12, SPY<10m MA -> cash
    cols = ["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]
    w = topk_weights(score13612(cols), 3, cash_col=True)
    ma10 = p["SPY"].rolling(10).mean()
    for m in w.index:
        if p["SPY"].loc[m] < ma10.loc[m]:
            w.loc[m, :] = 0.0; w.loc[m, "CASH"] = 1.0
    run_monthly(360, w, rets, spy_m)
    # r361 Diversified Dual Momentum: 7 sleeves lookback 6-12
    sleeves = []
    for lb in range(6, 13):
        r_spy = p["SPY"] / p["SPY"].shift(lb) - 1
        r_bil = p["BIL"] / p["BIL"].shift(lb) - 1
        r_veu = p["VEU"] / p["VEU"].shift(lb) - 1
        w = pd.DataFrame(0.0, index=p.index, columns=["SPY","VEU","AGG"])
        ok = r_spy.notna() & r_bil.notna() & r_veu.notna()
        risk = ok & (r_spy > r_bil)
        w.loc[risk & (r_spy >= r_veu), "SPY"] = 1.0
        w.loc[risk & (r_spy < r_veu), "VEU"] = 1.0
        w.loc[ok & ~risk, "AGG"] = 1.0
        sleeves.append(w)
    w = sum(sleeves) / 7.0
    w = w[w.sum(axis=1) > 0.99]
    run_monthly(361, w, rets, spy_m)
    # r362 QSF: 5 assets 3m all positive -> best, else IEF
    cols = ["SPY","QQQ","EFA","EEM","TLT"]
    r3 = cumret(cols, 3)
    w = pd.DataFrame(0.0, index=p.index, columns=cols + ["IEF"])
    for m in r3.index:
        s = r3.loc[m]
        if s.isna().any(): continue
        if (s > 0).all(): w.loc[m, s.idxmax()] = 1.0
        else: w.loc[m, "IEF"] = 1.0
    run_monthly(362, w[w.sum(axis=1) > 0], rets, spy_m)
    # r363 Three-Way: SPY/TLT/GLD 3m MA > 10m MA equal weight else cash
    cols = ["SPY","TLT","GLD"]
    w = pd.DataFrame(0.0, index=p.index, columns=cols + ["CASH"])
    for c in cols:
        ma3, ma10c = p[c].rolling(3).mean(), p[c].rolling(10).mean()
        w[c] = ((ma3 > ma10c) & ma10c.notna()).astype(float)
    n = w[cols].sum(axis=1)
    for c in cols: w[c] = np.where(n > 0, w[c] / n.replace(0, np.nan), 0.0)
    w["CASH"] = np.where(n == 0, 1.0, 0.0)
    w = w.loc[p["GLD"].dropna().index[10]:]
    run_monthly(363, w, rets, spy_m)
    # r364 Defense First
    cols = ["TLT","GLD","DBC","UUP"]
    sc = score13612(cols + ["BIL"])
    w = pd.DataFrame(0.0, index=p.index, columns=cols + ["SPY"])
    slots = [0.4, 0.3, 0.2, 0.1]
    for m in sc.index:
        s = sc.loc[m]
        if s.isna().any(): continue
        ranked = s[cols].sort_values(ascending=False)
        for (c, _), slot in zip(ranked.items(), slots):
            if s[c] < s["BIL"]: w.loc[m, "SPY"] += slot
            else: w.loc[m, c] += slot
    run_monthly(364, w[w.sum(axis=1) > 0], rets, spy_m)
    # r365 Faber 12m high switch: 5 slots 20%, within 5% of 12m high else IEF
    cols = ["SPY","EFA","VNQ","GLD","DBC"]
    w = pd.DataFrame(0.0, index=p.index, columns=cols + ["IEF"])
    for c in cols:
        hi = p[c].rolling(12).max()
        hold = (p[c] >= 0.95 * hi) & hi.notna()
        w[c] = np.where(hold, 0.2, 0.0)
        w["IEF"] += np.where(hi.notna() & ~hold, 0.2, 0.0)
    w = w[w.sum(axis=1) > 0.99]
    run_monthly(365, w, rets, spy_m)
    # r366/r367 EAA golden defensive/offensive N=7
    cols = ["MDY","IEV","EEM","QQQ","XLV","IEF","TLT"]
    r_i = score13612(cols)
    ew = rets[cols].mean(axis=1)
    corr = pd.DataFrame({c: rets[c].rolling(12).corr(ew) for c in cols})
    for num, offensive in ((366, False), (367, True)):
        w = pd.DataFrame(0.0, index=p.index, columns=cols)
        for m in r_i.index:
            r, c = r_i.loc[m], corr.loc[m]
            if r.isna().any() or c.isna().any(): continue
            if offensive: z = np.where(r > 0, (1 - c) * r ** 2, 0.0)
            else: z = np.where(r > 0, np.sqrt(np.maximum((1 - c) * r, 0)), 0.0)
            z = pd.Series(z, index=cols)
            n_neg = int((r.drop(labels=["IEF"]) <= 0).sum())
            cp = n_neg / 7.0
            top = z.nlargest(3)
            if top.sum() <= 0:
                w.loc[m, "IEF"] = 1.0
            else:
                for t, zv in top.items():
                    if zv > 0: w.loc[m, t] += (1 - cp) * zv / top.sum()
                w.loc[m, "IEF"] += cp
        run_monthly(num, w[w.sum(axis=1) > 0.99], rets, spy_m)
    # r368 Elm valuation only
    run_elm(rets, spy_m)

def run_elm(rets, spy_m):
    # CAPE from datahub Shiller monthly; DFII10 from FRED fredgraph
    cape_path = os.path.join(WORK, "shiller_cape.csv")
    if not os.path.exists(cape_path):
        url = "https://datahub.io/core/s-and-p-500/r/data.csv"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(cape_path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    df = pd.read_csv(cape_path)
    print("shiller cols", list(df.columns), len(df))
    df["date"] = pd.to_datetime(df.iloc[:, 0])
    cape = df.set_index(df["date"].dt.to_period("M"))["PE10"].sort_index()
    cape = cape[cape > 0]
    print("CAPE", cape.index[0], cape.index[-1], len(cape))
    dfii_path = os.path.join(WORK, "dfii10.csv")
    if not os.path.exists(dfii_path):
        url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII10"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(dfii_path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    d = pd.read_csv(dfii_path)
    d.columns = ["date", "v"]; d["date"] = pd.to_datetime(d["date"], errors="coerce")
    d = d.dropna(); d["v"] = pd.to_numeric(d["v"], errors="coerce"); d = d.dropna()
    real10 = d.groupby(d["date"].dt.to_period("M"))["v"].last() / 100.0
    print("DFII10", real10.index[0], real10.index[-1], len(real10))
    # month-end decision: CAPE lagged 3 months (quarter-end availability approx), DFII10 current month-end
    eey = 1.0 / cape.shift(3) - real10
    w_spy = (eey / (2 * 0.182)).clip(0, 1)
    w = pd.DataFrame({"SPY": w_spy, "TIP": 1 - w_spy}).dropna()
    w = w.loc["2005-12":"2026-10"]
    run_monthly(368, w, rets, spy_m, {"cape_lag_months": 3})

if __name__ == "__main__":
    main()
