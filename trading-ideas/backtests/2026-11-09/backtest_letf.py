"""r13-short-letf-pair: short 50% TQQQ + 50% SQQQ, rebalanced daily at close (EOD).
Borrow fee sensitivity: 0% / 2% (primary) / 5% per year on short notional, accrued daily.
Rebalance cost: 5bps one-way on the notional adjusted each day.
Equity E and short-book notional B tracked separately (B drifts with prices;
costs and fees charged on B, P&L flows to E).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

tqqq = lib.load_daily('TQQQ')
sqqq = lib.load_daily('SQQQ')
spy = lib.load_daily('SPY')
start = max(tqqq.index[0], sqqq.index[0])
idx = tqqq.loc[start:'2026-10-30'].index.intersection(sqqq.loc[start:'2026-10-30'].index)
t = tqqq.loc[idx]
s = sqqq.loc[idx]
print('window:', idx[0].date(), '->', idx[-1].date(), 'days:', len(idx))
rt = t.pct_change()
rs = s.pct_change()
spy_s = spy.loc[idx[0]:idx[-1]]
spy_ret = spy_s.pct_change()

results = {}
for fee_annual in (0.0, 0.02, 0.05):
    fee_daily = fee_annual / 252.0
    E = 1.0   # equity (NAV)
    B = 1.0   # short book notional (market value of the two shorts)
    eq = []
    legs = 0
    for d in range(1, len(idx)):
        pnl_d = -B * (0.5 * rt.iloc[d] + 0.5 * rs.iloc[d])
        fee_d = B * fee_daily
        B_after = B * (0.5 * (1 + rt.iloc[d]) + 0.5 * (1 + rs.iloc[d]))
        E_after = E + pnl_d - fee_d
        denom = 0.5 * (1 + rt.iloc[d]) + 0.5 * (1 + rs.iloc[d])
        fT = 0.5 * (1 + rt.iloc[d]) / denom
        fS = 0.5 * (1 + rs.iloc[d]) / denom
        turn = 0.5 * (abs(fT - 0.5) + abs(fS - 0.5))
        cost_d = lib.COST * turn * B_after
        E = E_after - cost_d
        B = B_after
        eq.append(E)
        legs += 2  # two adjustment trades per day (one per ETF)
        if E <= 0:
            print('EQUITY <= 0 at', idx[d].date(), 'fee', fee_annual)
            break
    strat = pd.Series(np.array(eq), index=idx[1:len(eq) + 1])
    strat_ret = strat.pct_change().dropna()
    rep = lib.report('r13-short-letf-pair', strat_ret, strat_ret, 252, spy_s,
                     spy_ret.loc[strat_ret.index[0]:strat_ret.index[-1]],
                     legs, '2010-02->2026-10 daily')
    rep['borrow_fee_annual'] = fee_annual
    results[str(fee_annual)] = rep
    print('--- borrow fee %.0f%% ---' % (fee_annual * 100))
    print(json.dumps({k: rep[k] for k in ('screen', 'holdout', 'bear', 'full', 'compliant')},
                     indent=1, default=str))
json.dump(results, open('results_letf.json', 'w'), indent=1, default=str)
