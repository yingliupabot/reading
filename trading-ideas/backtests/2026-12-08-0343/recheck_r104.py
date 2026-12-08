"""Independent recheck of r104 (Adaptive Asset Allocation) — fresh implementation.

Does NOT import common_backtest or gate.py. Recomputes the strategy from the
panel CSV with independently written rule code, then computes alpha/t with
statsmodels OLS + HAC (Newey-West) covariance, and segment Sharpes by hand.
Compares against results_r104.json; prints PASS/FAIL per item.
"""
import json, math, os
import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "_work")
TICKERS = ["SPY", "IWM", "EFA", "EEM", "VNQ", "IEF", "TLT", "LQD", "DBC", "GLD"]
COST = 0.0005

def nw_lag(n):
    return int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))

def alpha_t(y, x, rf, ppy):
    """y,x: raw returns; rf: per-period risk-free. Returns dict like gate.alpha_test."""
    ye = np.asarray(y, float) - np.asarray(rf, float)
    xe = np.asarray(x, float) - np.asarray(rf, float)
    X = sm.add_constant(xe)
    m = sm.OLS(ye, X).fit()
    alpha, beta = m.params
    se_ols = m.bse[0]
    t_ols = alpha / se_ols
    mh = sm.OLS(ye, X).fit(cov_type="HAC", cov_kwds={"maxlags": nw_lag(len(ye))})
    se_nw = mh.bse[0]
    t_nw = alpha / se_nw
    return {"alpha_annual": float(alpha * ppy), "beta": float(beta),
            "corr": float(np.corrcoef(ye, xe)[0, 1]),
            "t_ols": float(t_ols), "t_nw": float(t_nw),
            "t_gate": float(min(t_ols, t_nw)), "n": len(ye)}

def sharpe(r, ppy):
    r = np.asarray(r, float)
    return float(r.mean() / r.std(ddof=1) * math.sqrt(ppy))

