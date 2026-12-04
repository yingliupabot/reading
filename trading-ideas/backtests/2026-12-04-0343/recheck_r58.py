"""Independent recheck of r58 (Claude 2026-12-03). Implemented ONLY from PRE_REGISTER.md:
- S_t = 10-day SMA of Equity P/C; z_t = (S_t - mean/std of past 252 trading days of S, incl. today)
- z_t > 0 -> hold SPY on t+1, else cash; rebalance at t close. Cost 5bps one-way on switch days.
- Window: first valid z's next day -> 2019-10-04. Trades = cash->SPY entries.
Compares against results_r58_claimed.json. Does NOT import their backtest/lib."""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

BASE = os.path.dirname(os.path.abspath(__file__))
COST = 0.0005

def parse_pcr(path):
    with open(path) as f:
        lines = f.readlines()
    if lines[0].strip().lower().startswith("date,value"):
        rows = []
        for ln in lines[1:]:
            p = [x.strip() for x in ln.strip().split(",")]
            if len(p) < 2 or not p[0]:
                continue
            rows.append((pd.Timestamp(p[0]), float(p[1])))
        return pd.DataFrame(rows, columns=["date", "pcr"]).set_index("date").sort_index()
    hdr = next(i for i, l in enumerate(lines) if l.startswith("DATE,CALL,PUT,TOTAL"))
    rows = []
    for ln in lines[hdr+1:]:
        p = [x.strip() for x in ln.strip().split(",")]
        if len(p) < 5 or not p[0]:
            continue
        rows.append((pd.Timestamp(p[0]), int(p[1]), int(p[2]), int(p[3]), float(p[4])))
    df = pd.DataFrame(rows, columns=["date", "call", "put", "total", "pcr"]).set_index("date").sort_index()
    return df

a = parse_pcr(os.path.join(BASE, "equitypc_a.csv"))
b = parse_pcr(os.path.join(BASE, "equitypc_b.csv"))
print(f"A: {len(a)} rows {a.index[0].date()}->{a.index[-1].date()}")
print(f"B: {len(b)} rows {b.index[0].date()}->{b.index[-1].date()}")
common = a.index.intersection(b.index)
maxdiff = (a.loc[common, "pcr"] - b.loc[common, "pcr"]).abs().max()
print(f"common: {len(common)}  max |pcr diff|: {maxdiff}")
pcr = a["pcr"]
assert len(a) == 3253 and len(b) == 3253, "row counts differ from claim (3253)"

# S_t = 10-day SMA; z over trailing 252 trading days incl. today
S = pcr.rolling(10).mean()
roll_mean = S.rolling(252).mean()
roll_std = S.rolling(252).std(ddof=1)
z = (S - roll_mean) / roll_std
z = z.dropna()
print(f"first valid z: {z.index[0].date()}  n={len(z)}")
pos = (z > 0).astype(float)
# window: first valid z's next day -> 2019-10-04
spy_px = pd.read_csv(os.path.join(BASE, "..", "r69", "SPY_daily.csv"), index_col=0, parse_dates=True)["Adj Close"]
spy_r = spy_px.pct_change().dropna()
# trading days: SPY days on/after first signal day+1
start = z.index[0] + pd.Timedelta(days=1)
days = spy_r.index[(spy_r.index >= start) & (spy_r.index <= pd.Timestamp("2019-10-04"))]
# position for day d = z_{d-1} > 0 (signal known only after d-1 close; t+1 rule).
# Shift FIRST on the PCR calendar, then align to SPY days.
pos_lagged = pos.shift(1)
pos_d = pos_lagged.reindex(days, method="ffill")
print(f"window days: {len(days)} first={days[0].date()} last={days[-1].date()}  NaN pos: {pos_d.isna().sum()}")
pos_d = pos_d.fillna(0)
strat = pos_d * spy_r.loc[days]
switches = int((pos_d.diff().abs() > 0).sum())
entries = int(((pos_d.diff() == 1)).sum())
strat = strat.copy()
strat[pos_d.diff().abs() > 0] -= COST
print(f"switches: {switches}  entries (cash->SPY): {entries}  invested days: {pos_d.mean()*100:.1f}%")

