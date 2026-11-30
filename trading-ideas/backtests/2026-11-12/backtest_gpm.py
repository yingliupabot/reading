"""r16-gpm: Generalized Protective Momentum (Keuning & Keller, BestFolio 2026-10-12 rewrite).
Pre-registered in PRE_REGISTER.md. Monthly: score = mean of 1/3/6/12m returns x
(1 - corr vs 12-asset EW portfolio, 12m monthly corr); protection share =
(12-n)/6 where n = # positive scores; top-3 share the rest equally; protection
leg = higher-scored of IEF/SHV (corr vs same 12-asset EW reference, pre-registered
assumption). Month-end signal, next trading day close execution.
Execution convention (textbook): holdings earn from the trading day AFTER the
execution day; cost subtracted on the execution day.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

def next_td(idx, d):
    """First trading day strictly after date d (clamped to last available day)."""
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]


RISK = ["SPY", "QQQ", "IWM", "VGK", "EWJ", "EEM", "VNQ", "DBC", "GLD", "HYG", "LQD", "TLT"]
PROT = ["IEF", "SHV"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in RISK + PROT + ["BIL"]}
spy_px = px["SPY"]

me = {t: s.resample("M").last() for t, s in px.items()}
mret = {t: me[t].pct_change() for t in px}
ew12 = pd.DataFrame({t: mret[t] for t in RISK}).mean(axis=1)

def mom(t, m):
    return float(np.mean([me[t].loc[m] / me[t].shift(n).loc[m] - 1 for n in [1, 3, 6, 12]]))

def corr12(t, m):
    w = ew12.loc[:m].iloc[-12:]
    s = mret[t].loc[:m].iloc[-12:]
    df = pd.concat([s, w], axis=1).dropna()
    if len(df) < 6:
        return 0.0
    return float(df.iloc[:, 0].corr(df.iloc[:, 1]))

months = me["SPY"].index
decisions = [m for m in months if m >= pd.Timestamp("2008-12-31") and m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

dret = {t: s.pct_change().reindex(spy_px.index).fillna(0.0) for t, s in px.items()}

holdings = {}
prev_w = {}
trades = 0
for m in decisions:
    score = {t: mom(t, m) * (1 - corr12(t, m)) for t in RISK}
    n = sum(1 for v in score.values() if v > 0)
    prot_share = min((12 - n) / 6.0, 1.0)
    risk_share = 1.0 - prot_share
    top3 = sorted(RISK, key=lambda f: score[f], reverse=True)[:3]
    pscore = {t: mom(t, m) * (1 - corr12(t, m)) for t in PROT}
    pleg = max(PROT, key=lambda f: pscore[f])
    w = {}
    for f in top3:
        w[f] = risk_share / 3
    if prot_share > 0:
        w[pleg] = w.get(pleg, 0.0) + prot_share
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("trades:", trades)

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_w = {}
dec_sorted = sorted(holdings)
for i, m in enumerate(dec_sorted):
    w = holdings[m]
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    exec_day = next_td(spy_px.index, m)
    cost_day[exec_day] = (buys + sells) * 0.0005
    nxt_m = dec_sorted[i + 1] if i + 1 < len(dec_sorted) else pd.Timestamp("2026-11-30")
    nxt_exec = next_td(spy_px.index, nxt_m)
    days = spy_px.index[(spy_px.index > exec_day) & (spy_px.index <= nxt_exec)]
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

out = report("r16-gpm", strat_daily, strat_m, 12, spy_px, spy_m, trades, "2009-01->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_gpm.json", "w"), indent=2, ensure_ascii=False)
