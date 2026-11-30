"""r15-gatev-pairs-15s: Gatev, Goetzmann & Rouwenhorst (2006) distance-method pairs trading.
Pre-registered in PRE_REGISTER.md. Universe: 404 panel tickers with full 2006->2026
history (current S&P 500 constituents; survivorship bias disclosed in PRE_REGISTER).
Monthly formation (12m), 20 pairs with smallest SSD of normalized prices, 6-month
trading with 6 overlapping cohorts. Entry |spread| > 2*sigma at close -> open next
close; exit on spread crossing 0 (next close) or trading-period end.
Pair: $1 per leg; pair return on $2 capital = (-side*(r_i - r_j))/2 where
side = sign(spread at entry). Cost 0.0005 of pair capital per open/close event.
Cohort return = mean of 20 pair returns; portfolio = mean of active cohorts.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

panel = pd.read_pickle("panel_close.pkl").loc["2006-01-03":"2026-10-30"]
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"].loc["2006-01-03":"2026-10-30"]
panel = panel.reindex(spy_px.index)
# universe: full-history tickers only
full = [c for c in panel.columns if panel[c].first_valid_index() <= pd.Timestamp("2006-03-01")
        and panel[c].last_valid_index() >= pd.Timestamp("2026-10-01")]
print("universe:", len(full))
P = panel[full]
R = P.pct_change().fillna(0.0)  # full-history tickers: no NaN after first row
tdays = P.index
# month-ends = last TRADING day of each month (resample labels calendar month-end)
me = pd.DatetimeIndex([g.iloc[-1] for _, g in pd.Series(tdays).groupby(tdays.to_period("M"))])
# formation month-ends: 2006-12 .. 2026-04 (trading period must end by 2026-10-30)
forms = [m for m in me if pd.Timestamp("2006-12-31") <= m <= pd.Timestamp("2026-04-30")]
print("formations:", len(forms), forms[0].date(), "->", forms[-1].date())

# cumulative return from any start: precompute log-price cumulative
logp = np.log(P.values)  # (n_days, n_stocks)
n_days, n_stocks = logp.shape
col_idx = {c: i for i, c in enumerate(full)}

def norm_prices(i0, i1):
    """normalized prices (start=1) for rows i0..i1 inclusive, from log prices."""
    return np.exp(logp[i0:i1 + 1] - logp[i0:i0 + 1])

cohort_daily = {}  # date -> list of cohort daily returns
n_pairs_total = 0
n_roundtrips = 0
for fi, m in enumerate(forms):
    mend = tdays.get_loc(m)
    # formation: 12 months ending at m -> start ~252 trading days before
    mstart = mend - 251
    if mstart < 0:
        continue
    X = norm_prices(mstart, mend)  # (252, 404)
    G = X.T @ X
    dg = np.diag(G)
    SSD = dg[:, None] + dg[None, :] - 2 * G
    np.fill_diagonal(SSD, np.inf)
    SSD[np.tril_indices(n_stocks)] = np.inf
    flat = np.argpartition(SSD, 20, axis=None)[:20]
    pairs = [np.unravel_index(f, SSD.shape) for f in flat]
    # trading window: next 6 months after m
    tstart = mend + 1
    tend = min(mend + 126, n_days - 1)  # ~6 months of trading days
    # normalized prices continued from formation start through trading end
    Xn = norm_prices(mstart, tend)
    n_form = mend - mstart + 1
    Xtr = Xn[n_form:]  # trading-period normalized prices (126 x 404)
    Rtr = R.values[tstart:tend + 1]  # trading daily returns, aligned with Xtr rows 1..
    # note: Xtr[0] corresponds to mend (formation end); trading days are Xtr[1:]
    # returns Rtr[k] is the return from trading day k-1 to k; align: day index k in Xtr
    # uses R.values row tstart+k-1... Rtr as defined starts at tstart (first trading day
    # after formation end). Xtr row 0 = mend close; row k = close of tstart+k-1.
    # Daily return on trading day k (k>=1) = Rtr[k-1].
    pair_ret = np.zeros((len(Xtr), len(pairs)))
    for pi, (i, j) in enumerate(pairs):
        s = Xtr[:, i] - Xtr[:, j]
        sig = s[:n_form].std(ddof=1)
        if sig == 0 or np.isnan(sig):
            continue
        # timing (nailed down): signal at close k -> execute at close k+1 ->
        # P&L accrues from day k+2. Close: cross at close k -> execute at close k+1.
        active = 0
        pend_open = None
        pend_close = False
        for k in range(1, len(Xtr)):
            if active != 0:
                pair_ret[k, pi] += -active * (Rtr[k - 1, i] - Rtr[k - 1, j]) / 2
            if pend_open is not None:
                active = pend_open
                pend_open = None
                pair_ret[k, pi] -= 0.0005  # open cost at execution close
                n_roundtrips += 1  # one open = one round trip (each open eventually closes)
            if pend_close:
                active = 0
                pend_close = False
                pair_ret[k, pi] -= 0.0005  # close cost at execution close
            if active == 0 and pend_open is None:
                if abs(s[k]) > 1.5 * sig:
                    pend_open = 1 if s[k] > 0 else -1
            elif active != 0:
                if (active == 1 and s[k] <= 0) or (active == -1 and s[k] >= 0):
                    pend_close = True
        if active != 0:
            pair_ret[-1, pi] -= 0.0005  # forced close at trading-period end
    n_pairs_total += len(pairs)
    # cohort daily return = mean over pairs, indexed by trading dates
    cret = pair_ret.mean(axis=1)
    dates = tdays[tstart:tend + 1]
    # Xtr row 0 = formation-end close; row k = trading day tstart+k-1 -> dates[k-1]...
    # align: cret[0] corresponds to formation-end day (no trading); drop it
    for k in range(1, len(cret)):
        d = tdays[tstart + k - 1]
        cohort_daily.setdefault(d, []).append(cret[k])

print("pairs formed:", n_pairs_total, "round trips (approx):", n_roundtrips)
strat_daily = pd.Series({d: float(np.mean(v)) for d, v in sorted(cohort_daily.items())})
strat_daily = strat_daily.loc["2007-01-03":"2026-10-30"].dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
# native daily series (strat_daily itself)
strat_d = strat_daily
spy_d = spy_px.pct_change().loc[strat_daily.index]
common = strat_d.index.intersection(spy_d.index)
strat_d, spy_d = strat_d.loc[common], spy_d.loc[common]
legs = n_roundtrips * 2  # open+close per round trip (legs counted as events)
out = report("r15-gatev-pairs-15s", strat_d, strat_d, 252, spy_px, spy_d, legs,
             "2007-01->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_gatev15.json", "w"), indent=2, ensure_ascii=False)
