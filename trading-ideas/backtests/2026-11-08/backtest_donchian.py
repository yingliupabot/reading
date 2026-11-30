import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

df = pd.read_pickle('qqq_btc_raw.pkl')
qqq = df['Adj Close']['QQQ'].dropna()
btc = df['Adj Close']['BTC-USD'].dropna()
# align on QQQ trading calendar, BTC forward-filled to last available close
start = pd.Timestamp('2014-09-17')
qqq = qqq[qqq.index >= start]
cal = qqq.index
btc_al = btc.reindex(cal, method='ffill')
assert btc_al.notna().all()
spy = lib.load_daily('SPY'); spy = spy[(spy.index >= start) & (spy.index <= qqq.index.max())]
# align SPY to same calendar (SPY and QQQ share trading days; intersect)
idx = qqq.index.intersection(spy.index)
qqq, btc_al, spy = qqq.loc[idx], btc_al.loc[idx], spy.loc[idx]

W = 20
rq = qqq.pct_change(); rb = btc_al.pct_change(); rs = spy.pct_change()
# Donchian breakout: close > max of prior W closes
uq = qqq.rolling(W).max().shift(1); ub = btc_al.rolling(W).max().shift(1)
sig_q = (qqq > uq).fillna(False); sig_b = (btc_al > ub).fillna(False)
# state at close t, executed at close t+1 -> position for day t+1 return
state = pd.Series(0, index=idx, dtype=int)  # 0 cash, 1 QQQ, 2 BTC
state = np.where(sig_q, 1, np.where(sig_b, 2, 0))
state = pd.Series(state, index=idx)
pos = state.shift(1).fillna(0)  # position held during day t (decided at close t-1)
pos = pos.astype(int)
# strategy daily returns
ret = pd.Series(0.0, index=idx)
ret[pos == 1] = rq[pos == 1]
ret[pos == 2] = rb[pos == 2]
# costs: switch = change of position; sell old 5bps + buy new 5bps; to cash only sell
chg = pos.diff().fillna(0) != 0
# number of legs: each change counts sell+buy except to-cash (1) and from-cash (1)
n_trades = 0
prev = 0
for p in pos:
    if p != prev:
        n_trades += 2 if (prev != 0 and p != 0) else 1
    prev = p
cost = pd.Series(0.0, index=idx)
cost[chg] = 0.0005 * np.where((pos[chg] != 0) & (pos.shift(1)[chg] != 0), 2, 1)
ret = ret - cost
# warm-up: first W days cash already (pos=0 via shift; signals NaN -> 0)
rep = lib.report('r12-qqq-btc-donchian', ret, ret, 252, spy, rs, n_trades,
                 '2014-09-17->2026-11-06', strat_freq=252, spy_freq=252)
rep['switches'] = int(chg.sum())
rep['days_qqq'] = int((pos == 1).sum()); rep['days_btc'] = int((pos == 2).sum()); rep['days_cash'] = int((pos == 0).sum())
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_donchian.json','w'), indent=1, default=str)
