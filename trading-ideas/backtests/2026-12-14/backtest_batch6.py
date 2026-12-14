"""Batch6 2026-12-14: macro switches r402-r405 + Goyal-Welch r406-r418.
PRE_REGISTER_batch6.md. Binary monthly switch SPY/IEF vs cash(RF), signal lag 1m."""
import io, os, urllib.request
import numpy as np, pandas as pd
from common_bt import *
from monthly_panel import panel

def fetch(url, fname):
    path = os.path.join(WORK, fname)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=90).read())
    print(fname, os.path.getsize(path))
    return path

def run_switch(num, w, asset_ret, spy_m, bear_panel, meta):
    """w: Series month-end decision weight in asset (0/1), held next month."""
    w = w[~w.index.duplicated(keep="last")].sort_index()
    months = [m + 1 for m in w.index if (m + 1) in asset_ret.index and (m + 1) >= pd.Period("2006-01", "M")]
    w = w.loc[[m - 1 for m in months]].astype(float)
    if w.nunique() <= 1:
        print(f"r{num} {meta.get('signal')} CONSTANT w={w.iloc[0]} switches=0 blocked degenerate")
        import json as _json
        _json.dump({"id": f"r{num}", "constant_weight": float(w.iloc[0]), "switches": 0},
                   open(os.path.join(HERE, f"skipped_r{num}.json"), "w"))
        return
    switches = int(w.diff().abs().sum() + (1 if w.iloc[0] > 0 else 0))
    loaded = factors.load_factors("M", cache_dir=WORK)
    fac, _ = factors.factors_for_periods([p.end_time.date() for p in months], loaded)
    rf = pd.Series(fac["RF"], index=months)
    gross = w.values * asset_ret.reindex(months).values + (1 - w.values) * rf.values
    dw = w.diff().abs().fillna(w.iloc[0]).values
    outs = {bps: pd.Series(gross - dw * bps / 10000.0, index=months) for bps in (5, 10, 20)}
    spy = spy_m.reindex(months)
    bear = bear_mask_monthly(bear_panel, [p.end_time for p in months])
    try:
        out = run_gate(outs[5], spy, freq="M", self_financing=False,
                       turnover_per_year=float(switches / (len(months) / 12)),
                       strat_by_cost={10: outs[10], 20: outs[20]}, has_short=False, bear=bear)
    except ValueError as e:
        print(f"r{num} {meta.get('signal')} DEGENERATE {e} switches={switches} blocked")
        import json as _json
        _json.dump({"id": f"r{num}", "degenerate": str(e), "switches": switches,
                    "in_market_frac": float(w.mean())},
                   open(os.path.join(HERE, f"skipped_r{num}.json"), "w"))
        return
    out = add_bear(out, outs[5], spy, bear)
    blocked = switches < 100
    print(f"r{num} {meta.get('signal')} tier={out['tier']} t={out['full']['t_gate']:.2f} "
          f"ho_alpha={out['holdout']['alpha_annual']*100:.2f}% ho_t={out['holdout']['t_gate']:.2f} "
          f"months={len(months)} switches={switches} blocked={blocked}")
    meta.update({"id": f"r{num}", "n_months": int(len(months)), "trades_legs": switches,
                 "switches": switches, "exploratory": blocked,
                 "blocked_reason": "switches<100" if blocked else None,
                 "in_market_frac": float(w.mean())})
    write_results(f"results_r{num}.json", out, meta)

