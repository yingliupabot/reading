"""r20-ibs-country — 国家 ETF IBS 日频反转（Pandey & Joshi 2023；AlgoEdge 2026-11-02 复现）。
Spec: PRE_REGISTER.md §3a. 1v1 主规格：每日收盘算 IBS，做多最低 1 只、做空最高 1 只，
次日开盘进场、当日收盘平仓；成本每持仓日 10bps（入场+出场各 5bps）；现金日收益 = BIL。
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report

ETFS = ['SPY', 'EWC', 'EWW', 'EWZ', 'EWU', 'EZU', 'EIS', 'EZA', 'EPI',
        'FXI', 'EWJ', 'EWY', 'EWT', 'EWS', 'EWA']

ohlc = {}
for t in ETFS:
    d = pd.read_csv(f'{t}_ohlc.csv', index_col=0, parse_dates=True)
    ohlc[t] = d

cal = ohlc['SPY'].index
bil = pd.read_csv('BIL_daily.csv', index_col=0, parse_dates=True)['Adj Close']
bil_ret = bil.pct_change().reindex(cal).fillna(0.0)
spy_px = ohlc['SPY']['Adj Close']
spy_ret = spy_px.pct_change()

# IBS per ETF per day
ibs = pd.DataFrame(index=cal, columns=ETFS, dtype=float)
for t in ETFS:
    d = ohlc[t].reindex(cal)
    rng = d['High'] - d['Low']
    v = (d['Close'] - d['Low']) / rng
    v = v.where(rng > 0, 0.5)  # flat day -> neutral 0.5 (pre-registered)
    ibs[t] = v
complete = ibs.notna().all(axis=1)
print('days with all 15 IBS:', int(complete.sum()), 'of', len(cal),
      '| incomplete:', int((~complete).sum()))
print('first complete day:', complete[complete].index.min().date())

strat = bil_ret.copy()
legs = 0
n_hold = 0
skipped = 0
picks = {}
for i in range(len(cal) - 1):
    day = cal[i]
    nxt = cal[i + 1]
    if day < pd.Timestamp('2008-03-28') or nxt > pd.Timestamp('2026-11-13'):
        continue
    row = ibs.loc[day].dropna()
    if len(row) < 2:
        skipped += 1
        continue
    # tie-break: (IBS, ticker) ascending for long; (IBS desc, ticker) for short
    srt = sorted(row.items(), key=lambda kv: (kv[1], kv[0]))
    long_t = srt[0][0]
    short_t = sorted(row.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    if long_t == short_t:
        skipped += 1
        continue
    picks[nxt] = (long_t, short_t)
    lo, so = ohlc[long_t], ohlc[short_t]
    if pd.isna(lo.loc[nxt, 'Close']) or pd.isna(so.loc[nxt, 'Close']):
        skipped += 1
        continue
    # close-to-close: enter at signal-day close (MOC), exit next-day close
    rl = lo.loc[nxt, 'Close'] / lo.loc[day, 'Close'] - 1
    rs = so.loc[nxt, 'Close'] / so.loc[day, 'Close'] - 1
    strat.loc[nxt] = 0.5 * rl - 0.5 * rs - 0.0010  # 10bps round-trip cost
    legs += 2
    n_hold += 1

strat = strat.loc['2008-03-31':'2026-11-13'].dropna()
print('holding days:', n_hold, '| legs:', legs, '| skipped signal days:', skipped)
print('strat daily n:', len(strat), strat.index.min().date(), '->', strat.index.max().date())
out = report('r20-ibs-country', strat, strat, 252, spy_px, spy_ret.loc[strat.index], legs,
             '2008-03-31->2026-11-13')
out['holding_days'] = int(n_hold)
out['skipped_days'] = int(skipped)
out['universe'] = ETFS
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_ibs_country.json', 'w'), indent=2, ensure_ascii=False)
