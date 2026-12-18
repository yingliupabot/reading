"""Rescues r651b r650b r652b r654b r427b. See PRE_REGISTER_rescue.md"""
import numpy as np, pandas as pd
import common_bt as cb
exec(open("backtest_batch2.py").read().split("# r647")[0])  # helpers + data


def open_pos(entry_sig, exit_sig, df):
    pos = pd.Series(0.0, index=df.index); cur = 0
    for i in range(len(df)):
        if i > 0:
            if cur == 0 and entry_sig.iloc[i-1]: cur = 1
            elif cur == 1 and exit_sig.iloc[i-1]: cur = 0
        pos.iloc[i] = cur
    return pos

# r651b
d = QQQ["Close"].diff()
up = d.clip(lower=0).rolling(3).mean(); dn = (-d.clip(upper=0)).rolling(3).mean()
cutler = 100 - 100 / (1 + up / dn.replace(0, np.nan))
rsi3 = wilder_rsi(QQQ["Close"], 3)
open_r = (QQQ["Open"].shift(-1) / QQQ["Open"] - 1).shift(1)
pos = open_pos(cutler < 10, rsi3 > 55, QQQ)
legs = int((pos.diff().abs() > 0).sum())
finish_daily("r651b", lambda bps: pos_returns(pos.shift(1), open_r, bps), legs, {"id": "r651b", "turnover_total": legs})

# r650b
ema100 = QQQ["Close"].ewm(span=100, adjust=False).mean()
tp = (QQQ["High"] + QQQ["Low"] + QQQ["Close"]) / 3
vwap10 = (tp * QQQ["Volume"]).rolling(10).sum() / QQQ["Volume"].rolling(10).sum()
entry = ((rsi3 < 22) & (ema100 > ema100.shift(5)) & (QQQ["Close"] <= 0.99 * vwap10)) | (cutler < 10)
pos = open_pos(entry, rsi3 > 55, QQQ)
legs = int((pos.diff().abs() > 0).sum())
finish_daily("r650b", lambda bps: pos_returns(pos.shift(1), open_r, bps), legs, {"id": "r650b", "turnover_total": legs})

# r652b inverted Markov
r20 = SPY["Close"].pct_change(20)
state = pd.Series(1, index=SPY.index); state[r20 <= -0.05] = 0; state[r20 >= 0.05] = 2; state[r20.isna()] = -1
pos = pd.Series(0.0, index=SPY.index); counts = np.zeros((3, 3)); prev = None; nobs = 0
for i in range(len(SPY)):
    s = state.values[i]
    if s >= 0 and prev is not None and prev >= 0: counts[prev, s] += 1; nobs += 1
    if s >= 0 and nobs >= 252 and counts[s].sum() > 0:
        p = counts[s] / counts[s].sum(); pos.iloc[i] = -(p[2] - p[0])
    prev = s if s >= 0 else prev
held = pos.shift(1); legs = int((held.diff().abs() > 0.01).sum()); turnover = float(held.diff().abs().sum())
finish_daily("r652b", lambda bps: pos_returns(held, spy_r, bps), legs, {"id": "r652b", "has_short": True, "turnover_total": turnover})

# r654b EWA long only
ma = EWA["Close"].rolling(20).mean(); sd = EWA["Close"].rolling(20).std(); z = (EWA["Close"] - ma) / sd
pos = pd.Series(0.0, index=EWA.index); cur = 0
for i in range(20, len(EWA)):
    if cur == 0 and z.iloc[i] < -2: cur = 1
    elif cur == 1 and z.iloc[i] >= 0: cur = 0
    pos.iloc[i] = cur
held = pos.shift(1); legs = int((held.diff().abs() > 0).sum())
finish_daily("r654b", lambda bps: pos_returns(held, EWA["Close"].pct_change(), bps), legs, {"id": "r654b", "turnover_total": legs})

# r427b CAA-DEF weighted mu
from scipy.optimize import minimize
UNI = ["SPY", "EFA", "EEM", "QQQ", "EWJ", "HYG", "IEF", "BIL"]
panel = cb.load_panel(UNI, start="2006-01-01", end="2026-12-17")
me = panel.resample("M").last(); dret = panel.pct_change()
rows = {}
for dt in me.index:
    if len(me.loc[:dt].dropna()) < 14: continue
    mu = []
    for t in UNI:
        s = me[t].loc[:dt].dropna()
        r = [s.iloc[-1] / s.iloc[-1-k] - 1 for k in (1, 3, 6, 12)]
        mu.append((12*r[0] + 4*r[1] + 2*r[2] + r[3]) / 19)
    mu = np.array(mu)
    dr = dret.loc[:dt].tail(252).dropna()
    if len(dr) < 200: continue
    Sig = np.cov(dr[UNI].values.T) * 252
    bounds = [(0, 0.25) if t not in ("IEF", "BIL") else (0, 1) for t in UNI]
    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
    best = None
    for lam in np.concatenate([[0], np.logspace(-3, 3, 61)]):
        r = minimize(lambda w: -(mu @ w - lam * w @ Sig @ w), np.ones(8)/8, bounds=bounds, constraints=cons, method="SLSQP")
        if not r.success: continue
        vol = np.sqrt(r.x @ Sig @ r.x); score = abs(vol - 0.05)
        if best is None or score < best[0]: best = (score, r.x)
    rows[dt] = best[1]
W = pd.DataFrame(rows, index=UNI).T; W.columns = UNI
# monthly finish (copy of batch34 helper)
def run_monthly(panel, weights, spy_close):
    out = {}; legs = turnover = None
    for bps in (5, 10, 20):
        daily, to, lg = cb.strat_daily(panel, weights, cost_bps=bps)
        out[bps] = cb.to_monthly(daily); legs, turnover = lg, to
    spy_m = cb.to_monthly(spy_close.pct_change().dropna())
    idx = [p for p in out[5].index.intersection(spy_m.index) if p.end_time > weights.index[0] + pd.Timedelta(days=20)]
    return {k: v.loc[idx] for k, v in out.items()}, spy_m.loc[idx], legs, turnover / (len(idx)/12)
strat, spy, legs, tpy = run_monthly(panel, W, panel["SPY"])
bear = cb.bear_mask_monthly(panel["SPY"], list(strat[5].index))
out = cb.run_gate(strat[5], spy, freq="M", strat_by_cost={10: strat[10], 20: strat[20]}, turnover_per_year=tpy, bear=bear)
out = cb.add_bear(out, strat[5], spy, bear); out["legs"] = int(legs)
out["cash_convention"] = "long-only"
print("\n=== r427b legs", legs); cb.summarize(out)
cb.write_results("results_r427b.json", out, {"id": "r427b"})
