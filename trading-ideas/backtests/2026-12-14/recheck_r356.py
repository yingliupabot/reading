"""Independent recheck r356 US Mom: handwritten OLS + Newey-West, no gate.py import.
Reads KF momentum zip + SPY panel cache + KF FF5 monthly RF from _work."""
import json, math, os, re, zipfile
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, "_work")

def parse_monthly(raw):
    rows, header = [], None
    for line in raw.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if header is None:
            if len(parts) > 1 and parts[1] in ("Mkt-RF", "Mom"):
                header = parts[1:]
            continue
        if len(parts) == len(header) + 1 and parts[0].isdigit() and len(parts[0]) == 6:
            try: vals = [float(x) for x in parts[1:]]
            except ValueError: continue
            rows.append((parts[0], vals))
        elif rows and parts and not parts[0].isdigit():
            break
    return pd.DataFrame([v for _, v in rows], columns=header,
                        index=pd.PeriodIndex([r[0] for r in rows], freq="M")) / 100.0

z = zipfile.ZipFile(os.path.join(WORK, "F-F_Momentum_Factor_CSV.zip"))
mom = parse_monthly(z.read(z.namelist()[0]).decode("latin-1"))["Mom"]
z5 = zipfile.ZipFile(os.path.join(WORK, "F-F_Research_Data_5_Factors_2x3_CSV.zip")) \
    if os.path.exists(os.path.join(WORK, "F-F_Research_Data_5_Factors_2x3_CSV.zip")) else None
# RF from cached ff5_monthly.csv text
rf = parse_monthly(open(os.path.join(WORK, "ff5_monthly.csv")).read())["RF"]
spy_p = pd.read_csv(os.path.join(WORK, "panel_SPY.csv"), index_col=0, parse_dates=True)["SPY"]
spy_m = spy_p.pct_change().groupby(spy_p.index.to_period("M")).apply(lambda x: float(np.prod(1 + x) - 1))

idx = pd.period_range("2006-01", "2026-10", freq="M")
y = (mom.reindex(idx) - 0.0010 - 0.005 / 12).values          # zero-cost L/S, no RF deduction
x = (spy_m.reindex(idx) - rf.reindex(idx)).values

def ols_nw(y, x):
    X = np.column_stack([np.ones(len(y)), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    XtXi = np.linalg.inv(X.T @ X)
    s2 = resid @ resid / (len(y) - 2)
    se_ols = math.sqrt(s2 * XtXi[0, 0])
    L = int(math.floor(4 * (len(y) / 100) ** (2 / 9)))
    S = np.zeros((2, 2))
    for t in range(len(y)):
        S += resid[t] ** 2 * np.outer(X[t], X[t])
    for lag in range(1, L + 1):
        w = 1 - lag / (L + 1)
        for t in range(lag, len(y)):
            S += w * resid[t] * resid[t - lag] * (np.outer(X[t], X[t - lag]) + np.outer(X[t - lag], X[t]))
    se_nw = math.sqrt((XtXi @ S @ XtXi)[0, 0])
    return beta[0], beta[1], beta[0] / se_ols, beta[0] / se_nw, L

a, b, t_ols, t_nw, L = ols_nw(y, x)
split = int(len(y) * 0.7)
ah, bh, th_ols, th_nw, Lh = ols_nw(y[split:], x[split:])
sharpe = lambda r: float(np.mean(r) / np.std(r, ddof=1) * math.sqrt(12))
out = {"alpha_annual": float((1 + a) ** 12 - 1), "beta": float(b),
       "t_ols": float(t_ols), "t_nw": float(t_nw), "nw_lags": L,
       "holdout_alpha_annual": float((1 + ah) ** 12 - 1),
       "holdout_t_ols": float(th_ols), "holdout_t_nw": float(th_nw),
       "sharpe_full": sharpe(y), "sharpe_holdout": sharpe(y[split:]),
       "cum_strategy": float(np.prod(1 + y) - 1)}
main = json.load(open(os.path.join(HERE, "results_r356.json")))
print("recheck", json.dumps(out, indent=1))
print("main alpha_ann %.4f t_ols %.2f t_nw %.2f ho_alpha %.4f ho_t %.2f sharpe %.3f cum %.4f" % (
    main["full"]["alpha_annual"], main["full"]["t_ols"], main["full"]["t_nw"],
    main["holdout"]["alpha_annual"], main["holdout"]["t_gate"],
    main["segments"]["full"]["sharpe"], main["cumulative"]["strategy_total"]))
json.dump(out, open(os.path.join(HERE, "recheck_r356.json"), "w"), indent=1)
