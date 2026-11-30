import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

df = pd.read_pickle('qqq_btc_raw.pkl')
qqq = df['Adj Close']['QQQ'].dropna()
btc = df['Adj Close']['BTC-USD'].dropna()
start = pd.Timestamp('2014-09-17')
qqq = qqq[qqq.index >= start]
btc_al = btc.reindex(qqq.index, method='ffill')
assert btc_al.notna().all()
spy = lib.load_daily('SPY'); spy = spy[(spy.index >= start) & (spy.index <= qqq.index.max())]
idx = qqq.index.intersection(spy.index)
qqq, btc_al, spy = qqq.loc[idx], btc_al.loc[idx], spy.loc[idx]

rq = qqq.pct_change(); rb = btc_al.pct_change(); rs = spy.pct_change()
hi20_q = qqq.rolling(20).max().shift(1); hi20_b = btc_al.rolling(20).max().shift(1)
lo10_q = qqq.rolling(10).min().shift(1); lo10_b = btc_al.rolling(10).min().shift(1)
q_break = (qqq > hi20_q).fillna(False); b_break = (btc_al > hi20_b).fillna(False)
q_exit = (qqq < lo10_q).fillna(False); b_exit = (btc_al < lo10_b).fillna(False)

# state machine decided at close t, executed (position) for day t+1
state = np.zeros(len(idx), dtype=int)  # 0 cash, 1 QQQ, 2 BTC
cur = 0
for i in range(len(idx)):
    if cur == 1:
        if q_exit.iloc[i]:
            cur = 2 if b_break.iloc[i] else 0
    elif cur == 2:
        if b_exit.iloc[i]:
            cur = 1 if q_break.iloc[i] else 0
    else:
        if q_break.iloc[i]: cur = 1
        elif b_break.iloc[i]: cur = 2
    state[i] = cur
pos = pd.Series(state, index=idx).shift(1).fillna(0).astype(int)
ret = pd.Series(0.0, index=idx)
ret[pos == 1] = rq[pos == 1]
ret[pos == 2] = rb[pos == 2]
n_trades = 0; prev = 0
for p in pos:
    if p != prev: n_trades += 2 if (prev != 0 and p != 0) else 1
    prev = p
chg = pos.diff().fillna(0) != 0
cost = pd.Series(0.0, index=idx)
cost[chg] = 0.0005 * np.where((pos[chg] != 0) & (pos.shift(1)[chg] != 0), 2, 1)
ret = ret - cost
rep = lib.report('r12-qqq-btc-donchian-hold', ret, ret, 252, spy, rs, n_trades,
                 '2014-09-17->2026-11-06', strat_freq=252, spy_freq=252)
rep['switches'] = int(chg.sum())
rep['days_qqq'] = int((pos == 1).sum()); rep['days_btc'] = int((pos == 2).sum()); rep['days_cash'] = int((pos == 0).sum())
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_donchian_hold.json','w'), indent=1, default=str)