def main():
    p = panel(["SPY", "IEF"])
    rets = p.pct_change(); spy_m = rets["SPY"]
    bear_panel = load_panel(["SPY"])["SPY"]

    # r402 EBP
    path = fetch("https://www.federalreserve.gov/econres/notes/feds-notes/ebp_csv.csv", "ebp.csv")
    d = pd.read_csv(path); print("EBP cols", list(d.columns), len(d))
    d["date"] = pd.to_datetime(d.iloc[:, 0])
    ebp = d.set_index(d["date"].dt.to_period("M"))["ebp"].sort_index()
    print("EBP", ebp.index[0], ebp.index[-1])
    run_switch(402, (ebp.shift(0) <= 0).astype(float), spy_m, spy_m, bear_panel,
               {"signal": "EBP<=0 -> SPY", "source_file": "ebp_csv.csv"})
    # note: w index = signal month, held next month => 1m lag built in

    # r403 Cochrane-Piazzesi
    path = fetch("https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv", "gsw.csv")
    raw = open(path).read().splitlines()
    hdr = [i for i, l in enumerate(raw) if l.startswith("Date,")][0]
    d = pd.read_csv(io.StringIO("\n".join(raw[hdr:])))
    d["Date"] = pd.to_datetime(d["Date"], errors="coerce"); d = d.dropna(subset=["Date"])
    # yields in percent units (CP original weights)
    y = {n: d.groupby(d["Date"].dt.to_period("M"))[f"SVENY0{n}"].last() for n in range(1, 6)}
    f = {n: n * y[n] - (n - 1) * y[n - 1] for n in range(2, 6)}
    cp = -3.24 - 2.14 * y[1] + 0.81 * f[2] + 3.00 * f[3] + 0.80 * f[4] - 2.08 * f[5]
    cp = cp.dropna(); print("CP", cp.index[0], cp.index[-1], len(cp))
    run_switch(403, (cp > 0).astype(float), rets["IEF"], spy_m, bear_panel,
               {"signal": "CP>0 -> IEF", "source_file": "feds200628.csv GSW"})

    # r404 HKM
    path = fetch("https://zhiguohe.net/wp-content/uploads/2025/07/He_Kelly_Manela_Factors_monthly_250627.csv", "hkm.csv")
    d = pd.read_csv(path); print("HKM cols", list(d.columns), len(d))
    d["period"] = pd.PeriodIndex(d.iloc[:, 0].astype(str), freq="M")
    icr = d.set_index("period")["intermediary_capital_ratio"].sort_index()
    print("ICR", icr.index[0], icr.index[-1])
    run_switch(404, (icr.diff(3) > 0).astype(float), spy_m, spy_m, bear_panel,
               {"signal": "ICR 3m change>0 -> SPY", "source_file": "He_Kelly_Manela monthly csv"})

    # r405 ADS
    path = fetch("https://www.philadelphiafed.org/-/media/frbp/assets/surveys-and-data/ads/ads_index_most_current_vintage.xlsx",
                 "ads.xlsx")
    try:
        d = pd.read_excel(path, header=None)
        print("ADS raw", d.shape, d.head(3).to_string())
        # find date-like first col
        d[0] = pd.to_datetime(d[0].astype(str).str.replace(":", "-"), errors="coerce")
        d = d.dropna(subset=[0])
        ads = d.groupby(d[0].dt.to_period("M"))[1].last().sort_index()
        ads = pd.to_numeric(ads, errors="coerce").dropna()
        print("ADS", ads.index[0], ads.index[-1], len(ads))
        run_switch(405, (ads > 0).astype(float), spy_m, spy_m, bear_panel,
                   {"signal": "ADS>0 -> SPY", "source_file": "ADS most current vintage xlsx"})
    except Exception as e:
        print("ADS failed", repr(e))

    # r406-r418 Goyal-Welch
    path = fetch("https://docs.google.com/spreadsheets/d/1qwpl2R_DNujpU5YUkk8lacP1tTeMb9iJ/export?format=csv", "gw.csv")
    d = pd.read_csv(path); print("GW cols", list(d.columns), len(d))
    d["period"] = pd.PeriodIndex(d["yyyymm"].astype(str), freq="M")
    d = d.set_index("period").sort_index()
    for c in d.columns: d[c] = pd.to_numeric(d[c].astype(str).str.replace(",", ""), errors="coerce")
    print("GW", d.index[0], d.index[-1])
    vars_ = [
        ("log_dp", np.log(d["D12"] / d["Index"]), +1),
        ("log_ep", np.log(d["E12"] / d["Index"]), +1),
        ("bm", d["b/m"], +1),
        ("dfy", d["BAA"] - d["AAA"], +1),
        ("tms", d["lty"] - d["tbl"], +1),
        ("dfr", d["corpr"] - d["ltr"], +1),
        ("svar", d["svar"], +1),
        ("tbl", d["tbl"], -1),
        ("lty", d["lty"], -1),
        ("ntis", d["ntis"], -1),
        ("infl", d["infl"], -1),
        ("log_de", np.log(d["D12"] / d["E12"]), -1),
        ("Rfree", d["Rfree"], -1),
    ]
    for i, (name, s, sign) in enumerate(vars_):
        s = pd.to_numeric(s, errors="coerce")
        med = s.expanding(min_periods=120).median()
        w = ((s - med) * sign > 0).astype(float)
        w[s.isna() | med.isna()] = np.nan
        w = w.dropna().loc[:"2025-11"]
        run_switch(406 + i, w, spy_m, spy_m, bear_panel,
                   {"signal": f"GW {name} expanding-median gate", "source_file": "Goyal-Welch-Zafirov sheet"})

if __name__ == "__main__":
    main()