def load_rf_monthly(dates):
    """Ken French daily RF compounded to monthly periods, independent reader."""
    import csv, datetime, io, zipfile, urllib.request, bisect
    cache = os.path.join(WORK, "ff_rf_daily.csv")
    if os.path.exists(cache):
        raw = open(cache, encoding="latin-1").read()
    else:
        import urllib.request, zipfile, io
        req = urllib.request.Request(
            "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip",
            headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
            raw = z.read(z.namelist()[0]).decode("latin-1")
        os.makedirs(WORK, exist_ok=True)
        open(cache, "w", encoding="latin-1").write(raw)
    rf = {}
    for row in csv.reader(io.StringIO(raw)):
        if len(row) >= 5 and row[0].strip().isdigit() and len(row[0].strip()) == 8:
            rf[datetime.datetime.strptime(row[0].strip(), "%Y%m%d").date()] = float(row[4]) / 100.0
    keys = sorted(rf)
    last_d, last_v = keys[-1], rf[keys[-1]]
    dates = [d.date() if isinstance(d, datetime.datetime) else d for d in dates]
    gaps = [(dates[i] - dates[i - 1]).days for i in range(1, len(dates))]
    first_days = int(np.median(gaps)) if gaps else 1
    out, filled = [], 0
    for i, d in enumerate(dates):
        start = dates[i - 1] if i else d - datetime.timedelta(days=first_days)
        lo, hi = bisect.bisect_right(keys, start), bisect.bisect_right(keys, d)
        g = 1.0
        for k in keys[lo:hi]:
            g *= 1.0 + rf[k]
        if d > last_d:
            s = max(start, last_d)
            n = sum(1 for j in range(1, (d - s).days + 1)
                    if (s + datetime.timedelta(days=j)).weekday() < 5)
            g *= (1.0 + last_v) ** n
            filled += 1
        out.append(g - 1.0)
    return np.array(out), filled

def main():
    panel_path = os.path.join(WORK, "panel_aaa_10etf.csv")
    if os.path.exists(panel_path):
        panel = pd.read_csv(panel_path, index_col=0, parse_dates=True)
    else:
        import yfinance as yf
        df = yf.download(TICKERS, start="2007-01-01", end="2026-12-01",
                         auto_adjust=False, progress=False)
        adj = df["Adj Close"].copy()
        adj.columns = [str(c).replace("^", "") for c in adj.columns]
        panel = adj
    daily = panel.pct_change()
    # --- independent rule implementation (monthly rebalance) ---
    month_ends = panel.resample("ME").last().index
    month_ends = [d for d in month_ends
                  if pd.Timestamp("2008-01-01") <= d <= pd.Timestamp("2026-10-31")]
    strat_daily = pd.Series(0.0, index=panel.index)
    prev = np.zeros(len(TICKERS))
    for i, me in enumerate(month_ends):
        hist = panel.loc[:me]
        rets126 = hist.iloc[-1] / hist.iloc[-127] - 1.0
        top5 = rets126.sort_values(ascending=False).head(5).index.tolist()
        r60 = daily.loc[:me].tail(60)[top5]
        corr_m = r60.corr().to_numpy()
        vol20 = r60.std(ddof=1).to_numpy() * math.sqrt(252)
        cov = corr_m * np.outer(vol20, vol20)
        w5 = np.linalg.solve(cov, np.ones(5)) if np.linalg.det(cov) != 0 else np.linalg.pinv(cov) @ np.ones(5)
        w5 = np.maximum(w5, 0)
        w = np.zeros(len(TICKERS))
        for j, t in enumerate(top5):
            w[TICKERS.index(t)] = w5[j] / w5.sum() if w5.sum() > 0 else 0.0
        end = month_ends[i + 1] if i + 1 < len(month_ends) else panel.index[-1]
        days = panel.index[(panel.index > me) & (panel.index <= end)]
        r = (daily.loc[days, TICKERS].to_numpy() * w).sum(axis=1)
        r[0] -= COST * np.abs(w - prev).sum()
        strat_daily.loc[days] = r
        prev = w
    strat_m = (1 + strat_daily).resample("ME").prod() - 1
    spy_m = (1 + daily["SPY"]).resample("ME").prod() - 1
    months = pd.period_range("2008-02", "2026-11", freq="M")
    me_idx = [pd.Timestamp(m.year, m.month, 1) + pd.offsets.MonthEnd(0) for m in months]
    s = strat_m.loc[me_idx].values.astype(float)
    b = spy_m.loc[me_idx].values.astype(float)
    dates = [d.date() for d in me_idx]
    split = int(0.8 * len(s))
    rf, filled = load_rf_monthly(dates)
    full = alpha_t(s, b, rf, 12)
    ho = alpha_t(s[split:], b[split:], rf[split:], 12)
    # bear mask: month-end SPY close >=20% below trailing daily peak
    peak = panel["SPY"].cummax()
    dd = panel["SPY"] / peak - 1.0
    bear = np.array([dd.loc[:d].iloc[-1] <= -0.20 for d in me_idx])
    seg = {}
    for name, m in [("screen", np.arange(len(s)) < split), ("holdout", np.arange(len(s)) >= split),
                    ("full", np.ones(len(s), bool)), ("bear", bear), ("non_bear", ~bear)]:
        seg[name] = {"sharpe": sharpe(s[m], 12), "spy_sharpe": sharpe(b[m], 12)}
    out = {"full": full, "holdout": ho, "segments": seg, "rf_filled": filled,
           "cum_strategy": float(np.prod(1 + s) - 1), "cum_spy": float(np.prod(1 + b) - 1)}
    with open(os.path.join(HERE, "recheck_r104.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    # --- compare with main run ---
    main_res = json.load(open(os.path.join(HERE, "results_r104.json")))
    checks = []
    def chk(name, a, b, tol):
        ok = abs(a - b) <= tol
        checks.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}: recheck {a:.6f} vs main {b:.6f} (tol {tol})")
    chk("full alpha_annual", full["alpha_annual"], main_res["full"]["alpha_annual"], 1e-4)
    chk("full t_ols", full["t_ols"], main_res["full"]["t_ols"], 0.02)
    chk("full t_nw", full["t_nw"], main_res["full"]["t_nw"], 0.02)
    chk("full beta", full["beta"], main_res["full"]["beta"], 1e-3)
    chk("holdout alpha_annual", ho["alpha_annual"], main_res["holdout"]["alpha_annual"], 1e-4)
    for k in ("screen", "holdout", "full", "bear", "non_bear"):
        chk(f"{k} sharpe", seg[k]["sharpe"], main_res["segments"][k]["sharpe"], 1e-3)
        chk(f"{k} spy_sharpe", seg[k]["spy_sharpe"], main_res["segments"][k]["spy_sharpe"], 1e-3)
        # cum is a 226-month product; Yahoo revises Adj Close slightly between
    # downloads, so a fresh-data rerun is expected to drift ~1e-4. 1e-3 still
    # catches any real rule/weight error (a single wrong month moves cum by >1%).
    chk("cum strategy", out["cum_strategy"], main_res["cumulative"]["strategy_total"], 1e-3)
    chk("rf filled", filled, main_res["rf_periods_filled"], 0)
    print("RECHECK", "ALL PASS" if all(checks) else "MISMATCH — investigate")
    print("tier per recheck: t_gate %.2f, holdout alpha %.4f%% -> %s" % (
        full["t_gate"], ho["alpha_annual"] * 100,
        "win" if full["t_gate"] >= 3 and ho["alpha_annual"] > 0 else "NOT win"))

if __name__ == "__main__":
    main()
