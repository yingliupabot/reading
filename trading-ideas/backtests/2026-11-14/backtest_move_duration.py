"""r18-move-duration: MOVE bond-volatility duration timing (library original).
Pre-registered in PRE_REGISTER.md. MOVE = ICE BofA US Treasury option-implied
volatility index (Yahoo ^MOVE, daily close). At each month-end: if the MOVE
20-trading-day mean exceeds its trailing 252-trading-day median, hold SHY
(short duration, defensive) next month; otherwise hold TLT (long duration).
Monthly, always fully invested in one of the two. Next trading day close
execution (textbook, r16 convention).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

move_raw = load("MOVE")
spy_px = load("SPY")
shy = load("SHY")
tlt = load("TLT")
idx = spy_px.index
# Forward-fill MOVE onto the SPY trading calendar BEFORE rolling stats:
# raw MOVE has ~91 fewer days than SPY; rolling() with default min_periods
# would return NaN wherever the trailing window contains a gap.
move = move_raw.reindex(idx).ffill()

mean20 = move.rolling(20).mean()
med252 = move.rolling(252).median()
months = pd.Series(idx, index=idx).resample("M").last().values
months = [pd.Timestamp(m) for m in months]
decisions = [m for m in months if m >= pd.Timestamp("2007-01-31") and m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())
print("MOVE range:", round(move.min(), 2), "->", round(move.max(), 2))

dret = {t: s.pct_change().reindex(idx).fillna(0.0) for t, s in
        {"SHY": shy, "TLT": tlt}.items()}
holdings = {}
prev_w = {}
trades = 0
n_shy = 0
for m in decisions:
    cond = mean20.loc[m] > med252.loc[m]
    w = {"SHY": 1.0} if cond else {"TLT": 1.0}
    n_shy += 1 if cond else 0
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("trades (weight-change legs):", trades, "| SHY months:", n_shy, "/", len(decisions))

strat_daily = pd.Series(index=idx, dtype=float)
cost_day = {}
prev_w = {}
dec_sorted = sorted(holdings)
for i, m in enumerate(dec_sorted):
    w = holdings[m]
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    exec_day = next_td(idx, m)
    cost_day[exec_day] = (buys + sells) * 0.0005
    nxt_m = dec_sorted[i + 1] if i + 1 < len(dec_sorted) else pd.Timestamp("2026-11-30")
    nxt_exec = next_td(idx, nxt_m)
    days = idx[(idx > exec_day) & (idx <= nxt_exec)]
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
    prev_w = w
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r18-move-duration", strat_daily, strat_m, 12, spy_px, spy_m,
             trades, "2007-01->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_move_duration.json", "w"), indent=2, ensure_ascii=False)
