"""r199 Emerging WML, r200 Emerging HML (Ken French monthly factor series).
PRE_REGISTER_batch2.md. Cost convention follows the library's OSAP precedent:
net = gross - 0.10%/mo (5bps x two sides) - 0.5%/12 borrow; 10bps stress 0.20%/mo.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import common_bt as cb

ROUND = os.path.dirname(os.path.abspath(__file__))
adj, close, open_ = cb.load_panel()
rf_daily = cb.gate.load_rf_daily(cb.RF_CACHE)

def parse_french_monthly(path, col):
    raw = open(path, encoding="latin-1").read().splitlines()
    hi = next(i for i, l in enumerate(raw) if l.startswith(","))
    rows = []
    for l in raw[hi+1:]:
        parts = [p.strip() for p in l.split(",")]
        if len(parts) >= 2 and parts[0].isdigit() and len(parts[0]) == 6:
            try:
                v = float(parts[col])
            except ValueError:
                continue
            if v <= -99.0:
                continue
            rows.append((pd.Timestamp(parts[0][:4] + "-" + parts[0][4:] + "-01") + pd.offsets.MonthEnd(0), v / 100.0))
    s = pd.Series(dict(rows)).sort_index()
    return s

def run_factor(name, series, start="2006-01-31", end="2026-10-31"):
    s = series.loc[start:end]
    dates = s.index
    n = len(dates)
    split = int(0.7 * n)
    spy_m = adj["SPY"].resample("ME").last().pct_change().reindex(dates).values.astype(float)
    spy_close = adj["SPY"].resample("ME").last().reindex(dates)
    bear = (spy_close / spy_close.cummax() - 1.0 <= -0.20).values
    rf_p, filled = cb.gate.rf_for_periods([d.date() for d in dates], rf_daily)
    ff = cb.ff_factors_for(dates, "M")
    outs = {}
    for label, drag in (("5bps", 0.0010), ("10bps", 0.0020), ("20bps", 0.0040)):
        net = s.values.astype(float) - drag - 0.005 / 12.0
        outs[label] = cb.gate.evaluate(net, spy_m, rf_p, split, periods_per_year=12,
                                       bear_mask=bear, rf_filled=filled,
                                       self_financing=True, n_eff=450, ff_factors=ff,
                                       rf_source="dartmouth")
    out = outs["5bps"]
    out["window"] = {"start": str(dates[0].date()), "end": str(dates[-1].date()),
                     "n_periods": n, "split_index": split, "split_date": str(dates[split].date())}
    out["cumulative"] = {"strategy_total": float(np.prod(1 + s.values) - 1),
                         "spy_total": float(np.prod(1 + spy_m) - 1)}
    out["annualized"] = {"strategy": float((1 + out["cumulative"]["strategy_total"]) ** (12 / n) - 1),
                         "spy": float((1 + out["cumulative"]["spy_total"]) ** (12 / n) - 1)}
    out["max_drawdown"] = {"strategy": float(cb.max_dd(s.values)), "spy": float(cb.max_dd(spy_m))}
    out["cost"] = "5bps one-way x2 sides + 0.5%/yr borrow (OSAP precedent)"
    out["cost_drag_bps_per_year"] = 170.0
    # label comes from gate.evaluate() (Sharpe rule); do not hardcode (see common_bt.py).
    out["rf_filled_periods"] = int(filled)
    out["data_version"] = "Ken French 202610 Bloomberg database, downloaded 2026-12-11"
    out["stress"] = {k: {"tier": v["tier"], "reason": v["reason"], "t_gate": v["full"]["t_gate"],
                         "holdout_t": v["holdout"]["t_gate"],
                         "holdout_sharpe": v["segments"]["holdout"]["sharpe"],
                         "holdout_alpha_ann": v["holdout"]["alpha_annual"]}
                     for k, v in outs.items() if k != "5bps"}
    if outs["10bps"]["tier"] == "killed" and out["tier"] != "killed":
        out["tier"] = "killed"
        out["reason"] = "10bps 压力测试不过：" + outs["10bps"]["reason"]
        out["killed_by"] = "cost_stress_10bps"
    # 2016-2026 hot-window diagnostic (not a gate)
    hot = s.loc["2016-01-31":"2026-10-31"]
    out["diagnostic_hot_window_2016_2026"] = {
        "n_months": int(len(hot)),
        "annualized": float((1 + float(np.prod(1 + hot.values) - 1)) ** (12 / len(hot)) - 1)}
    out["trades"] = {"monthly_rebalances": int(n)}
    cb.write_results("results_%s_5bps.json" % name, out)
    print("n:", n, "split:", split, dates[split].date())
    return out

wml = parse_french_monthly(os.path.join(ROUND, "_work", "Emerging_MOM_Factor.csv") if os.path.exists(os.path.join(ROUND, "_work", "Emerging_MOM_Factor.csv")) else os.path.join(ROUND, "_work", "Emerging_MOM_Factor.csv"), 1) if False else None
import zipfile
def parse_french_zip(zpath, col):
    z = zipfile.ZipFile(zpath)
    raw = z.read(z.namelist()[0]).decode("latin-1").splitlines()
    hi = next(i for i, l in enumerate(raw) if l.startswith(","))
    rows = []
    for l in raw[hi+1:]:
        parts = [p.strip() for p in l.split(",")]
        if len(parts) > col and parts[0].isdigit() and len(parts[0]) == 6:
            try:
                v = float(parts[col])
            except ValueError:
                continue
            if v <= -99.0:
                continue
            rows.append((pd.Timestamp(parts[0][:4] + "-" + parts[0][4:] + "-01") + pd.offsets.MonthEnd(0), v / 100.0))
    return pd.Series(dict(rows)).sort_index()

wml = parse_french_zip(os.path.join(ROUND, "_work", "Emerging_MOM_Factor_CSV.zip"), 1)
print("WML:", wml.shape, wml.index[0].date(), "->", wml.index[-1].date())
hml = parse_french_zip(os.path.join(ROUND, "_work", "Emerging_5_Factors_CSV.zip"), 3)
print("HML:", hml.shape, hml.index[0].date(), "->", hml.index[-1].date())
run_factor("r199-emerging-wml", wml)
run_factor("r200-emerging-hml", hml)
