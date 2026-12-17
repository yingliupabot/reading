"""Batch4 2026-12-17: CEFG2 DXJ/EWJ, CEFG3 USCI/SPY, CEFG5 CWB/SPY, CEFG8 QAI/SPY, CEFG4 engulfing."""
import numpy as np, pandas as pd, yfinance as yf
from common_bt import load_panel, strat_daily, to_monthly, bear_mask_monthly, bear_mask_daily, run_gate, add_bear, summarize, write_results

panel = load_panel("SPY DXJ EWJ USCI CWB QAI".split(), start="2005-01-01", end="2026-12-17")
P = panel[panel["SPY"].notna()].sort_index()
spy_m = to_monthly(P["SPY"].pct_change())
me = P.groupby(P.index.to_period("M")).tail(1).index
mc = P.loc[me].copy(); mc.index = mc.index.to_period("M")

def run_monthly(name, w_period, meta, has_short=False):
    w = w_period.copy()
    longs = w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"] = (1 - longs).clip(lower=0)
    pos = {p: i for i, p in enumerate(mc.index)}
    wd = w.copy(); wd.index = [me[pos[p]] for p in w.index]
    res = {bps: strat_daily(P, wd, cost_bps=bps) for bps in (5, 10, 20)}
    by = {bps: to_monthly(res[bps][0]) for bps in res}
    first = w_period.index[0] + 1
    idx = pd.PeriodIndex([p for p in by[5].index if first <= p <= pd.Period("2026-11", "M")])
    strat, spy = by[5].loc[idx], spy_m.loc[idx]
    by = {bps: by[bps].loc[idx] for bps in by}
    bear = bear_mask_monthly(P["SPY"], idx); turn, legs = res[5][1], res[5][2]
    # constant-target monthly rebalance legs
    legs = int(2 * len(idx)) if has_short else int(2 * len(idx))
    yrs = len(idx) / 12
    out = run_gate(strat, spy, freq="M", turnover_per_year=turn / yrs, strat_by_cost=by, bear=bear, has_short=has_short)
    out = add_bear(out, strat, spy, bear)
    out.update(legs=legs, turnover_per_year=turn / yrs, cost_drag_bps_per_year=turn / yrs * 5,
               cash_convention="CASH=max(0,1-long_exposure); short rebate=0; borrow 0.5%/yr")
    print("==", name, len(idx), idx[0], idx[-1], "legs", legs); summarize(out)
    write_results("results_%s.json" % name, out, meta)

specs = [("CEFG2", {"DXJ": 1.0, "EWJ": -1.0}, "2010-04", True),
         ("CEFG3", {"USCI": 0.5, "SPY": 0.5}, "2010-08", False),
         ("CEFG5", {"CWB": 1.0, "SPY": -1.0}, "2009-04", True),
         ("CEFG8", {"QAI": 0.5, "SPY": 0.5}, "2009-03", False)]
for name, weights, start, hs in specs:
    periods = [p for p in mc.index if pd.Period(start, "M") <= p <= pd.Period("2026-10", "M")
               and all(pd.notna(mc.loc[p, t]) for t in weights)]
    w = pd.DataFrame(0.0, index=pd.PeriodIndex(periods), columns=list(weights) + ["CASH"])
    for t, wt in weights.items(): w[t] = wt
    run_monthly(name, w, {"id": name, "weights": weights, "start": start}, has_short=hs)

# CEFG4 bullish engulfing nine sectors, hold 5d, equal weight active
sectors = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
panel2 = load_panel(sectors + ["SPY"], start="2005-01-01", end="2026-12-17")
P2 = panel2[panel2["SPY"].notna()].sort_index()
active = pd.DataFrame(False, index=P2.index, columns=sectors)
nsig = 0
for t in sectors:
    df = yf.download(t, start="2005-01-01", end="2026-12-17", auto_adjust=False, progress=False)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df = df.reindex(P2.index)
    scale = (df["Adj Close"] / df["Close"]).fillna(1.0)
    o, c = df["Open"] * scale, df["Adj Close"]
    sig = (c.shift(1) < o.shift(1)) & (c > o) & (o <= c.shift(1)) & (c >= o.shift(1)) & (c.shift(1) < c.shift(6))
    nsig += int(sig.sum())
    # hold days t+1..t+5
    hold = pd.Series(False, index=P2.index)
    idxs = np.where(sig.fillna(False).values)[0]
    for i in idxs:
        hold.iloc[i+1:i+6] = True
    active[t] = hold.values
print("CEFG4 signals", nsig)
W = pd.DataFrame(0.0, index=P2.index, columns=sectors + ["CASH"])
cnt = active.sum(axis=1)
for t in sectors:
    W[t] = np.where(active[t] & (cnt > 0), 1.0 / cnt.replace(0, np.nan), 0.0)
W = W.fillna(0.0)
longs = W.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
W["CASH"] = (1 - longs).clip(lower=0)
W = W.loc["2006-01-01":"2026-12-16"]
dec_dates, dec_rows = [], []
for d in W.index:
    i = P2.index.get_loc(d); dec_dates.append(P2.index[i-1]); dec_rows.append(W.loc[d].values)
wd = pd.DataFrame(dec_rows, index=pd.DatetimeIndex(dec_dates), columns=W.columns)
res = {bps: strat_daily(P2, wd, cost_bps=bps) for bps in (5, 10, 20)}
s, turn, legs = res[5]; s = s.loc["2006-01-01":"2026-12-16"]
spy = P2["SPY"].pct_change().loc[s.index]
by = {bps: res[bps][0].loc[s.index] for bps in res}
bear = bear_mask_daily(P2["SPY"], s.index); yrs = len(s) / 252
out = run_gate(s, spy, freq="D", turnover_per_year=turn / yrs, strat_by_cost=by, bear=bear)
out = add_bear(out, s, spy, bear)
out.update(legs=int(legs), turnover_per_year=turn / yrs, cost_drag_bps_per_year=turn / yrs * 5,
           cash_convention="CASH=max(0,1-long_exposure); short rebate=0", signals=int(nsig))
print("== CEFG4", len(s), "legs", legs); summarize(out)
write_results("results_CEFG4.json", out, {"id": "CEFG4-bullish-engulfing-sectors",
    "rule": "9 SPDR bullish engulfing + 5d down background, hold 5d equal-weight active, cash else"})
print("batch4 done")
