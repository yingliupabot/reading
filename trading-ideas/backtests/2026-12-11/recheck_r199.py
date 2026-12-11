"""Independent recheck of r199 (Emerging WML) — does NOT import gate.py or common_bt.
Hand-rolled OLS + Newey-West (statsmodels HAC) on freshly parsed inputs.
Compares: full alpha_ann, t_ols, t_nw, holdout alpha_ann/t, segment Sharpes.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import statsmodels.api as sm

ROUND = os.path.dirname(os.path.abspath(__file__))  # published as trading-ideas/backtests/2026-12-11/; data lives in _work/ (not published)
WORK = os.path.join(ROUND, "_work")

# --- independent WML parse (from the zip, fresh code path) ---
import zipfile
z = zipfile.ZipFile(os.path.join(WORK, "Emerging_MOM_Factor_CSV.zip"))
raw = z.read(z.namelist()[0]).decode("latin-1").splitlines()
hi = next(i for i, l in enumerate(raw) if l.startswith(","))
rows = {}
for l in raw[hi+1:]:
    p = [x.strip() for x in l.split(",")]
    if len(p) >= 2 and p[0].isdigit() and len(p[0]) == 6:
        v = float(p[1])
        if v > -99:
            rows[pd.Timestamp(p[0][:4] + "-" + p[0][4:] + "-01") + pd.offsets.MonthEnd(0)] = v / 100.0
wml = pd.Series(rows).sort_index().loc["2006-01-31":"2026-10-31"]
n = len(wml)
print("WML months:", n, wml.index[0].date(), "->", wml.index[-1].date())

# --- independent SPY monthly returns (Yahoo adjusted closes) ---
adj = pd.read_csv(os.path.join(WORK, "panel_adj.csv"), index_col=0, parse_dates=True)
spy_m = adj["SPY"].resample("ME").last().pct_change().reindex(wml.index).values.astype(float)

# --- independent RF: Ken French daily file (",Mkt-RF,SMB,HML,RF"), compounded per month ---
rf_lines = open(os.path.join(WORK, "ff_daily_raw.csv"), encoding="latin-1").read().splitlines()
rf = {}
for l in rf_lines:
    p = [x.strip() for x in l.split(",")]
    if len(p) == 5 and p[0].isdigit() and len(p[0]) == 8:
        rf[pd.Timestamp(p[0][:4] + "-" + p[0][4:6] + "-" + p[0][6:])] = float(p[4]) / 100.0
rf_s = pd.Series(rf).sort_index()
last_rf = rf_s.iloc[-1]
rf_m = []
for d in wml.index:
    prev = d - pd.offsets.MonthEnd(1)
    seg = rf_s[(rf_s.index > prev) & (rf_s.index <= d)]
    g = float(np.prod(1 + seg.values) - 1) if len(seg) else 0.0
    if d > rf_s.index[-1]:
        # file ends 2026-10-30; Oct 2026 month-end is within the file, so no fill needed
        pass
    rf_m.append(g)
rf_m = np.array(rf_m)
print("RF months with zero (should be none):", int((rf_m == 0).sum()))

# --- cost drag (OSAP convention) + regression ---
# WML is a ZERO-COST long/short factor: its return is already excess, so the
# regression must NOT subtract RF from the strategy side (gate self_financing=True;
# task body: "零成本多空组合的收益本身已是超额，策略一侧不扣、只扣 SPY 一侧").
# My first recheck wrongly subtracted RF from WML — that is the mismatch, not gate.py.
net = wml.values - 0.0010 - 0.005 / 12.0
split = int(0.7 * n)
def alpha_test(y, x, rf_arr, ppy=12, self_financing=True):
    ye = y if self_financing else y - rf_arr
    xe = x - rf_arr
    X = sm.add_constant(xe)
    m = sm.OLS(ye, X).fit()
    L = int(np.floor(4 * (len(ye) / 100) ** (2 / 9)))
    m_nw = sm.OLS(ye, X).fit(cov_type="HAC", cov_kwds={"maxlags": L})
    return {"alpha_ann": float(m.params[0] * ppy), "t_ols": float(m.tvalues[0]),
            "t_nw": float(m_nw.tvalues[0]), "t_gate": float(min(m.tvalues[0], m_nw.tvalues[0])),
            "beta": float(m.params[1]), "nw_lag": L, "n": int(len(ye))}
def sharpe(r, ppy=12):
    r = np.asarray(r, float)
    return float(np.mean(r) / np.std(r, ddof=1) * np.sqrt(ppy))
full = alpha_test(net, spy_m, rf_m)
ho = alpha_test(net[split:], spy_m[split:], rf_m[split:])
spy_close = adj["SPY"].resample("ME").last().reindex(wml.index)
bear = (spy_close / spy_close.cummax() - 1.0 <= -0.20).values
out = {"full": full, "holdout": ho,
       "sharpe_screen": sharpe(net[:split]), "sharpe_screen_spy": sharpe(spy_m[:split]),
       "sharpe_holdout": sharpe(net[split:]), "sharpe_holdout_spy": sharpe(spy_m[split:]),
       "sharpe_bear": sharpe(net[bear]), "sharpe_bear_spy": sharpe(spy_m[bear]),
       "sharpe_full": sharpe(net), "sharpe_full_spy": sharpe(spy_m),
       "split": split, "split_date": str(wml.index[split].date())}
print(json.dumps(out, indent=1))

orig = json.load(open(os.path.join(ROUND, "results_r199-emerging-wml_5bps.json")))
def cmp(name, a, b, tol=0.02):
    ok = abs(a - b) <= tol
    print("%-28s recheck %.4f  original %.4f  %s" % (name, a, b, "MATCH" if ok else "MISMATCH"))
    return ok
ok = True
ok &= cmp("full alpha_ann", full["alpha_ann"], orig["full"]["alpha_annual"])
ok &= cmp("full t_ols", full["t_ols"], orig["full"]["t_ols"])
ok &= cmp("full t_nw", full["t_nw"], orig["full"]["t_nw"])
ok &= cmp("full t_gate", full["t_gate"], orig["full"]["t_gate"])
ok &= cmp("holdout alpha_ann", ho["alpha_ann"], orig["holdout"]["alpha_annual"])
ok &= cmp("holdout t_gate", ho["t_gate"], orig["holdout"]["t_gate"])
ok &= cmp("sharpe screen", out["sharpe_screen"], orig["segments"]["screen"]["sharpe"])
ok &= cmp("sharpe holdout", out["sharpe_holdout"], orig["segments"]["holdout"]["sharpe"])
ok &= cmp("sharpe bear", out["sharpe_bear"], orig["segments"]["bear"]["sharpe"])
ok &= cmp("sharpe full", out["sharpe_full"], orig["segments"]["full"]["sharpe"])
print("RECHECK:", "ALL MATCH" if ok else "MISMATCH FOUND")
json.dump(out, open(os.path.join(ROUND, "recheck_r199.json"), "w"), indent=1)
