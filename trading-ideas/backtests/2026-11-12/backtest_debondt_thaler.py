"""r16-debondt-thaler-3y: De Bondt & Thaler (1985) 3-year long-term reversal.
Pre-registered in PRE_REGISTER.md. Monthly: 36m formation (stock 36m return minus
SPY 36m return); long worst 35 / short best 35, equal weight; 36m hold; monthly
rolling overlapping portfolios (Jegadeesh-Titman style). Portfolio monthly return
= mean over active sleeves of (mean long monthly ret - mean short monthly ret)/2.
Daily returns built the same way from daily panel returns (sleeve weights fixed
at formation, legs equal-weighted within sleeve each day via nanmean).
Cost: each month one sleeve opens (1/36 of capital) and one closes -> traded
notional 2/36, x 5bps one-way, subtracted on the first trading day of the month.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

panel = pd.read_pickle("panel_close.pkl")
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

# align panel to SPY calendar
panel = panel.reindex(spy_px.index)
me = panel.resample("M").last()
spy_me = spy_px.resample("M").last()

# 36m formation excess returns at each month-end
f36 = me / me.shift(36) - 1
spy36 = spy_me / spy_me.shift(36) - 1
excess = f36.sub(spy36, axis=0)

months = me.index
formations = [m for m in months if m >= pd.Timestamp("2009-01-31") and m <= pd.Timestamp("2026-10-31")]
print("formations:", len(formations), formations[0].date(), "->", formations[-1].date())

# legs per formation + holding windows (daily)
dret = panel.pct_change()
dret_np = dret.to_numpy(dtype=float)
tickers = list(panel.columns)
tix = {t: i for i, t in enumerate(tickers)}
spy_idx = spy_px.index

accum = np.zeros(len(spy_idx))
active = np.zeros(len(spy_idx))
legs = 0
closes = 0
for m in formations:
    row = excess.loc[m].dropna()
    if len(row) < 70:
        continue
    srt = row.sort_values()
    longs = [tix[t] for t in srt.index[:35]]
    shorts = [tix[t] for t in srt.index[-35:]]
    legs += 70
    # holding window: first trading day after m .. first trading day after m+36m
    start = spy_idx.searchsorted(m, side="right")
    end_m = m + pd.DateOffset(months=36)
    end = spy_idx.searchsorted(end_m, side="right")
    end = min(end, len(spy_idx))
    if end <= start:
        continue
    sub = dret_np[start:end]
    with np.errstate(all="ignore"):
        lr = np.nanmean(sub[:, longs], axis=1)
        sr = np.nanmean(sub[:, shorts], axis=1)
    sleeve = (lr - sr) / 2.0
    sleeve = np.where(np.isnan(sleeve), 0.0, sleeve)
    accum[start:end] += sleeve
    active[start:end] += 1
    if end_m <= spy_idx[-1]:
        closes += 70
legs += closes
print("legs (opens+closes):", legs)

strat_daily = pd.Series(np.where(active > 0, accum / np.maximum(active, 1), np.nan),
                        index=spy_idx).dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

# cost: 2/36 of capital traded per month x 5bps, on first trading day of each month
cost = (2.0 / 36) * 0.0005
for m in formations:
    d = spy_idx[spy_idx.searchsorted(m, side="right")]
    if d in strat_daily.index:
        strat_daily.loc[d] -= cost

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r16-debondt-thaler-3y", strat_daily, strat_m, 12, spy_px, spy_m, legs,
             "2009-02->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_debondt_thaler.json", "w"), indent=2, ensure_ascii=False)
