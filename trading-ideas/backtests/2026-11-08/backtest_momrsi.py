import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

close = pd.read_pickle('panel_close.pkl')
sp500 = [t for t in open('sp500_tickers.txt').read().split() if t in close.columns]
close = close[sp500]
vix = pd.read_pickle('panel_close.pkl')['^VIX'].dropna()
ret = close.pct_change()

# --- RSI(14) Wilder, vectorized over all tickers ---
delta = close.diff()
up = delta.clip(lower=0); dn = (-delta).clip(lower=0)
roll_up = up.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
roll_dn = dn.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
rsi = 100 - 100 / (1 + roll_up / roll_dn.replace(0, np.nan))

# --- momentum returns: 63/126/252 trading days ---
r3 = close / close.shift(63) - 1
r6 = close / close.shift(126) - 1
r12 = close / close.shift(252) - 1

# --- VIX rank: percentile of today's close within past 252 trading days ---
vix_rank = vix.rolling(252).rank(pct=True)

# trading calendar 2007-01-03 .. 2026-10-30
cal = close.index[(close.index >= '2007-01-03') & (close.index <= '2026-10-30')]
close = close.loc[cal]; ret = ret.loc[cal]; rsi = rsi.loc[cal]
r3, r6, r12 = r3.loc[cal], r6.loc[cal], r12.loc[cal]
vix_rank = vix_rank.reindex(cal, method='ffill')
spy_close = pd.read_pickle('panel_close.pkl')['SPY'].loc[cal]
spy_ret = spy_close.pct_change()

# --- simulation ---
screen_every = 10  # trading days
screened = set()
positions = {}  # ticker -> dict(entry_idx, entry_px, entry_day_pos)
cash = 1.0
pos_value = {}  # ticker -> current dollar value (updated daily)
trades = 0
strat_ret = pd.Series(0.0, index=cal)
equity = pd.Series(np.nan, index=cal)
pending_entries = []  # (ticker, exec_day_idx) to buy at close
pending_exits = []    # (ticker, exec_day_idx) to sell at close

for i, day in enumerate(cal):
    # refresh screen every 10 trading days (at close)
    if i % screen_every == 0:
        c3, c6, c12 = r3.iloc[i], r6.iloc[i], r12.iloc[i]
        ok = (c3 >= 0.45) & (c6 >= 0.55) & (c12 >= 0.75)
        cand = c12[ok].dropna().sort_values(ascending=False).head(150)
        screened = set(cand.index)
    # execute pending entries/exits at today's close
    eq_before = cash + sum(pos_value.values())
    for t, _ in pending_entries:
        if t in positions: continue
        alloc = 0.25 * eq_before
        px = close.iat[i, close.columns.get_loc(t)]
        if np.isnan(px) or alloc <= 0: continue
        positions[t] = {'entry_px': px, 'entry_i': i, 'shares': alloc / px}
        pos_value[t] = alloc
        cash -= alloc * (1 + 0.0005)
        trades += 1
    pending_entries = []
    for t, _ in pending_exits:
        if t not in positions: continue
        px = close.iat[i, close.columns.get_loc(t)]
        if np.isnan(px):
            continue
        proceeds = positions[t]['shares'] * px
        cash += proceeds * (1 - 0.0005)
        del positions[t]; del pos_value[t]
        trades += 1
    pending_exits = []
    # mark to market + today's return
    eq_start = cash + sum(pos_value.values())
    # update position values with today's close
    for t in list(positions.keys()):
        px = close.iat[i, close.columns.get_loc(t)]
        if not np.isnan(px):
            pos_value[t] = positions[t]['shares'] * px
    eq_end = cash + sum(pos_value.values())
    strat_ret.iloc[i] = eq_end / eq_start - 1 if eq_start > 0 else 0.0
    equity.iloc[i] = eq_end
    # generate signals at today's close for execution tomorrow (i+1)
    if i + 1 >= len(cal): break
    vr = vix_rank.iloc[i]
    # exits
    for t, p in list(positions.items()):
        px = close.iat[i, close.columns.get_loc(t)]
        if np.isnan(px): continue
        if px >= p['entry_px'] * 1.03 or (i - p['entry_i']) >= 10:
            pending_exits.append((t, i + 1))
    # entries (only if <4 positions after pending exits execute tomorrow... use current count)
    open_n = len(positions) - len(pending_exits)
    if open_n < 4 and not np.isnan(vr) and vr <= 0.70:
        rsi_today = rsi.iloc[i]
        cands = [t for t in screened if t not in positions and t not in [x[0] for x in pending_entries]]
        cands = [t for t in cands if not np.isnan(rsi_today.get(t, np.nan)) and rsi_today[t] < 30]
        # rank candidates by 12m return desc, take up to free slots
        cands.sort(key=lambda t: -r12.iloc[i].get(t, -np.inf))
        for t in cands[:max(0, 4 - open_n)]:
            pending_entries.append((t, i + 1))

strat_ret = strat_ret.dropna()
print('trades:', trades, 'open positions at end:', len(positions))
print('final equity: %.3f' % equity.dropna().iloc[-1])
spy_m = lib.monthly_returns(spy_ret.loc[strat_ret.index])
rep = lib.report('r12-mom-rsi-vix', strat_ret, lib.monthly_returns(strat_ret), 12,
                 spy_close.loc[strat_ret.index], spy_m, trades,
                 '2007-01-03->2026-10-30', strat_freq=12, spy_freq=12)
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_momrsi.json','w'), indent=1, default=str)
