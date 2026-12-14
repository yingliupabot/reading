"""Batch1 2026-12-14: r339/r340 Stambaugh-Yuan MGMT/PERF daily official series;
r344 EPU monthly timing exploratory (blocked, switches<100). PRE_REGISTER_batch1.md."""
import os, urllib.request
import numpy as np, pandas as pd
from common_bt import *

def fetch_m4d():
    path = os.path.join(WORK, "M4d.csv")
    if not os.path.exists(path):
        url = "https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/M4d.csv"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    df = pd.read_csv(path, parse_dates=["DATE"]).set_index("DATE").sort_index()
    print("M4d", df.shape, df.index[0].date(), df.index[-1].date(), list(df.columns))
    return df

def main():
    panel = load_panel(["SPY"])
    spy_d = panel["SPY"].pct_change()
    m4 = fetch_m4d()
    for num, col in ((339, "MGMT"), (340, "PERF")):
        s = m4[col].loc["2006-01-01":"2016-12-31"].copy()
        spy = spy_d.reindex(s.index)
        ok = spy.notna() & s.notna()
        s, spy = s[ok], spy[ok]
        print(col, len(s), s.index[0].date(), s.index[-1].date())
        assert len(s) > 2500
        bear = bear_mask_daily(panel["SPY"], s.index)
        outs = {}
        for bps, drag_m in ((5, 0.0010), (10, 0.0020), (20, 0.0040)):
            outs[bps] = s - drag_m / 21.0 - 0.005 / 252.0
        out = run_gate(outs[5], spy, freq="D", self_financing=True,
                       turnover_per_year=24.0,
                       strat_by_cost={10: outs[10], 20: outs[20]},
                       has_short=True, bear=bear)
        out = add_bear(out, outs[5], spy, bear)
        print(f"r{num} {col}"); summarize(out)
        write_results(f"results_r{num}.json", out,
                      {"id": f"r{num}", "factor": col, "n_days": int(len(s)),
                       "trades_legs": 264, "source_file": "M4d.csv (Wharton SY official daily)",
                       "data_end": "2016-12-30 (discontinued)"})

    # r344 EPU exploratory (blocked: switches < 100)
    path = os.path.join(WORK, "epu.xlsx")
    if not os.path.exists(path):
        url = "https://www.policyuncertainty.com/media/US_Policy_Uncertainty_Data.xlsx"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    df = pd.read_excel(path, sheet_name="Main News Index").dropna(subset=["Month"])
    df["date"] = pd.to_datetime(dict(year=df.Year.astype(int), month=df.Month.astype(int), day=1))
    epu = df.set_index("date")["News_Based_Policy_Uncert_Index"].sort_index()
    epu.index = epu.index.to_period("M")
    print("EPU", len(epu), epu.index[0], epu.index[-1])
    sig_lag = epu.shift(1)
    med = sig_lag.rolling(60).median()
    w = (sig_lag > med).astype(float)  # weight for month t decided by EPU t-1
    spy_m = to_monthly(spy_d)
    months = spy_m.index[(spy_m.index >= pd.Period("2006-01", "M")) &
                         (spy_m.index <= pd.Period("2026-11", "M"))]
    w = w.reindex(months).fillna(0.0)
    spy = spy_m.reindex(months)
    switches = int(w.diff().abs().sum())
    print("r344 months", len(months), "in-market frac %.2f" % w.mean(), "switches", switches)
    rf_m = rf_series(panel.index)
    rf_month = to_monthly(rf_m).reindex(months).fillna(0.0)
    outs = {}
    for bps in (5, 10, 20):
        cost = w.diff().abs().fillna(w.iloc[0]) * bps / 10000.0
        outs[bps] = w * spy + (1 - w) * rf_month.values - cost.values
        outs[bps] = pd.Series(outs[bps], index=months)
    bear = bear_mask_monthly(panel["SPY"], [p.end_time for p in months])
    out = run_gate(outs[5], spy, freq="M", self_financing=False,
                   turnover_per_year=float(switches / (len(months) / 12)),
                   strat_by_cost={10: outs[10], 20: outs[20]},
                   has_short=False, bear=bear)
    out = add_bear(out, outs[5], spy, bear)
    print("r344 EPU exploratory (blocked)"); summarize(out)
    write_results("results_r344.json", out,
                  {"id": "r344", "exploratory": True, "blocked_reason": "switches<100",
                   "switches": switches, "n_months": int(len(months)),
                   "in_market_frac": float(w.mean())})

if __name__ == "__main__":
    main()
