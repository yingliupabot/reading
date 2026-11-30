import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

close = pd.read_pickle('ndx_close.pkl')
tickers = [l.strip() for l in open('ndx_tickers.txt') if l.strip()]
close = close[tickers]
ret = close.pct_change()  # default pad: NaN closes (pre-listing) -> 0 return; handled by NaN checks below
cal = close.index[(close.index >= '2007-01-03') & (close.index <= '2026-10-30')]
close = close.loc[cal]; ret = ret.loc[cal]
n = len(cal)

# per-stock state machine; active[t, i] = 1 if stock i held on day t
active = np.zeros((n, len(tickers)), dtype=bool)
entries = np.zeros((n, len(tickers)), dtype=bool)
exits = np.zeros((n, len(tickers)), dtype=bool)
n_buys = 0
for j, t in enumerate(tickers):
    px = close[t].values
    high52 = pd.Series(px).rolling(252, min_periods=252).max().values
    state = 0  # 0 idle, 1 armed, 2 holding
    low_post = np.nan; high_trig = np.nan; entry_i = -1
    for i in range(n):
        if np.isnan(px[i]) or np.isnan(high52[i]):
            if state == 1:
                pass  # stay armed, low unchanged (no price)
            continue
        if state == 0:
            if px[i] <= 0.80 * high52[i]:
                state = 1; low_post = px[i]; high_trig = high52[i]
        elif state == 1:
            low_post = min(low_post, px[i])
            if px[i] > low_post + 0.5 * (high_trig - low_post):
                # buy signal at close i; execute at close i+1
                if i + 1 < n and not np.isnan(px[i + 1]):
                    entries[i + 1, j] = True
                    state = 2; entry_i = i + 1
                else:
                    state = 0
        elif state == 2:
            if i - entry_i >= 126:
                # exit signal at close i; execute at close i+1
                if i + 1 < n:
                    exits[i + 1, j] = True
                state = 0
    # fill active from entries/exits
    held = False
    for i in range(n):
        if entries[i, j]: held = True; n_buys += 1
        if exits[i, j]: held = False
        active[i, j] = held
    # note: exits executed at close i+1 means the position is held through day i (exit day's return excluded)
    # our loop marks active False starting the exit day; the exit day's return is not earned. Consistent with T+1 execution.

n_exits = int(exits.sum())
print('buys:', n_buys, 'exits:', n_exits, 'open at end:', int(active[-1].sum()))
# daily strategy return = equal-weighted mean of active positions' daily returns; 0 if none active
R = ret.values
R = np.where(np.isnan(R), 0.0, R)
act = active.astype(float)
cnt = act.sum(axis=1)
strat = np.where(cnt > 0, (R * act).sum(axis=1) / np.maximum(cnt, 1), 0.0)
# costs: 0.0005 * (entries+exits)/n_active that day
trades_today = entries.sum(axis=1) + exits.sum(axis=1)
cost = np.where(cnt > 0, 0.0005 * trades_today / np.maximum(cnt, 1), 0.0)
strat = strat - cost
strat = pd.Series(strat, index=cal)
legs = int(n_buys + n_exits)
spy_close = pd.read_pickle('panel_close.pkl')['SPY'].loc[cal]
spy_ret = spy_close.pct_change()
spy_m = lib.monthly_returns(spy_ret.loc[strat.index])
rep = lib.report('r12-halfback-6m', strat, lib.monthly_returns(strat), 12,
                 spy_close.loc[strat.index], spy_m, legs,
                 '2007-01-03->2026-10-30', strat_freq=12, spy_freq=12)
rep['buys'] = int(n_buys); rep['exits'] = n_exits
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_halfback_6m.json','w'), indent=1, default=str)
