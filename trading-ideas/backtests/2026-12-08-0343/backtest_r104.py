"""r104 Adaptive Asset Allocation (Butler et al. 2012, quant-100 row 059).
See PRE_REGISTER_r104.md. Monthly returns, gate via shared gate.py."""
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_backtest import load_panel, run_gate, write_results, WORK
import gate as gate_mod

TICKERS = ["SPY", "IWM", "EFA", "EEM", "VNQ", "IEF", "TLT", "LQD", "DBC", "GLD"]
COST = 0.0005

def main():
    panel = load_panel(TICKERS, "2007-01-01", "2026-12-01", "panel_aaa_10etf.csv")
    panel = panel.dropna(how="all")
    for t in TICKERS:
        s = panel[t].dropna()
        print(t, "rows:", len(s), "first:", s.index[0].date(), "last:", s.index[-1].date())
    rets = panel.pct_change()
    # month-end rebalance dates: last trading day of each month, Jan 2008 .. Oct 2026
    month_ends = panel.resample("ME").last().index
    month_ends = [d for d in month_ends if pd.Timestamp("2008-01-01") <= d <= pd.Timestamp("2026-10-31")]
    print("rebalances:", len(month_ends), month_ends[0].date(), "->", month_ends[-1].date())

    # daily strategy returns + weights
    daily_strat = pd.Series(0.0, index=panel.index)
    weights_log = {}
    prev_w = pd.Series(0.0, index=TICKERS)
    for me in month_ends:
        sub = panel.loc[:me]
        # eligibility: 126+ closes
        elig = [t for t in TICKERS if sub[t].dropna().shape[0] >= 127]
        ret126 = {t: sub[t].iloc[-1] / sub[t].iloc[-127] - 1.0 for t in elig}
        top5 = sorted(ret126, key=ret126.get, reverse=True)[:5]
        r60 = rets.loc[:me].tail(60)
        corr = r60[top5].corr().values
        vol = r60[top5].std(ddof=1).values * np.sqrt(252)
        C = corr * np.outer(vol, vol)
        try:
            w_raw = np.linalg.inv(C) @ np.ones(len(top5))
        except np.linalg.LinAlgError:
            w_raw = np.linalg.pinv(C) @ np.ones(len(top5))
        w_raw = np.clip(w_raw, 0, None)
        if w_raw.sum() <= 0:
            w = pd.Series(0.0, index=TICKERS)
        else:
            w = pd.Series(0.0, index=TICKERS)
            w[top5] = w_raw / w_raw.sum()
        weights_log[me] = w
        # apply from next trading day until next month-end
        nxt = panel.index[panel.index > me]
        nxt_end = month_ends[month_ends.index(me) + 1] if month_ends.index(me) + 1 < len(month_ends) else panel.index[-1]
        days = panel.index[(panel.index > me) & (panel.index <= nxt_end)]
        if len(days) == 0:
            continue
        cost = COST * np.abs(w - prev_w).sum()
        r = (rets.loc[days, TICKERS] * w.values).sum(axis=1)
        r.iloc[0] -= cost
        daily_strat.loc[days] = r.values
        prev_w = w
    # monthly returns Feb 2008 .. Nov 2026
    strat_m = (1 + daily_strat).resample("ME").prod() - 1
    spy_m = (1 + rets["SPY"]).resample("ME").prod() - 1
    months = pd.period_range("2008-02", "2026-11", freq="M")
    strat_m = strat_m.reindex([pd.Timestamp(m.year, m.month, 1) + pd.offsets.MonthEnd(0) for m in months])
    # align: resample ME index is month-end timestamps; rebuild cleanly
    strat_m.index = [p.to_timestamp() + pd.offsets.MonthEnd(0) for p in strat_m.index.to_period("M")]
    spy_m.index = [p.to_timestamp() + pd.offsets.MonthEnd(0) for p in spy_m.index.to_period("M")]
    strat_m = strat_m.loc[[pd.Timestamp(m.year, m.month, 1) + pd.offsets.MonthEnd(0) for m in months]]
    spy_m = spy_m.loc[[pd.Timestamp(m.year, m.month, 1) + pd.offsets.MonthEnd(0) for m in months]]
    assert len(strat_m) == 226 and strat_m.notna().all(), (len(strat_m), strat_m.isna().sum())
    dates = [d.date() for d in strat_m.index]
    s = strat_m.values.astype(float)
    b = spy_m.values.astype(float)
    n = len(s)
    split = int(0.8 * n)
    print(f"N={n} months {dates[0]}->{dates[-1]} split idx {split} date {dates[split]}")
    # bear mask: month-end SPY close >=20% below trailing daily peak
    spy_close = panel["SPY"]
    peak = spy_close.cummax()
    dd = spy_close / peak - 1.0
    bear = np.array([(dd.loc[:d].iloc[-1] <= -0.20) for d in strat_m.index])
    print("bear months:", int(bear.sum()))
    out = run_gate(s, b, dates, split, bear_mask=bear, periods_per_year=12)
    out["strategy"] = "r104 Adaptive Asset Allocation (Butler et al. 2012)"
    out["published"] = {"cagr": 0.104, "vol": 0.095, "sharpe": 0.94, "sortino": 1.33,
                        "max_dd": -0.18, "spy_sharpe": 0.55, "is_sharpe": 1.23,
                        "oos_sharpe": 0.70, "sharpe_1day_late": 0.91, "dsr_100_trials": 0.90,
                        "turnover_per_year": 10.9, "source": "quant-100 SPEC row 059 / RESULTS row 12"}
    out["trades"] = {"rebalances": len(month_ends),
                     "avg_abs_weight_change_per_rebalance": float(np.mean([
                         np.abs(weights_log[m] - weights_log[month_ends[i-1]]).sum()
                         if i > 0 else np.abs(weights_log[m]).sum()
                         for i, m in enumerate(month_ends)]))}
    write_results("results_r104.json", out)
    # save weights log for recheck
    wl = pd.DataFrame(weights_log).T
    wl.to_csv(os.path.join(WORK, "weights_r104.csv"))

if __name__ == "__main__":
    main()
