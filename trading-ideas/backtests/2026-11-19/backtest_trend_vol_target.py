"""r21-trend-vol-target: fa-quant trend_vol_target (11-ETF multi-horizon trend
+ EWMA vol + covariance vol-target). Pre-registered in PRE_REGISTER.md §3e.
Replicates fa-quant 1.3.0 trend.py target_weights() exactly; params frozen
target_vol=0.12, max_weight=0.25. Weekly rebalance: signal at last close
before rebalance day; execute at rebalance-day adjusted open; 2% cash buffer.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, weekly_returns

SYMBOLS = ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "LQD", "GLD", "DBC", "VNQ"]
LOOKBACKS = (21, 63, 126, 252)
HALFLIFE = 42
COV_LB = 126
TARGET_VOL = 0.12
MAX_W = 0.25
WARMUP = max(LOOKBACKS) + 1  # 253

close = {}
open_adj = {}
for s in SYMBOLS:
    df = pd.read_csv(f"{s}_ohlc.csv", index_col=0, parse_dates=True).sort_index()
    close[s] = df["Adj Close"]
    open_adj[s] = df["Open"] * df["Adj Close"] / df["Close"]
CLOSE = pd.DataFrame(close).sort_index()
OPENA = pd.DataFrame(open_adj).sort_index()
# common calendar: union of trading days (all ETFs share SPY calendar)
CAL = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True).index
CLOSE = CLOSE.reindex(CAL)
OPENA = OPENA.reindex(CAL)
RET = CLOSE.pct_change(fill_method=None)

def target_weights(signal_date):
    """fa-quant target_weights() at close of signal_date."""
    sub = CLOSE.loc[:signal_date]
    if len(sub) < WARMUP:
        return pd.Series(0.0, index=SYMBOLS)
    c = sub
    sig = (pd.concat([np.sign(c.iloc[-1] / c.iloc[-1 - lag] - 1)
                      for lag in LOOKBACKS], axis=1)
            .mean(axis=1, skipna=False).clip(lower=0))
    rets = c.pct_change(fill_method=None)
    vol = rets.ewm(halflife=HALFLIFE).std().iloc[-1] * np.sqrt(252)
    elig = (sig > 0) & (vol > 0) & np.isfinite(vol)
    elig &= rets.tail(COV_LB).notna().all()
    elig &= c.tail(WARMUP).notna().all()
    syms = list(c.columns[elig])
    w = pd.Series(0.0, index=SYMBOLS)
    if not syms or len(rets.tail(COV_LB)) < 2:
        return w
    raw = (sig[syms] / vol[syms]).to_numpy()
    cov = rets[syms].tail(COV_LB).cov().to_numpy() * 252
    var = float(raw @ cov @ raw)
    if not np.isfinite(var) or var <= 0:
        return w
    w.loc[syms] = np.minimum(raw * TARGET_VOL / np.sqrt(var), MAX_W)
    if w.sum() > 1:
        w = w / w.sum()
    return w * 0.98  # 2% cash buffer

# rebalance days: first trading day of each week (Mon normally)
reb_days = []
for d in CAL:
    if len(reb_days) == 0 or d - reb_days[-1] >= pd.Timedelta(days=4):
        # first day of a new week: weekday Mon (0) or first day after a gap
        if d.weekday() == 0 or (reb_days and (d - reb_days[-1]).days >= 4):
            reb_days.append(d)
# simpler robust rule: group by ISO week, take first trading day of each week
weeks = {}
for d in CAL:
    y, wk, _ = d.isocalendar()
    weeks.setdefault((y, wk), []).append(d)
reb_days = sorted(v[0] for v in weeks.values())
# keep only rebalances where warmup satisfied at the prior close
first_sig = CAL[WARMUP - 1]  # 253rd close
reb_days = [d for d in reb_days if d > first_sig]
print("first rebalance:", reb_days[0].date(), "last:", reb_days[-1].date(), "n:", len(reb_days))

# build daily strategy returns
strat_daily = pd.Series(0.0, index=CAL)
cost_day = {}
prev_w = pd.Series(0.0, index=SYMBOLS)
prev_close = CLOSE.shift(1)
legs = 0
for rb in reb_days:
    sig_date = CAL[CAL < rb][-1]
    w = target_weights(sig_date)
    # legs: asset enters a held state it was not in
    for s in SYMBOLS:
        if prev_w[s] < 1e-12 and w[s] > 1e-12:
            legs += 1
    turnover = float(np.abs(w - prev_w).sum())
    if turnover > 0:
        cost_day[rb] = turnover * 0.0005
    # days until next rebalance (exclusive of next rb day)
    idx = CAL.get_loc(rb)
    nxt = reb_days[reb_days.index(rb) + 1] if reb_days.index(rb) + 1 < len(reb_days) else CAL[-1] + pd.Timedelta(days=1)
    days = CAL[(CAL >= rb) & (CAL < nxt)]
    for d in days:
        r = 0.0
        for s in SYMBOLS:
            if w[s] <= 1e-12:
                continue
            if d == rb and prev_w[s] <= 1e-12:
                # newly entered at today's open
                ref = OPENA.at[d, s]
            else:
                ref = prev_close.at[d, s]
            if pd.isna(ref) or pd.isna(CLOSE.at[d, s]) or ref == 0:
                continue
            r += w[s] * (CLOSE.at[d, s] / ref - 1)
        strat_daily.at[d] = r
    prev_w = w
strat_daily = strat_daily.loc[reb_days[0]:]
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.at[d] -= c

print("legs:", legs)
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
strat_w = weekly_returns(strat_daily)
spy_w = weekly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_w.index.intersection(spy_w.index)
strat_w, spy_w = strat_w.loc[common], spy_w.loc[common]
out = report("r21-trend-vol-target", strat_daily, strat_w, 52, spy, spy_w, legs,
             f"{reb_days[0].date()}->2026-11-16")
out["n_rebalances"] = len(reb_days)
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_trend_vol_target.json", "w"), indent=2, ensure_ascii=False)
