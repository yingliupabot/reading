"""INDEPENDENT RECHECK of r13-weekend-eth-v6 (drawn with seed 20261109).
Written from PRE_REGISTER only; does NOT import lib. Re-implements:
- EMA/RSI per author's code (simple-mean RSI over last 14 bars)
- Friday 17:00-23:00 UTC entries, 1/ISO-week, 12-bar cooldown
- exits: SL 450bps / TP 750bps (closes), RSI>76 Sat/Sun, Sun>=20:00 / Mon<=03:00 UTC,
  max hold 576 bars (48h); execution at next bar close
- gate math from scratch: 80/20 split by count, Sharpe rf=0, bear = SPY dd>=20% days
Compares to results_eth.json to 3 decimals.
"""
import pandas as pd, numpy as np, json

df = pd.read_pickle('eth5m.pkl').sort_values('dt').reset_index(drop=True)
px = df['close'].to_numpy(dtype=float)
tm = pd.DatetimeIndex(df['dt'])
n = len(px)

# --- indicators (own implementation) ---
def ema_sma(x, p):
    out = np.full(n, np.nan)
    k = 2.0 / (p + 1)
    acc = x[:p].mean()
    out[p - 1] = acc
    for i in range(p, n):
        acc = x[i] * k + acc * (1 - k)
        out[i] = acc
    return out

def rsi_simple(x, p=14):
    out = np.full(n, np.nan)
    d = np.diff(x, prepend=np.nan)
    for i in range(p, n):
        w = d[i - p + 1:i + 1]
        up = np.clip(w, 0, None).mean()
        dn = np.clip(-w, 0, None).mean()
        out[i] = 100.0 if dn == 0 else 100.0 - 100.0 / (1.0 + up / dn)
    return out

e_fast = ema_sma(px, 21)
e_slow = ema_sma(px, 55)
r14 = rsi_simple(px, 14)

wd = tm.weekday.to_numpy()
hr = tm.hour.to_numpy()
iso = tm.isocalendar()
wk = iso['year'].to_numpy() * 100 + iso['week'].to_numpy()

# --- simulation (own state machine) ---
in_pos = False
entry_i = -1
entry_p = np.nan
last_out = -10**9
last_wk = -1
pend_in = False
pend_out = None
trades = []
for i in range(60, n):
    if pend_out is not None and in_pos:
        ex_p = px[i]
        trades.append((entry_i, i, entry_p, ex_p, pend_out))
        in_pos = False
        last_out = i
        pend_out = None
    if pend_in and not in_pos:
        entry_i = i
        entry_p = px[i]
        in_pos = True
        pend_in = False
    if not in_pos:
        if i - last_out < 12:
            continue
        if np.isnan(e_slow[i]) or np.isnan(r14[i]):
            continue
        if wd[i] == 4 and 17 <= hr[i] <= 23 and wk[i] != last_wk:
            if px[i] >= e_slow[i] * 0.985 and 38.0 <= r14[i] <= 72.0:
                pend_in = True
                last_wk = wk[i]
    else:
        chg = (px[i] / entry_p - 1.0) * 10000
        if chg <= -450:
            pend_out = 'stop_loss'
        elif chg >= 750:
            pend_out = 'take_profit'
        elif r14[i] > 76.0 and wd[i] in (5, 6):
            pend_out = 'weekend_rsi_tp'
        elif (wd[i] == 6 and hr[i] >= 20) or (wd[i] == 0 and hr[i] <= 3):
            pend_out = 'weekend_session_end'
        elif i - entry_i >= 576:
            pend_out = 'max_hold_48h'

print('trades:', len(trades))
from collections import Counter
print(Counter(t[4] for t in trades))
trets = np.array([t[3] / t[2] - 1 - 0.001 for t in trades])

# --- daily P&L (exit-date attribution) ---
days = pd.date_range(tm[0].date(), tm[-1].date(), freq='D', tz='UTC')
dret = pd.Series(0.0, index=days)
for (ei, xi, ep, xp, why), r in zip(trades, trets):
    dret.loc[pd.Timestamp(tm[xi].date(), tz='UTC')] += float(r)
dret.index = dret.index.tz_convert(None)

# --- gates from scratch ---
def shp(s, freq):
    s = np.asarray(s, dtype=float)
    s = s[~np.isnan(s)]
    return float(s.mean() / s.std(ddof=1) * np.sqrt(freq)) if len(s) > 1 and s.std(ddof=1) > 0 else None

spy = pd.read_pickle('panel_close.pkl')['SPY'].dropna()
spy_r = spy.pct_change()
spy_d = spy_r.loc[dret.index[0]:dret.index[-1]].dropna()
svals = dret.values
bvals = spy_r.loc[dret.index[0]:dret.index[-1]].dropna().values
k = int(len(svals) * 0.8)
kb = int(len(bvals) * 0.8)
out = {
    'trades': len(trades),
    'screen_strat': shp(svals[:k], 365), 'screen_spy': shp(bvals[:kb], 252),
    'hold_strat': shp(svals[k:], 365), 'hold_spy': shp(bvals[kb:], 252),
    'full_strat': shp(svals, 365), 'full_spy': shp(bvals, 252),
    'strat_cum': float((1 + dret).prod() - 1),
    'spy_cum': float((1 + spy_r.loc[dret.index[0]:dret.index[-1]].dropna()).prod() - 1),
}
# bear segment: SPY drawdown >= 20% days, strategy daily returns on those days
dd = spy / spy.cummax() - 1
bear_days = dd[dd <= -0.20].index
common = dret.index.intersection(bear_days)
out['bear_n'] = int(len(common))
out['bear_strat'] = shp(dret.loc[common].values, 252)
out['bear_spy'] = shp(spy_r.loc[common].values, 252)
print(json.dumps(out, indent=1))

orig = json.load(open('results_eth.json'))
print('--- comparison vs backtest_eth.py (orig) ---')
pairs = [
    ('screen strat', out['screen_strat'], orig['screen']['strat_sharpe']),
    ('screen spy', out['screen_spy'], orig['screen']['spy_sharpe']),
    ('holdout strat', out['hold_strat'], orig['holdout']['strat_sharpe']),
    ('holdout spy', out['hold_spy'], orig['holdout']['spy_sharpe']),
    ('bear strat', out['bear_strat'], orig['bear']['strat_sharpe']),
    ('bear spy', out['bear_spy'], orig['bear']['spy_sharpe']),
    ('full strat', out['full_strat'], orig['full']['strat_sharpe']),
    ('full spy', out['full_spy'], orig['full']['spy_sharpe']),
    ('strat cum', out['strat_cum'], orig['full']['strat_cum']),
    ('spy cum', out['spy_cum'], orig['full']['spy_cum']),
]
ok = True
for name, a, b in pairs:
    d = abs(a - b)
    flag = 'OK' if d < 0.001 else 'MISMATCH'
    if d >= 0.001:
        ok = False
    print(f'{name}: recheck={a:.4f} orig={b:.4f} diff={d:.4f} {flag}')
print('trades recheck:', out['trades'], 'orig legs/2:', orig['legs'] // 2)
print('ALL MATCH' if ok and out['trades'] == orig['legs'] // 2 else 'DISCREPANCY - INVESTIGATE')
json.dump(out, open('recheck_eth.json', 'w'), indent=1)
