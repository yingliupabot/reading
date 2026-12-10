"""Independent recheck for OSAP ShortInterest (win-tier candidate), NOT importing gate.py.
Fresh statsmodels OLS + HAC (Newey-West, same lag rule floor(4*(T/100)^(2/9))),
plus segment Sharpes. Compares against screen_osap_v2026-12-09.py numbers.
Also computes FF5+Mom alpha (win requirement) via factors.py loader (no gate import).
"""
import sys, os
import numpy as np
import pandas as pd
import statsmodels.api as sm
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factors

ROUND = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROUND, "_work")
SRC = os.path.join(os.path.dirname(ROUND), "2026-12-05-daily-digging", "_work")

df = pd.read_parquet(os.path.join(SRC, "PredictorLSretWide.parquet"))
df["date"] = pd.to_datetime(df["date"])
df = df.set_index("date").sort_index()
df.index = df.index.to_period("M").to_timestamp("M")

import yfinance as yf
spy_dl = yf.download("SPY", start="2005-12-01", end="2026-01-10", auto_adjust=False, progress=False)
spy_m = spy_dl["Adj Close"]["SPY"].resample("ME").last()
spy_ret = spy_m.pct_change().dropna()
spy_ret.index = spy_ret.index.to_period("M").to_timestamp("M")

# Ken French daily RF compounded to months (independent re-implementation, no gate import)
rf_daily = {}
for line in open(os.path.join(WORK, "ff_rf_daily.csv"), encoding="latin-1"):
    parts = line.strip().split(",")
    if len(parts) >= 5 and parts[0].strip().isdigit() and len(parts[0].strip()) == 8:
        try:
            d = pd.to_datetime(parts[0].strip(), format="%Y%m%d").date()
            rf_daily[d] = float(parts[4]) / 100.0
        except Exception:
            continue
print("RF daily rows:", len(rf_daily), "last:", max(rf_daily))

def rf_monthly(dates):
    out = []
    last_d, last_v = max(rf_daily), rf_daily[max(rf_daily)]
    for d in dates:
        # compound daily RF over the calendar month ending at d
        start = (d - pd.offsets.MonthBegin(1)).date()
        vals = [v for dd, v in rf_daily.items() if start < dd <= d.date()]
        if not vals:
            out.append(last_v * 21)  # fallback: last value x typical trading days
        else:
            out.append(float(np.prod([1 + v for v in vals]) - 1))
    return np.array(out)

def nw_lag(T):
    return int(np.floor(4 * (T / 100) ** (2 / 9)))

def alpha_t(y_ex, x_ex):
    X = sm.add_constant(x_ex)
    m = sm.OLS(y_ex, X).fit()
    L = nw_lag(len(y_ex))
    m_nw = sm.OLS(y_ex, X).fit(cov_type="HAC", cov_kwds={"maxlags": L})
    return {"alpha_ann": m.params[0] * 12, "beta": m.params[1],
            "t_ols": m.tvalues[0], "t_nw": m_nw.tvalues[0], "nw_lag": L}

def sharpe(r):
    r = np.asarray(r, float)
    return float(r.mean() / r.std(ddof=1) * np.sqrt(12)) if r.std(ddof=1) > 0 else float("nan")

name = "ShortInterest"
s = df[name].loc["2006-01-31":"2025-12-31"] / 100.0
span = s.dropna().index
s = s.loc[span]
spy = spy_ret.loc[span]
dates = [d.date() for d in span]
rf = rf_monthly(span)
n = len(span)
split = int(0.7 * n)
print(f"{name}: n={n} {span[0].date()}->{span[-1].date()} split={split} ({span[split].date()})")

# bear months
spy_close = spy_m.copy()
spy_close.index = spy_close.index.to_period("M").to_timestamp("M")
spy_close = spy_close.loc[span]
bear = (spy_close / spy_close.cummax() - 1.0 <= -0.20).values

