"""OSAP 212 monthly L/S series — new-gate (v2026-12-09) batch rescreen.
PRE_REGISTER_osap_rescreen.md. Each series gets the full gate (alpha t, holdout 3 items,
10bps stress, segments). Costs: 5bps tier = gross - 0.10%/mo - borrow 0.5%/12;
10bps tier = gross - 0.20%/mo - borrow 0.5%/12. Monthly, 70/30 split, n_eff=450.
Selection (pre-registered): t_gate >= 2.0 at 5bps -> catalog entry; else screen-only.
r76 (SmileSlope) is already cataloged as win: computed for distribution, excluded from
new-test count and from catalog additions.
"""
import sys, os
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate
import yfinance as yf

ROUND = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROUND, "_work")
SRC = os.path.join(os.path.dirname(ROUND), "2026-12-05-daily-digging", "_work")

df = pd.read_parquet(os.path.join(SRC, "PredictorLSretWide.parquet"))
df["date"] = pd.to_datetime(df["date"])
df = df.set_index("date").sort_index()
df.index = df.index.to_period("M").to_timestamp("M")

# SPY monthly Adj Close, fresh Yahoo pull
spy_dl = yf.download("SPY", start="2005-12-01", end="2026-01-10", auto_adjust=False, progress=False)
spy_m = spy_dl["Adj Close"]["SPY"].resample("ME").last()
spy_ret = spy_m.pct_change().dropna()
spy_ret.index = spy_ret.index.to_period("M").to_timestamp("M")
print("SPY monthly:", spy_ret.index[0].date(), "->", spy_ret.index[-1].date(), len(spy_ret))

WIN_START, WIN_END = pd.Timestamp("2006-01-31"), pd.Timestamp("2025-12-31")
common = pd.date_range(WIN_START, WIN_END, freq="ME")
common = [d.to_period("M").to_timestamp("M") for d in common]
spy_ret = spy_ret.loc[spy_ret.index.isin(common)]
spy_close_m = spy_m.copy()
spy_close_m.index = spy_close_m.index.to_period("M").to_timestamp("M")
spy_close_m = spy_close_m.loc[spy_close_m.index.isin(common)]
peak = spy_close_m.cummax()
bear_mask_all = (spy_close_m / peak - 1.0 <= -0.20).values
print("bear months in window:", int(bear_mask_all.sum()))

rf_daily = gate.load_rf_daily(os.path.join(WORK, "ff_rf_daily.csv"))
rf_m, rf_filled = gate.rf_for_periods([d.date() for d in common], rf_daily)
print("RF filled months:", rf_filled)

BORROW_MO = 0.005 / 12.0
rows = []
for col in df.columns:
    s = df[col].loc[df.index.isin(common)] / 100.0  # OSAP values are in percent
    valid = s.dropna()
    if len(valid) < 180:  # <15y effective window -> excluded (same exclusion as 12-05)
        rows.append({"name": col, "excluded": "window<15y", "n_months": len(valid)})
        continue
    # align to common months, keep only the series' valid span (truncate gaps at ends)
    first, last = valid.index[0], valid.index[-1]
    span = pd.date_range(first, last, freq="ME")
    span = [d.to_period("M").to_timestamp("M") for d in span]
    s_span = s.loc[span]
    spy_span = spy_ret.loc[span]
    bear_span = bear_mask_all[[common.index(d) for d in span]]
    rf_span, _ = gate.rf_for_periods([d.date() for d in span], rf_daily)
    n = len(span)
    split = int(0.7 * n)
    dates = [d.date() for d in span]
    res = {}
    for tier, drag in (("5bps", 0.0010), ("10bps", 0.0020)):
        net = (s_span - drag - BORROW_MO).values.astype(float)
        # fill interior NaNs? OSAP series should be contiguous within span; check
        if np.isnan(net).any():
            res[tier] = {"note": "interior NaN: %d" % int(np.isnan(net).sum())}
            continue
        out = gate.evaluate(net, spy_span.values.astype(float), rf_span, split,
                            periods_per_year=12, bear_mask=bear_span, n_eff=450,
                            self_financing=True)  # OSAP L/S 收益本身已是超额：策略侧不扣 RF，只扣 SPY 侧
        res[tier] = {
            "t_gate": out["full"]["t_gate"], "t_ols": out["full"]["t_ols"], "t_nw": out["full"]["t_nw"],
            "alpha_ann": out["full"]["alpha_annual"], "beta": out["full"]["beta"],
            "holdout_alpha_ann": out["holdout"]["alpha_annual"], "holdout_t": out["holdout"]["t_gate"],
            "holdout_sharpe": out["segments"]["holdout"]["sharpe"],
            "sharpe": out["segments"]["full"]["sharpe"], "spy_sharpe": out["segments"]["full"]["spy_sharpe"],
            "bear_sharpe": out["segments"]["bear"]["sharpe"], "spy_bear_sharpe": out["segments"]["bear"]["spy_sharpe"],
            "tier": out["tier"],
        }
    rows.append({"name": col, "excluded": "", "n_months": n,
                 "window": f"{first.date()}->{last.date()}", **{f"{t}_{k}": v for t, d in res.items() for k, v in d.items() if k != "note"},
                 "note_5bps": res.get("5bps", {}).get("note", ""), "note_10bps": res.get("10bps", {}).get("note", "")})

out_df = pd.DataFrame(rows)
out_df.to_csv(os.path.join(ROUND, "osap_rescreen_v2026-12-09.csv"), index=False)
tested = out_df[out_df["excluded"] == ""]
print("tested:", len(tested), "excluded:", (out_df["excluded"] != "").sum())
print("already-cataloged r76 row:")
print(tested[tested["name"] == "SmileSlope"].to_string())
ranked = tested.sort_values("5bps_t_gate", ascending=False)
print("\nTop 25 by 5bps t_gate:")
print(ranked[["name", "n_months", "5bps_t_gate", "5bps_alpha_ann", "5bps_holdout_t", "5bps_holdout_sharpe",
              "10bps_t_gate", "5bps_tier"]].head(25).to_string(index=False))
print("\nt_gate>=2.0 at 5bps:", (ranked["5bps_t_gate"] >= 2.0).sum())
print("t_gate>=3.0:", (ranked["5bps_t_gate"] >= 3.0).sum(), ">=3.69:", (ranked["5bps_t_gate"] >= 3.69).sum())
print("t_gate distribution:", np.percentile(ranked["5bps_t_gate"].dropna(), [0, 25, 50, 75, 90, 99, 100]).round(2))