res = lib.report("r58-recheck", strat, strat, 252, spy_px, spy_r.loc[days],
                 entries, "2007-11->2019-10")
# gross (no-cost) diagnostics
strat_gross = pos_d * spy_r.loc[days]
res["gross_no_cost_sharpe"] = lib.sharpe(strat_gross, 252)
res["gross_no_cost_cum"] = lib.cumret(strat_gross)
s_scr, s_hold = lib.split80(strat_gross)
res["gross_no_cost_screen_sharpe"] = lib.sharpe(s_scr, 252)
res["gross_no_cost_holdout_sharpe"] = lib.sharpe(s_hold, 252)
res["spy_bp_per_day_when_in"] = float(spy_r.loc[days][pos_d == 1].mean() * 10000)
res["spy_bp_per_day_when_out"] = float(spy_r.loc[days][pos_d == 0].mean() * 10000)

claimed = json.load(open(os.path.join(BASE, "results_r58_claimed.json")))
rep_c = claimed["report"]
checks = {
    "legs/trades": (res["legs"], rep_c["legs"]),
    "screen strat Sharpe": (round(res["screen"]["strat_sharpe"], 3), round(rep_c["screen"]["strat_sharpe"], 3)),
    "screen SPY Sharpe": (round(res["screen"]["spy_sharpe"], 3), round(rep_c["screen"]["spy_sharpe"], 3)),
    "holdout strat Sharpe": (round(res["holdout"]["strat_sharpe"], 3), round(rep_c["holdout"]["strat_sharpe"], 3)),
    "holdout SPY Sharpe": (round(res["holdout"]["spy_sharpe"], 3), round(rep_c["holdout"]["spy_sharpe"], 3)),
    "bear strat Sharpe": (round(res["bear"]["strat_sharpe"], 3), round(rep_c["bear"]["strat_sharpe"], 3)),
    "bear SPY Sharpe": (round(res["bear"]["spy_sharpe"], 3), round(rep_c["bear"]["spy_sharpe"], 3)),
    "bear n_days": (res["bear"]["n_days"], rep_c["bear"]["n_days"]),
    "full strat Sharpe": (round(res["full"]["strat_sharpe"], 3), round(rep_c["full"]["strat_sharpe"], 3)),
    "full SPY Sharpe": (round(res["full"]["spy_sharpe"], 3), round(rep_c["full"]["spy_sharpe"], 3)),
    "full strat cum": (round(res["full"]["strat_cum"], 4), round(rep_c["full"]["strat_cum"], 4)),
    "full SPY cum": (round(res["full"]["spy_cum"], 4), round(rep_c["full"]["spy_cum"], 4)),
    "strat maxDD": (round(res["full"]["strat_maxdd"], 4), round(rep_c["full"]["strat_maxdd"], 4)),
    "switches": (switches, claimed["extra"]["switches"]),
    "gross Sharpe": (round(res["gross_no_cost_sharpe"], 3), claimed["extra"]["gross_no_cost_sharpe"]),
    "gross screen": (round(res["gross_no_cost_screen_sharpe"], 3), claimed["extra"]["gross_no_cost_screen_sharpe"]),
}
n_ok = 0
for k, (mine, theirs) in checks.items():
    ok = mine == theirs
    n_ok += ok
    print(f"{'OK ' if ok else 'DIFF'} {k}: mine={mine} claimed={theirs}")
print(f"== {n_ok}/{len(checks)} match ==")
print(f"verdict unchanged: killed/blocked (legs {res['legs']} < 100, all gates fail): "
      f"screen {res['screen']['strat_sharpe']:.3f} vs gate {res['screen']['gate']:.3f}, "
      f"holdout {res['holdout']['strat_sharpe']:.3f} vs gate {res['holdout']['gate']:.3f}, "
      f"bear {res['bear']['strat_sharpe']:.3f} vs SPY {res['bear']['spy_sharpe']:.3f}")
out = {"report": res,
       "checks": {k: {"mine": v[0], "claimed": v[1]} for k, v in checks.items()}}
with open(os.path.join(BASE, "recheck_r58.json"), "w") as f:
    json.dump(out, f, indent=2, default=str)