for tier, drag in (("5bps", 0.0010), ("10bps", 0.0020)):
    net = (s - drag - 0.005 / 12.0).values.astype(float)
    y = net  # self-financing L/S: strategy side NOT charged RF
    x = spy.values.astype(float) - rf
    full = alpha_t(y, x)
    ho = alpha_t(y[split:], x[split:])
    sc = alpha_t(y[:split], x[:split])
    res = {
        "tier_cost": tier, "n": n, "split": split,
        "full_alpha_ann": full["alpha_ann"], "full_beta": full["beta"],
        "full_t_ols": full["t_ols"], "full_t_nw": full["t_nw"], "full_t_gate": min(full["t_ols"], full["t_nw"]),
        "holdout_alpha_ann": ho["alpha_ann"], "holdout_t_ols": ho["t_ols"], "holdout_t_nw": ho["t_nw"],
        "holdout_t_gate": min(ho["t_ols"], ho["t_nw"]),
        "holdout_sharpe": sharpe(net[split:]), "holdout_spy_sharpe": sharpe(spy.values[split:]),
        "screen_sharpe": sharpe(net[:split]), "screen_spy_sharpe": sharpe(spy.values[:split]),
        "full_sharpe": sharpe(net), "full_spy_sharpe": sharpe(spy.values),
        "bear_sharpe": sharpe(net[bear]), "bear_spy_sharpe": sharpe(spy.values[bear]),
        "nonbear_sharpe": sharpe(net[~bear]), "nonbear_spy_sharpe": sharpe(spy.values[~bear]),
        "cumulative_strategy": float(np.prod(1 + net) - 1), "cumulative_spy": float(np.prod(1 + spy.values) - 1),
        "max_dd_strategy": float(np.min(np.cumprod(1 + net) / np.maximum.accumulate(np.cumprod(1 + net)) - 1)),
        "max_dd_spy": float(np.min(np.cumprod(1 + spy.values) / np.maximum.accumulate(np.cumprod(1 + spy.values)) - 1)),
        "trades_per_year": 24.0, "turnover_per_year": 24.0,
        "cost_drag_bps_per_year": float(drag * 12 * 10000 + 0.005 * 10000),
    }
    print(f"--- {tier}: t_gate={res['full_t_gate']:.2f} (ols {res['full_t_ols']:.2f}, nw {res['full_t_nw']:.2f}) "
          f"alpha={res['full_alpha_ann']*100:.2f}%/yr holdout alpha={res['holdout_alpha_ann']*100:.2f}% "
          f"t={res['holdout_t_gate']:.2f} sharpe={res['holdout_sharpe']:.2f}")
    import json
    json.dump(res, open(os.path.join(ROUND, f"recheck_shortinterest_{tier}.json"), "w"), indent=1)
    print("wrote", f"recheck_shortinterest_{tier}.json")

# FF5+Mom alpha (5bps tier), monthly factors from Dartmouth via factors.py
loaded = factors.load_factors("M", cache_dir=os.path.join(WORK, "factors_cache"))
print("FF sources:", loaded["sources"], "last:", loaded["last_date"])
ff, ff_filled = factors.factors_for_periods(dates, loaded)
print("FF filled:", ff_filled)
net5 = (s - 0.0010 - 0.005 / 12.0).values.astype(float)
y5 = net5  # self-financing: no RF on strategy side
Xf = np.column_stack([ff[k] for k in ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"]])
X = sm.add_constant(Xf)
m = sm.OLS(y5, X).fit()
L = nw_lag(len(y5))
m_nw = sm.OLS(y5, X).fit(cov_type="HAC", cov_kwds={"maxlags": L})
print("FF6 alpha_ann=%.2f%% t_ols=%.2f t_nw=%.2f betas=%s" % (
    m.params[0] * 12, m.tvalues[0], m_nw.tvalues[0],
    {k: round(float(v), 3) for k, v in zip(["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"], m.params[1:])}))
import json
json.dump({"ff_alpha_ann": float(m.params[0] * 12), "ff_t_ols": float(m.tvalues[0]),
           "ff_t_nw": float(m_nw.tvalues[0]),
           "ff_betas": {k: float(v) for k, v in zip(["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"], m.params[1:])},
           "ff_filled": int(ff_filled), "ff_last_date": str(loaded["last_date"])},
          open(os.path.join(ROUND, "recheck_shortinterest_ff6.json"), "w"), indent=1)
