"""r104 segment tables + cost sensitivity, rebuilt from saved weights (no re-run of rule).
Outputs results_r104_segments.json + equity_monthly.csv for the note page."""
import json, os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_backtest import WORK
import gate as _g  # noqa - only for rf loading via common path below

HERE = os.path.dirname(os.path.abspath(__file__))
_HERE = os.path.dirname(os.path.abspath(__file__))
for _cand in (os.path.join(_HERE, "..", "common"),
              os.path.join(_HERE, "..", "_repo-staging", "backtests", "common")):
    if os.path.exists(os.path.join(_cand, "gate.py")):
        sys.path.insert(0, _cand)
        break
import gate

TICKERS = ["SPY", "IWM", "EFA", "EEM", "VNQ", "IEF", "TLT", "LQD", "DBC", "GLD"]
COST = 0.0005

panel_path = os.path.join(WORK, "panel_aaa_10etf.csv")
if os.path.exists(panel_path):
    panel = pd.read_csv(panel_path, index_col=0, parse_dates=True)
else:
    from common_backtest import load_panel as _lp
    panel = _lp(TICKERS, "2007-01-01", "2026-12-01", "panel_aaa_10etf.csv")
weights = pd.read_csv(os.path.join(WORK, "weights_r104.csv"), index_col=0, parse_dates=True)
rets = panel.pct_change()
month_ends = list(weights.index)

def monthly_returns(cost_mult):
    daily = pd.Series(0.0, index=panel.index)
    prev = pd.Series(0.0, index=TICKERS)
    for i, me in enumerate(month_ends):
        w = weights.loc[me]
        end = month_ends[i + 1] if i + 1 < len(month_ends) else panel.index[-1]
        days = panel.index[(panel.index > me) & (panel.index <= end)]
        if len(days) == 0:
            continue
        r = (rets.loc[days, TICKERS] * w.values).sum(axis=1)
        r.iloc[0] -= COST * cost_mult * np.abs(w - prev).sum()
        daily.loc[days] = r.values
        prev = w
    m = (1 + daily).resample("ME").prod() - 1
    months = pd.period_range("2008-02", "2026-11", freq="M")
    me_idx = [pd.Timestamp(mm.year, mm.month, 1) + pd.offsets.MonthEnd(0) for mm in months]
    return m.loc[me_idx]

def seg_stats(s):
    eq = np.cumprod(1 + s.values)
    peak = np.maximum.accumulate(eq)
    dd = eq / peak - 1
    return {"cum": float(eq[-1] - 1), "ann": float(eq[-1] ** (12 / len(s)) - 1),
            "max_dd": float(dd.min()), "n_neg": int((s.values < 0).sum()),
            "mean_monthly": float(s.mean())}

def sharpe(r, ppy=12):
    r = np.asarray(r, float)
    return float(r.mean() / r.std(ddof=1) * np.sqrt(ppy))

spy_m = (1 + rets["SPY"]).resample("ME").prod() - 1
months = pd.period_range("2008-02", "2026-11", freq="M")
me_idx = [pd.Timestamp(mm.year, mm.month, 1) + pd.offsets.MonthEnd(0) for mm in months]
spy_m = spy_m.loc[me_idx]
spy_close = panel["SPY"]
dd_daily = spy_close / spy_close.cummax() - 1.0
bear = np.array([dd_daily.loc[:d].iloc[-1] <= -0.20 for d in me_idx])
idx = np.arange(226)
segs = {"screen": idx < 180, "holdout": idx >= 180, "full": idx >= 0,
        "bear": bear, "non_bear": ~bear}
seg_names = {"screen": "筛选段 2008-02→2023-02", "holdout": "留出段 2023-03→2026-11",
             "full": "全窗口 2008-02→2026-11", "bear": "熊市段（28 个月合并）",
             "non_bear": "非熊市段"}

out = {"segments": {}, "cost_sensitivity": {}, "equity": {}}
base = monthly_returns(1.0)
# equity monthly csv (strategy + spy cumulative, log scale friendly)
eq_s = np.cumprod(1 + base.values)
eq_b = np.cumprod(1 + spy_m.values)
eq_df = pd.DataFrame({"date": [d.strftime("%Y-%m-%d") for d in me_idx],
                      "strategy": eq_s, "spy": eq_b,
                      "strategy_monthly": base.values, "spy_monthly": spy_m.values,
                      "bear": bear})
eq_df.to_csv(os.path.join(HERE, "equity_monthly.csv"), index=False)

for name, m in segs.items():
    st = seg_stats(base[m])
    st["sharpe"] = sharpe(base[m])
    st["spy_sharpe"] = sharpe(spy_m[m])
    st["spy_cum"] = float(np.prod(1 + spy_m[m].values) - 1)
    st["spy_ann"] = float((1 + st["spy_cum"]) ** (12 / int(m.sum())) - 1)
    st["n"] = int(m.sum())
    out["segments"][name] = st
    print(f"{seg_names[name]:28s} n={st['n']:3d} sharpe {st['sharpe']:6.3f} vs spy {st['spy_sharpe']:6.3f} "
          f"cum {st['cum']:+.2%} vs spy {st['spy_cum']:+.2%} maxdd {st['max_dd']:.2%}")

# cost sensitivity: 0 / 5bps (base) / 10bps per unit turnover
rf_daily = gate.load_rf_daily(os.path.join(WORK, "ff_rf_daily.csv"))
dates = [d.date() for d in me_idx]
rf_p, filled = gate.rf_for_periods(dates, rf_daily)
for label, mult in [("0bp", 0.0), ("5bps（本页口径）", 1.0), ("10bps", 2.0)]:
    s = monthly_returns(mult)
    row = {}
    for name, m in segs.items():
        row[name] = round(sharpe(s[m]), 3)
    g = gate.evaluate(s.values, spy_m.values, rf_p, 180, periods_per_year=12,
                      bear_mask=bear, rf_filled=filled)
    row["t_gate"] = round(g["full"]["t_gate"], 2)
    row["holdout_alpha_ann_pct"] = round(g["holdout"]["alpha_annual"] * 100, 2)
    row["tier"] = g["tier"]
    out["cost_sensitivity"][label] = row
    print(label, row)
out["bear_months"] = [d.strftime("%Y-%m") for d, b in zip(me_idx, bear) if b]
with open(os.path.join(HERE, "results_r104_segments.json"), "w") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
    f.write("\n")
print("bear months:", len(out["bear_months"]))
print("mean monthly (base):", round(float(base.mean()) * 100, 3), "%/月；负收益月：",
      int((base.values < 0).sum()), "/ 226")
